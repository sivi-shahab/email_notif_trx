"""
Logger utility functions for consistent logging across the application.
"""

from loguru import logger
from typing import Optional, Dict, Any

from .logger_config import get_logger


class AppLogger:
    """
    Application logger wrapper for consistent logging patterns.
    """
    
    def __init__(self, name: str, extra_context: Optional[Dict[str, Any]] = None):
        """
        Initialize logger with name and optional context.
        
        Args:
            name: Logger name (usually module name)
            extra_context: Additional context to include in all log messages
        """
        self.name = name
        self.extra_context = extra_context or {}
        self.logger = get_logger(name)
    
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.logger.debug(message, **{**self.extra_context, **kwargs})
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message, **{**self.extra_context, **kwargs})
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.logger.warning(message, **{**self.extra_context, **kwargs})
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self.logger.error(message, **{**self.extra_context, **kwargs})
    
    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self.logger.critical(message, **{**self.extra_context, **kwargs})
    
    def exception(self, message: str, **kwargs):
        """Log exception with traceback."""
        self.logger.exception(message, **{**self.extra_context, **kwargs})


def get_module_logger(module_name: str, **context) -> AppLogger:
    """
    Get a logger for a specific module with context.
    
    Args:
        module_name: Name of the module
        **context: Additional context for logging
        
    Returns:
        AppLogger instance
    """
    return AppLogger(module_name, context)


def log_function_call(func):
    """
    Decorator to log function calls with parameters and return values.
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function
    """
    def wrapper(*args, **kwargs):
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} returned successfully")
            return result
        except Exception as e:
            logger.exception(f"Error in {func.__name__}: {str(e)}")
            raise
    
    return wrapper


def log_api_request(method: str, url: str, status_code: Optional[int] = None, 
                   response_time: Optional[float] = None):
    """
    Log API request information.
    
    Args:
        method: HTTP method
        url: Request URL
        status_code: Response status code
        response_time: Request response time in seconds
    """
    message = f"API {method} {url}"
    if status_code:
        message += f" - Status: {status_code}"
    if response_time:
        message += f" - Time: {response_time:.3f}s"
    
    if status_code and status_code >= 400:
        logger.warning(message)
    else:
        logger.info(message)


def log_database_operation(operation: str, table: str, affected_rows: Optional[int] = None):
    """
    Log database operation.
    
    Args:
        operation: Type of operation (SELECT, INSERT, UPDATE, DELETE)
        table: Table name
        affected_rows: Number of affected rows
    """
    message = f"DB {operation} on {table}"
    if affected_rows is not None:
        message += f" - Rows: {affected_rows}"
    
    logger.info(message)
