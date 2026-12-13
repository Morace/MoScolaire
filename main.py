"""Point d'entrée de l'application."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QDialog

from config import APP_NOM
from database.connexion import initialiser_base
from database.seed import inserer_parametres_par_defaut
from services.auth_service import AuthService
from services.ui_theme_service import UiThemeService
from ui.first_run_dialog import (
    AffichageCodeRecuperationDialog,
    PremiereOuvertureDialog,
)
from ui.login_dialog import ConnexionDialog
from ui.main_window import MainWindow


def main() -> int:
    # Au début de la fonction main()
    from services.logger_service import configurer_logger
    logger = configurer_logger()
    logger.info("Démarrage de l'application")

    conn = initialiser_base()
    inserer_parametres_par_defaut(conn)

    app = QApplication(sys.argv)
    
    # --- Application du thème dès le démarrage ---
    theme_service = UiThemeService(conn)
    theme_service.appliquer_theme(app)
    # ---------------------------------------------

    auth = AuthService(conn)

    if auth.necessite_premiere_ouverture():
        dlg = PremiereOuvertureDialog(auth)
        if dlg.exec() != QDialog.Accepted or not dlg.code_recuperation:
            conn.close()
            return 0
        AffichageCodeRecuperationDialog(dlg.code_recuperation).exec()
    else:
        user = auth.obtenir_utilisateur()
        assert user is not None
        dlg = ConnexionDialog(auth, user.nom_utilisateur)
        if dlg.exec() != QDialog.Accepted:
            conn.close()
            return 0

    fenetre = MainWindow(auth)
    fenetre.setWindowTitle(APP_NOM)
    fenetre.show()
    code_sortie = app.exec()
    conn.close()
    return code_sortie


if __name__ == "__main__":
    sys.exit(main())
