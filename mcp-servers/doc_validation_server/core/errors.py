"""
Custom exception hierarchy for doc-validation server.

Provides structured error handling with specific exception types
for different validation scenarios.
"""

from typing import Optional, List, Dict, Any


class DocValidationError(Exception):
    """Base exception for all doc validation errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for JSON serialization."""
        return {
            'error_type': self.__class__.__name__,
            'message': self.message,
            'details': self.details
        }


class FileNotFoundError(DocValidationError):
    """Raised when a file cannot be found."""
    
    def __init__(self, file_path: str, message: Optional[str] = None):
        self.file_path = file_path
        message = message or f"File not found: {file_path}"
        super().__init__(message, {'file_path': file_path})


class ValidationError(DocValidationError):
    """Raised when validation fails due to invalid content."""
    
    def __init__(self, message: str, file_path: Optional[str] = None, 
                 line_number: Optional[int] = None, issues: Optional[List[Dict]] = None):
        self.file_path = file_path
        self.line_number = line_number
        self.issues = issues or []
        
        details = {}
        if file_path:
            details['file_path'] = file_path
        if line_number:
            details['line_number'] = line_number
        if issues:
            details['issues'] = issues
        
        super().__init__(message, details)


class ParsingError(DocValidationError):
    """Raised when file parsing fails."""
    
    def __init__(self, message: str, file_path: Optional[str] = None, 
                 parser_type: Optional[str] = None, original_error: Optional[Exception] = None):
        self.file_path = file_path
        self.parser_type = parser_type
        self.original_error = original_error
        
        details = {}
        if file_path:
            details['file_path'] = file_path
        if parser_type:
            details['parser_type'] = parser_type
        if original_error:
            details['original_error'] = str(original_error)
            details['original_error_type'] = type(original_error).__name__
        
        super().__init__(message, details)


class ConfigurationError(DocValidationError):
    """Raised when configuration is invalid."""
    
    def __init__(self, message: str, config_key: Optional[str] = None, 
                 config_value: Optional[Any] = None):
        self.config_key = config_key
        self.config_value = config_value
        
        details = {}
        if config_key:
            details['config_key'] = config_key
        if config_value is not None:
            details['config_value'] = config_value
        
        super().__init__(message, details)


class NetworkError(DocValidationError):
    """Raised when network operations fail (e.g., link checking)."""
    
    def __init__(self, message: str, url: Optional[str] = None, 
                 status_code: Optional[int] = None, timeout: Optional[bool] = False):
        self.url = url
        self.status_code = status_code
        self.timeout = timeout
        
        details = {}
        if url:
            details['url'] = url
        if status_code:
            details['status_code'] = status_code
        if timeout:
            details['timeout'] = timeout
        
        super().__init__(message, details)


class CacheError(DocValidationError):
    """Raised when cache operations fail."""
    
    def __init__(self, message: str, cache_key: Optional[str] = None, 
                 operation: Optional[str] = None):
        self.cache_key = cache_key
        self.operation = operation
        
        details = {}
        if cache_key:
            details['cache_key'] = cache_key
        if operation:
            details['operation'] = operation
        
        super().__init__(message, details)


class DependencyError(DocValidationError):
    """Raised when required dependencies are missing."""
    
    def __init__(self, message: str, dependency: Optional[str] = None, 
                 install_command: Optional[str] = None):
        self.dependency = dependency
        self.install_command = install_command
        
        details = {}
        if dependency:
            details['dependency'] = dependency
        if install_command:
            details['install_command'] = install_command
        
        super().__init__(message, details)


class ResourceLimitError(DocValidationError):
    """Raised when resource limits are exceeded."""
    
    def __init__(self, message: str, resource_type: Optional[str] = None, 
                 limit: Optional[Any] = None, actual: Optional[Any] = None):
        self.resource_type = resource_type
        self.limit = limit
        self.actual = actual
        
        details = {}
        if resource_type:
            details['resource_type'] = resource_type
        if limit is not None:
            details['limit'] = limit
        if actual is not None:
            details['actual'] = actual
        
        super().__init__(message, details)


def handle_validation_errors(func):
    """
    Decorator to catch and convert common exceptions to DocValidationError types.
    
    Usage:
        @handle_validation_errors
        def validate_file(file_path: str):
            # Function implementation
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except FileNotFoundError as e:
            raise FileNotFoundError(str(e.filename)) from e
        except PermissionError as e:
            raise ValidationError(f"Permission denied: {e}") from e
        except UnicodeDecodeError as e:
            raise ParsingError(f"File encoding error: {e}") from e
        except ImportError as e:
            raise DependencyError(f"Missing dependency: {e}") from e
        except MemoryError as e:
            raise ResourceLimitError("Memory limit exceeded") from e
        except Exception as e:
            # Convert unexpected exceptions to base DocValidationError
            if isinstance(e, DocValidationError):
                raise
            raise DocValidationError(f"Unexpected error: {e}") from e
    
    return wrapper


def create_error_response(error: Exception) -> Dict[str, Any]:
    """
    Create a standardized error response dictionary.
    
    Args:
        error: Exception to convert to response
        
    Returns:
        Dictionary with error information
    """
    if isinstance(error, DocValidationError):
        return {
            'success': False,
            'error': error.to_dict()
        }
    else:
        return {
            'success': False,
            'error': {
                'error_type': type(error).__name__,
                'message': str(error),
                'details': {}
            }
        }


def validate_file_path(file_path: str) -> None:
    """
    Validate that a file path exists and is accessible.
    
    Args:
        file_path: Path to validate
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValidationError: If file is not accessible
    """
    from pathlib import Path
    
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(file_path)
    
    if not path.is_file():
        raise ValidationError(f"Path is not a file: {file_path}")
    
    try:
        # Test read access
        with open(path, 'rb') as f:
            f.read(1)
    except PermissionError:
        raise ValidationError(f"No read permission for file: {file_path}")
    except Exception as e:
        raise ValidationError(f"Cannot access file: {file_path} - {e}")