"""
Structured Logging Module
Provides centralized logging configuration and utilities.
"""

import os
import sys
import json
import logging
import logging.handlers
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception information if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields from LoggerAdapter or custom fields
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)
        
        # Add any additional attributes that were added to the record
        reserved_attrs = {
            'name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename',
            'module', 'exc_info', 'exc_text', 'stack_info', 'lineno', 'funcName',
            'created', 'msecs', 'relativeCreated', 'thread', 'threadName',
            'processName', 'process', 'getMessage', 'extra_fields'
        }
        
        for key, value in record.__dict__.items():
            if key not in reserved_attrs and not key.startswith('_'):
                log_entry[key] = value
        
        return json.dumps(log_entry, default=str)


class StructuredLogger:
    """Enhanced logger with structured logging capabilities."""
    
    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        self.name = name
        self.config = config or {}
        self._logger = logging.getLogger(name)
        self._setup_logger()
    
    def _setup_logger(self) -> None:
        """Configure the logger based on configuration."""
        # Clear existing handlers
        self._logger.handlers.clear()
        
        # Set level
        level = self.config.get('level', 'INFO').upper()
        self._logger.setLevel(getattr(logging, level, logging.INFO))
        
        # Prevent duplicate logs
        self._logger.propagate = False
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        
        # File handler if configured
        file_handler = None
        file_path = self.config.get('file_path')
        if file_path:
            # Ensure directory exists
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            # Use rotating file handler
            max_size = self.config.get('max_size', 10 * 1024 * 1024)  # 10MB
            backup_count = self.config.get('backup_count', 5)
            
            file_handler = logging.handlers.RotatingFileHandler(
                file_path,
                maxBytes=max_size,
                backupCount=backup_count,
                encoding='utf-8'
            )
        
        # Set formatters
        log_format = self.config.get('format', 'json').lower()
        if log_format == 'json':
            formatter = JSONFormatter()
        else:
            # Standard text format
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
            )
        
        console_handler.setFormatter(formatter)
        self._logger.addHandler(console_handler)
        
        if file_handler:
            file_handler.setFormatter(formatter)
            self._logger.addHandler(file_handler)
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message with optional extra fields."""
        self._log(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message with optional extra fields."""
        self._log(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message with optional extra fields."""
        self._log(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, exc_info: bool = False, **kwargs) -> None:
        """Log error message with optional exception info and extra fields."""
        self._log(logging.ERROR, message, exc_info=exc_info, **kwargs)
    
    def critical(self, message: str, exc_info: bool = False, **kwargs) -> None:
        """Log critical message with optional exception info and extra fields."""
        self._log(logging.CRITICAL, message, exc_info=exc_info, **kwargs)
    
    def _log(self, level: int, message: str, exc_info: bool = False, **kwargs) -> None:
        """Internal logging method with extra field support."""
        if not self._logger.isEnabledFor(level):
            return
        
        # Create a custom LogRecord with extra fields
        record = self._logger.makeRecord(
            self.name, level, __file__, 0, message, (), None
        )
        
        # Add extra fields
        if kwargs:
            record.extra_fields = kwargs
        
        # Add exception info if requested
        if exc_info:
            record.exc_info = sys.exc_info()
        
        self._logger.handle(record)
    
    def log_function_call(self, func_name: str, **kwargs) -> None:
        """Log function call with parameters."""
        self.debug(f"Function called: {func_name}", function_call=True, **kwargs)
    
    def log_performance(self, operation: str, duration: float, **kwargs) -> None:
        """Log performance metrics."""
        self.info(f"Performance: {operation}", 
                 operation=operation, 
                 duration_ms=round(duration * 1000, 2),
                 performance_metric=True,
                 **kwargs)
    
    def log_tool_execution(self, tool_name: str, file_path: str, success: bool, 
                          duration: float, **kwargs) -> None:
        """Log tool execution details."""
        level = logging.INFO if success else logging.WARNING
        message = f"Tool {'completed' if success else 'failed'}: {tool_name}"
        
        self._log(level, message,
                 tool_name=tool_name,
                 file_path=file_path,
                 success=success,
                 duration_ms=round(duration * 1000, 2),
                 tool_execution=True,
                 **kwargs)
    
    def log_cache_event(self, event: str, key: str, hit: bool = None, **kwargs) -> None:
        """Log cache-related events."""
        message = f"Cache {event}: {key}"
        
        extra_fields = {
            'cache_event': event,
            'cache_key': key,
            **kwargs
        }
        
        if hit is not None:
            extra_fields['cache_hit'] = hit
        
        self.debug(message, **extra_fields)
    
    def log_error_with_context(self, error: Exception, context: Dict[str, Any]) -> None:
        """Log error with additional context information."""
        self.error(
            f"Error occurred: {str(error)}",
            exc_info=True,
            error_type=type(error).__name__,
            error_context=context
        )


class LoggerManager:
    """Manages logger instances and configuration."""
    
    def __init__(self):
        self._loggers: Dict[str, StructuredLogger] = {}
        self._config: Dict[str, Any] = {}
    
    def configure(self, config: Dict[str, Any]) -> None:
        """Configure logging globally."""
        self._config = config
        
        # Reconfigure existing loggers
        for logger in self._loggers.values():
            logger.config = config
            logger._setup_logger()
    
    def get_logger(self, name: str) -> StructuredLogger:
        """Get or create a logger instance."""
        if name not in self._loggers:
            self._loggers[name] = StructuredLogger(name, self._config)
        return self._loggers[name]
    
    def get_analytics_logger(self) -> StructuredLogger:
        """Get logger specifically for analytics/metrics."""
        return self.get_logger('analytics')
    
    def get_performance_logger(self) -> StructuredLogger:
        """Get logger specifically for performance metrics."""
        return self.get_logger('performance')
    
    def get_security_logger(self) -> StructuredLogger:
        """Get logger specifically for security events."""
        return self.get_logger('security')


# Global logger manager
_logger_manager = LoggerManager()


def configure_logging(config: Dict[str, Any]) -> None:
    """Configure logging globally."""
    _logger_manager.configure(config)


def get_logger(name: str = "code_analysis") -> StructuredLogger:
    """Get a logger instance."""
    return _logger_manager.get_logger(name)


def get_analytics_logger() -> StructuredLogger:
    """Get analytics logger."""
    return _logger_manager.get_analytics_logger()


def get_performance_logger() -> StructuredLogger:
    """Get performance logger."""
    return _logger_manager.get_performance_logger()


def get_security_logger() -> StructuredLogger:
    """Get security logger."""
    return _logger_manager.get_security_logger()


# Initialize with basic configuration if needed
try:
    from .config import get_config
    configure_logging(get_config().logging.__dict__)
except ImportError:
    # Fallback configuration if config module not available
    configure_logging({'level': 'INFO', 'format': 'json'})


# Export main logger for convenience
logger = get_logger()