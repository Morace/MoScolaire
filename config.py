"""Configuration centrale du logiciel : chemins et valeurs par défaut."""
import sys
from pathlib import Path
from platformdirs import PlatformDirs  # <-- Ajout

# Dossier des ressources (lecture seule, embarqué dans l'exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent

RESOURCES_DIR = BASE_DIR / "resources"
LOGO_PATH = RESOURCES_DIR / "logo.png"
DATABASE_DIR = BASE_DIR / "database"
MIGRATIONS_DIR = DATABASE_DIR / "migrations"

# --- Dossiers utilisateur (écriture) ---
# Sur Linux : ~/.local/share/MomoScolaire
# Sur Windows : C:\Users\<user>\AppData\Local\MomoScolaire
dirs = PlatformDirs("MomoScolaire", "Momo", ensure_exists=True)  # <-- Crée les dossiers si absents

DATA_DIR = Path(dirs.user_data_dir)       # Base de données
LOG_DIR = Path(dirs.user_log_dir)         # Journal d'erreurs
SAUVEGARDES_DIR = DATA_DIR / "sauvegardes"

DB_PATH = DATA_DIR / "logiciel.db"

APP_NOM = "Logiciel de calcul des moyennes scolaires"
APP_VERSION = "1.0.0"
DEVELOPPEUR = "FAGBEMILO Romain. (+2290167522876)" # <-- Modifie ici pour ton nom
SCHEMA_VERSION_CIBLE = 3

DEFAUT_MINISTERE = (
    "MINISTÈRE DES ENSEIGNEMENTS SECONDAIRE, TECHNIQUE "
    "ET DE LA FORMATION PROFESSIONNELLE"
)
DEFAUT_PAYS = "RÉPUBLIQUE DU BÉNIN"
DEFAUT_DEVISE = "Fraternité – Justice – Travail"
DEFAUT_NOM_ETABLISSEMENT = ""
DEFAUT_NUMERO_ETABLISSEMENT = ""
DEFAUT_ADRESSE_ETABLISSEMENT = ""
DEFAUT_DIRECTEUR = ""
DEFAUT_TELEPHONE = ""
DEFAUT_TITRE_SIGNATAIRE = "Le Proviseur"

DEFAUT_BAREME = "20"
DEFAUT_MOYENNE_PASSAGE = "10"
DEFAUT_DECIMALES = "2"

DEFAUT_SEUILS_APPRECIATION = [
    {"max": 7, "libelle": "Très faible"},
    {"min": 7, "max": 8, "libelle": "Faible"},
    {"min": 8, "max": 10, "libelle": "Insuffisant"},
    {"min": 10, "max": 12, "libelle": "Passable"},
    {"min": 12, "max": 14, "libelle": "Assez bien"},
    {"min": 14, "max": 16, "libelle": "Bien"},
    {"min": 16, "max": 18, "libelle": "Très bien"},
    {"min": 18, "libelle": "Excellent"},
]

DEFAUT_SEUILS_DISTINCTIONS = {
    "tableau_honneur": {"min": 12, "sans_blame_conduite": True},
    "encouragements": {"min": 14},
    "felicitations": {"min": 16},
    "avertissement_travail": {"min": 7, "max_exclu": 9},
    "blame_travail": {"max_exclu": 7},
}

DEFAUT_CODE_DEBLOCAGE = "Momo"
