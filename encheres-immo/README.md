# Veille enchères immobilières — Bagnolet, Montreuil, Courbevoie

Programme qui scanne chaque jour plusieurs sites d'enchères immobilières,
ne garde que les annonces situées à Bagnolet, Montreuil ou Courbevoie, et
envoie un email récapitulatif **sans jamais renvoyer une annonce déjà vue**
(mémoire persistée dans `data/seen.json`).

## Fonctionnement

1. `scrapers/generic.py` récupère les pages listées dans `config.py`
   (Licitor, Immobilier.notaires.fr, Interencheres) et repère les liens
   d'annonce dont le texte environnant mentionne une des communes suivies.
2. `storage.py` compare chaque annonce trouvée à la mémoire
   (`data/seen.json`) : seules les nouvelles sont retenues.
3. `emailer.py` construit et envoie un email (HTML + texte) récapitulant
   les nouveautés du jour, groupées par commune.
4. La mémoire est mise à jour et committée dans le dépôt par le workflow
   GitHub Actions, pour que le lendemain ne montre que les vraies
   nouveautés.

## Mise en route (GitHub Actions + Gmail)

Le workflow `.github/workflows/encheres-immo-quotidien.yml` tourne tous
les jours à 06:00 UTC (~7-8h heure de Paris) et peut aussi être lancé
manuellement depuis l'onglet **Actions** du dépôt (bouton *Run workflow*).

Il ne s'activera sur le planning automatique qu'une fois ce workflow
présent sur la branche par défaut (`main`) — GitHub n'exécute les crons
que depuis le *default branch*. En attendant, testez-le via
*Run workflow* (workflow_dispatch) sur n'importe quelle branche.

### 1. Créer un mot de passe d'application Gmail

Le compte `SMTP_USER` doit avoir la validation en 2 étapes activée, puis :
1. https://myaccount.google.com/apppasswords
2. Générer un mot de passe d'application (nom libre, ex. "Enchères immo")
3. Copier les 16 caractères générés (c'est `SMTP_PASSWORD`, pas le mot de
   passe habituel du compte)

### 2. Ajouter les secrets GitHub

Dans le dépôt : **Settings → Secrets and variables → Actions → Secrets**

| Secret          | Valeur                                              |
|-----------------|------------------------------------------------------|
| `SMTP_USER`     | l'adresse Gmail utilisée pour envoyer (ex. votre Gmail) |
| `SMTP_PASSWORD` | le mot de passe d'application généré à l'étape 1     |

### 3. (Optionnel) Variables de configuration

Dans **Settings → Secrets and variables → Actions → Variables**, vous
pouvez surcharger :

| Variable    | Défaut                    | Usage                              |
|-------------|----------------------------|-------------------------------------|
| `MAIL_TO`   | `jaures.bel@gmail.com`     | destinataire de l'email quotidien   |
| `MAIL_FROM` | valeur de `SMTP_USER`      | expéditeur affiché                  |
| `SMTP_HOST` | `smtp.gmail.com`           | si vous utilisez un autre fournisseur SMTP |
| `SMTP_PORT` | `587`                      | idem                                |

## Lancer en local

```bash
cd encheres-immo
pip install -r requirements.txt
export SMTP_USER="votre.compte@gmail.com"
export SMTP_PASSWORD="xxxxxxxxxxxxxxxx"   # mot de passe d'application
export MAIL_TO="jaures.bel@gmail.com"
python main.py
```

## Ajuster les communes suivies

Modifiez `TARGET_COMMUNES` dans `config.py` (nom, codes postaux,
département).

## Ajuster les sources

Modifiez `SOURCES` dans `config.py`. Chaque source est une simple liste
d'URLs à scanner ; le parsing (`scrapers/generic.py`) est générique et ne
dépend pas de sélecteurs CSS propres à un site — il cherche le nom d'une
commune suivie dans le texte autour de chaque lien.

**Limite connue** : si un site charge ses annonces en JavaScript (rendu
côté client, sans contenu dans le HTML brut), ce scraper ne verra rien.
C'est le principal risque pour `immobilier.notaires.fr`. Si l'email
quotidien signale "0 résultat" ou une alerte de diagnostic pour une
source, ouvrez l'URL correspondante dans un navigateur, inspectez la page
(outils de développement) et ajustez l'URL ou la logique d'extraction en
conséquence.

## Fiabilité

- Chaque source est scrapée indépendamment : si l'une échoue (site en
  panne, page modifiée), les autres continuent et l'erreur apparaît dans
  une section "Diagnostics" en bas de l'email, sans bloquer l'envoi.
- Une seule requête par page et par jour, avec un User-Agent identifiable
  et un délai entre les requêtes : usage respectueux des sites scannés.
