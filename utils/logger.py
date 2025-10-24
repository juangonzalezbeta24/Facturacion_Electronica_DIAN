import logging
import sys
from config.settings import settings

def setup_logger():
    """Configura el sistema de logging"""
    
    logger = logging.getLogger("dian_invoice")
    logger.setLevel(getattr(logging, settings.LOG_LEVEL))
    
    # Formato
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Handler para consola
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para archivo
    file_handler = logging.FileHandler(settings.LOG_FILE)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger

logger = setup_logger()