"""Configuration du journal d'erreurs avec rotation."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config import LOG_DIR

def configurer_logger():
    """Configure un logger qui écrit dans un fichier rotatif."""
    log_file = LOG_DIR / "application.log"
    
    # Rotation : 1 Mo max par fichier, 5 sauvegardes
    handler = RotatingFileHandler(
        log_file,
        maxBytes=1_000_000,  # 1 Mo
        backupCount=5,
        encoding="utf-8"
    )
    
    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(module)s - %(message)s"
    )
    handler.setFormatter(formatter)
    
    logger = logging.getLogger("MomoScolaire")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    
    # Pour capturer aussi les erreurs non gérées de Qt
    import sys
    def excepthook(exc_type, exc_value, exc_tb):
        logger.error("Exception non gérée", exc_info=(exc_type, exc_value, exc_tb))
        sys.__excepthook__(exc_type, exc_value, exc_tb)
    sys.excepthook = excepthook
    
    return logger
