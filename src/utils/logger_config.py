"""
Logger configuration using loguru for the application.
"""

import sys
from pathlib import Path
from loguru import logger
from typing import Optional

from .config_loader import load_config


def setup_logger(
    log_level: Optional[str] = None,
    log_file: Optional[str] = None,
) -> None:
    """
    Setup loguru logger with console and file handlers.
    Semua konfigurasi dibaca dari config/logger.yaml.

    Args:
        log_level: Override logging level. Jika None, pakai nilai dari logger.yaml
        log_file: Override path log file. Jika None, pakai nilai dari logger.yaml
    """
    # Load config dari logger.yaml
    try:
        config = load_config()
        log_config = config.get('logging', {})
    except Exception:
        log_config = {}

    level       = log_level or log_config.get('level', 'INFO')
    file_path   = log_file  or log_config.get('file_path', 'logs/app.log')
    rotation    = log_config.get('rotation', '10 MB')
    retention   = log_config.get('retention', '30 days')
    compression = log_config.get('compression', 'zip')
    backtrace   = log_config.get('backtrace', True)
    diagnose    = log_config.get('diagnose', False)
    enqueue     = log_config.get('enqueue', False)
    console_fmt = log_config.get(
        'console_format',
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )
    file_fmt = log_config.get(
        'file_format',
        "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}"
    )

    # Remove default handler
    logger.remove()

    # Console handler
    logger.add(
        sys.stdout,
        format=console_fmt,
        level=level,
        colorize=True,
        backtrace=backtrace,
        diagnose=diagnose,
        enqueue=enqueue,
    )

    # Ensure log directory exists
    log_path = Path(file_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # File handler
    logger.add(
        file_path,
        format=file_fmt,
        level=level,
        rotation=rotation,
        retention=retention,
        compression=compression,
        backtrace=backtrace,
        diagnose=diagnose,
        enqueue=enqueue,
        encoding="utf-8",
    )


def get_logger(name: str = None):
    """
    Get a logger instance with optional name.
    
    Args:
        name: Logger name (module name recommended)
        
    Returns:
        Logger instance
    """
    if name:
        return logger.bind(name=name)
    return logger


# Initialize logger with default settings
setup_logger()
