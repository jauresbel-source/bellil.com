"""Moteur de scraping générique.

Plutôt que d'écrire un parseur "sur mesure" et fragile pour chaque site
(avec des sélecteurs CSS précis qui cassent au moindre changement de
markup), on adopte une stratégie plus robuste :

1. On récupère la page HTML.
2. On repère tous les liens (<a href>) qui ressemblent à des liens de
   fiche d'annonce.
3. Pour chaque lien, on regarde le texte environnant (le lien lui-même et
   ses conteneurs parents) pour y chercher le nom d'une des communes
   suivies, ou son code postal.
4. Si ça matche, on en extrait un prix et une date si on en trouve, et on
   construit une annonce.

Ce n'est pas parfait (on peut rater des annonces si le site est une
application JavaScript qui ne rend rien côté serveur, ou capter un peu de
bruit), mais c'est nettement plus résistant dans le temps qu'un sélecteur
CSS deviné à l'aveugle.
"""

from __future__ import annotations

import re
import time
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from config import (
    DELAY_BETWEEN_REQUESTS_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    TARGET_COMMUNES,
    USER_AGENT,
)

PRICE_RE = re.compile(r"(\d[\d\s .]{2,})\s?€")
DATE_RE = re.compile(
    r"\b\d{1,2}\s+(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|"
    r"ao[uû]t|septembre|octobre|novembre|d[ée]cembre)\s+\d{4}\b"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b",
    re.IGNORECASE,
)


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(c for c in normalized if not unicodedata.combining(c))


def _normalize(text: str) -> str:
    return _strip_accents(text).lower()


@dataclass
class Listing:
    source: str
    commune: str
    title: str
    url: str
    price: str | None = None
    date: str | None = None
    context: str = field(default="", repr=False)

    @property
    def uid(self) -> str:
        return f"{self.source}::{self.url}"


def _match_commune(context_norm: str) -> dict | None:
    """Retourne la commune ciblée si le texte y fait clairement référence."""
    for commune in TARGET_COMMUNES:
        name_norm = _normalize(commune["name"])
        name_hit = re.search(rf"\b{re.escape(name_norm)}\b", context_norm)
        if not name_hit:
            continue

        postal_hit = any(pc in context_norm for pc in commune["postal_codes"])
        department_hit = any(
            f"({dept})" in context_norm or f" {dept} " in f" {context_norm} "
            for dept in commune["departments"]
        )

        if postal_hit or department_hit:
            return commune

        # Nom de commune trouvé mais aucun indice de département/code
        # postal cohérent à proximité : on l'accepte quand même (mieux
        # vaut un faux positif occasionnel qu'une annonce manquée), mais
        # seulement si le nom n'est pas ambigu au niveau national.
        if commune["name"] not in ("Montreuil",):
            return commune

    return None


def _extract_context(anchor) -> str:
    """Texte du lien + de ses ancêtres, borné au bloc de CETTE annonce.

    On arrête de remonter dès qu'un ancêtre contient plus d'un lien : ça
    signale qu'on est sorti du conteneur d'une annonce individuelle pour
    entrer dans une liste qui en regroupe plusieurs (sinon on risquerait
    de mélanger le texte de plusieurs annonces différentes).
    """
    parts = [anchor.get_text(" ", strip=True)]
    parent = anchor.parent
    depth = 0
    while parent is not None and depth < 5:
        if len(parent.find_all("a", href=True)) > 1:
            break
        text = parent.get_text(" ", strip=True)
        if text:
            parts.append(text)
        parent = parent.parent
        depth += 1
    return max(parts, key=len)[:1500]


def fetch(url: str) -> str | None:
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "fr-FR,fr;q=0.9"}
    response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.text


def scrape_url(source_name: str, url: str) -> list[Listing]:
    html = fetch(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    listings: list[Listing] = []
    seen_urls: set[str] = set()

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if href.startswith(("javascript:", "mailto:", "#")):
            continue

        context = _extract_context(anchor)
        context_norm = _normalize(context)
        commune = _match_commune(context_norm)
        if not commune:
            continue

        absolute_url = urljoin(url, href)
        if absolute_url in seen_urls:
            continue
        seen_urls.add(absolute_url)

        price_match = PRICE_RE.search(context)
        date_match = DATE_RE.search(context)
        title = anchor.get_text(" ", strip=True) or context[:120]

        listings.append(
            Listing(
                source=source_name,
                commune=commune["name"],
                title=title[:200],
                url=absolute_url,
                price=price_match.group(0).strip() if price_match else None,
                date=date_match.group(0).strip() if date_match else None,
                context=context,
            )
        )

    return listings


def scrape_source(name: str, urls: list[str]) -> tuple[list[Listing], list[str]]:
    """Scrape toutes les URLs d'une source. Retourne (annonces, erreurs)."""
    all_listings: list[Listing] = []
    errors: list[str] = []

    for i, url in enumerate(urls):
        try:
            all_listings.extend(scrape_url(name, url))
        except Exception as exc:  # on isole les pannes source par source
            errors.append(f"{url} -> {exc}")
        if i < len(urls) - 1:
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)

    return all_listings, errors
