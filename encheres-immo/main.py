"""Point d'entrée : scrape toutes les sources, filtre les nouveautés,
envoie l'email quotidien, met à jour la mémoire anti-doublons."""

from __future__ import annotations

import logging
import sys

import storage
from config import SOURCES
from emailer import build_email, send_email
from scrapers.generic import scrape_source

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("encheres")


def main() -> int:
    all_listings = []
    errors: list[str] = []

    for source in SOURCES:
        listings, source_errors = scrape_source(source["name"], source["urls"])
        log.info("%s : %d annonce(s) pertinente(s) trouvée(s)", source["name"], len(listings))
        if not listings and not source_errors:
            log.warning(
                "%s : 0 résultat, la structure de la page a peut-être changé "
                "(vérifiez l'URL dans config.py)",
                source["name"],
            )
        all_listings.extend(listings)
        errors.extend(source_errors)

    data = storage.load()
    data = storage.prune(data)

    by_uid = {listing.uid: listing for listing in all_listings}
    new_uids = storage.filter_new(data, list(by_uid.keys()))
    new_listings = [by_uid[uid] for uid in new_uids]

    log.info("%d nouvelle(s) annonce(s) sur %d analysée(s)", len(new_listings), len(all_listings))

    subject, html_body, text_body = build_email(
        new_listings=new_listings,
        total_scanned=len(all_listings),
        errors=errors,
    )

    try:
        send_email(subject, html_body, text_body)
        log.info("Email envoyé : %s", subject)
    except Exception:
        log.exception("Échec de l'envoi de l'email")
        # On sauvegarde quand même la mémoire pour ne pas re-scraper les
        # mêmes annonces en boucle si seul l'envoi échoue de façon
        # temporaire ; en revanche on retourne un code d'erreur pour que
        # la CI signale l'échec.
        storage.mark_seen(data, new_uids)
        storage.save(data)
        return 1

    storage.mark_seen(data, new_uids)
    storage.save(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
