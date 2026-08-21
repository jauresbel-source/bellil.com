"""Configuration de la veille des enchères immobilières."""

# Communes suivies : nom, codes postaux connus, et code(s) de département
# attendu(s) (sert à écarter les homonymes situés ailleurs en France,
# par ex. un autre "Montreuil" hors Île-de-France).
TARGET_COMMUNES = [
    {
        "name": "Bagnolet",
        "postal_codes": ["93170"],
        "departments": ["93"],
    },
    {
        "name": "Montreuil",
        "postal_codes": ["93100"],
        "departments": ["93"],
    },
    {
        "name": "Courbevoie",
        "postal_codes": ["92400"],
        "departments": ["92"],
    },
]

# Sources à interroger. Chaque source expose une ou plusieurs pages listant
# des ventes aux enchères immobilières ; on les récupère puis on filtre le
# texte pour ne garder que ce qui concerne les communes ci-dessus.
#
# IMPORTANT : ces URLs ont été choisies sur la base de la structure connue
# de ces sites, mais n'ont pas pu être vérifiées en direct depuis cet
# environnement (accès réseau sortant restreint pendant le développement).
# Après le premier déclenchement du workflow GitHub Actions (qui, lui, a un
# accès internet normal), vérifiez la section "Diagnostics" de l'email reçu :
# si une source remonte 0 résultat, ouvrez l'URL dans un navigateur et
# ajustez-la ici (ou ajustez le parsing dans scrapers/generic.py).
SOURCES = [
    {
        "name": "Licitor",
        "urls": [
            "https://www.licitor.com/ventes-aux-encheres-immobilieres/paris-et-ile-de-france/prochaines-ventes.html",
        ],
    },
    {
        "name": "Immobilier.notaires.fr (Immo-interactif)",
        "urls": [
            "https://www.immobilier.notaires.fr/fr/resultats-vente-aux-encheres-adjudications",
        ],
    },
    {
        "name": "Interencheres",
        "urls": [
            "https://www.interencheres.com/immobilier/departement-93",
            "https://www.interencheres.com/immobilier/departement-92",
        ],
    },
]

# Fichier de mémoire des annonces déjà envoyées (anti-doublons).
DATA_DIR = "data"
SEEN_STORE_PATH = f"{DATA_DIR}/seen.json"

# Nombre de jours au-delà duquel une annonce "vue" est purgée de la mémoire
# (évite que le fichier ne grossisse indéfiniment).
SEEN_RETENTION_DAYS = 365

# User-Agent poli utilisé pour les requêtes HTTP.
USER_AGENT = (
    "Mozilla/5.0 (compatible; VeilleEncheresImmoBot/1.0; "
    "usage personnel, 1 requete/jour/source)"
)

REQUEST_TIMEOUT_SECONDS = 20
DELAY_BETWEEN_REQUESTS_SECONDS = 2
