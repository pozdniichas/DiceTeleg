import logging
from logging.handlers import RotatingFileHandler
from config import LOG_PATH


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Rotating file handler (5 MB max, keep 3 backups)
        fh = RotatingFileHandler(
            LOG_PATH, maxBytes=5*1024*1024, backupCount=3, encoding='utf-8'
        )
        fh.setFormatter(formatter)
        logger.addHandler(fh)

        # Console handler
        ch = logging.StreamHandler()
        ch.setFormatter(formatter)
        logger.addHandler(ch)

    return logger
