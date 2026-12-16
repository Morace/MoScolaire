# MoScolaire

Logiciel de bureau gratuit de calcul des moyennes scolaires et de génération de bulletins.

## Fonctionnalités
- Gestion des classes et des élèves (ajout manuel ou import Excel).
- Saisie des notes (élève par élève ou import Excel multi-feuilles).
- Calcul automatique des moyennes (S1, S2, Annuelle).
- Classements, statistiques et tableau d'honneur.
- Génération de bulletins PDF et de tableaux de classe (PDF/Excel).
- Sauvegarde automatique et restauration des données.

## Technologies
- Python 3
- PySide6 (Interface graphique)
- SQLite (Base de données)
- ReportLab (Export PDF)
- openpyxl (Import/Export Excel)

## Installation
## 👨‍💻 Installation pour les développeurs

Si vous souhaitez modifier le code, contribuer au projet ou compiler le logiciel vous-même, voici la procédure à suivre :

### Prérequis
- **Python 3.10 ou supérieur**
- **Git**
- Un terminal (ou l'invite de commande sous Windows)

### Étapes d'installation

1. **Cloner le dépôt :**
   ```bash
   git clone https://github.com/Morace/MoScolaire.git
   cd MoScolaire
   ```

## Compilation et téléchargements

Les workflows GitHub Actions compilent les paquets Linux ARM64 (`.deb`), Windows x64 et ARM64 (`.exe`), ainsi que macOS Intel et Apple Silicon (`.dmg`) lors d'un push sur `main`, d'une pull request ou d'un lancement manuel.

Pour lancer une compilation manuellement, ouvrez l'onglet **Actions**, sélectionnez le workflow voulu, puis cliquez sur **Run workflow**. Une fois le build terminé, téléchargez l'archive correspondante dans **Artifacts**. Les artefacts sont conservés 14 jours.

## Auteur
Développé par [Romain Morace] avec l'aide de l'IA DeepSeek.
