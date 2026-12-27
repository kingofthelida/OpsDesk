import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

def configure_logging():
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    level = os.getenv("APP_LOG_LEVEL", "INFO").upper()
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    root = logging.getLogger()
    root.setLevel(level)
    if root.handlers:
        return
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    file_handler = RotatingFileHandler(
        log_dir / "opsdesk.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    root.addHandler(console)
    root.addHandler(file_handler)

def get_logger(name: str):
    return logging.getLogger(name)
