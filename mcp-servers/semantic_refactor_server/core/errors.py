"""
Custom exception hierarchy for semantic-refactor server.

Provides structured error handling with specific exception types.
"""

from typing import Optional, Dict, Any, List


class SemanticRefactorError(Exception):
    """Base exception for all semantic refactor errors."""
    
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


class FileAnalysisError(SemanticRefactorError):
    """Raised when file analysis fails."""
    
    def __init__(self, message: str, file_path: Optional[str] = None, 
                 line_number: Optional[int] = None, original_error: Optional[Exception] = None):
        self.file_path = file_path
        self.line_number = line_number
        self.original_error = original_error
        
        details = {}
        if file_path:
            details['file_path'] = file_path
        if line_number:
            details['line_number'] = line_number
        if original_error:
            details['original_error'] = str(original_error)
            details['original_error_type'] = type(original_error).__name__
        
        super().__init__(message, details)


class SyntaxAnalysisError(FileAnalysisError):
    """Raised when Python syntax analysis fails."""
    
    def __init__(self, message: str, file_path: Optional[str] = None, 
                 syntax_error: Optional[SyntaxError] = None):
        self.syntax_error = syntax_error
        
        line_number = None
        if syntax_error and hasattr(syntax_error, 'lineno'):
            line_number = syntax_error.lineno
        
        super().__init__(message, file_path, line_number, syntax_error)


class ComplexityError(SemanticRefactorError):
    """Raised when complexity analysis encounters issues."""
    
    def __init__(self, message: str, complexity_type: Optional[str] = None,
                 actual_complexity: Optional[int] = None, threshold: Optional[int] = None):
        self.complexity_type = complexity_type
        self.actual_complexity = actual_complexity
        self.threshold = threshold
        
        details = {}
        if complexity_type:
            details['complexity_type'] = complexity_type
        if actual_complexity is not None:
            details['actual_complexity'] = actual_complexity
        if threshold is not None:
            details['threshold'] = threshold
        
        super().__init__(message, details)


class DependencyMissingError(SemanticRefactorError):
    """Raised when required dependencies are missing."""
    
    def __init__(self, message: str, dependency: Optional[str] = None,
                 install_command: Optional[str] = None, fallback_available: bool = False):
        self.dependency = dependency
        self.install_command = install_command
        self.fallback_available = fallback_available
        
        details = {}
        if dependency:
            details['dependency'] = dependency
        if install_command:
            details['install_command'] = install_command
        details['fallback_available'] = fallback_available
        
        super().__init__(message, details)


class CacheError(SemanticRefactorError):
    """Raised when AST cache operations fail."""
    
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


class TimeoutError(SemanticRefactorError):
    """Raised when analysis operations timeout."""
    
    def __init__(self, message: str, timeout_seconds: Optional[int] = None,
                 operation: Optional[str] = None):
        self.timeout_seconds = timeout_seconds
        self.operation = operation
        
        details = {}
        if timeout_seconds:
            details['timeout_seconds'] = timeout_seconds
        if operation:
            details['operation'] = operation
        
        super().__init__(message, details)


class PatternAnalysisError(SemanticRefactorError):
    """Raised when pattern analysis fails."""
    
    def __init__(self, message: str, pattern_name: Optional[str] = None,
                 analysis_stage: Optional[str] = None):
        self.pattern_name = pattern_name
        self.analysis_stage = analysis_stage
        
        details = {}
        if pattern_name:
            details['pattern_name'] = pattern_name
        if analysis_stage:
            details['analysis_stage'] = analysis_stage
        
        super().__init__(message, details)


def handle_analysis_errors(func):
    """
    Decorator to catch and convert common exceptions to SemanticRefactorError types.
    
    Usage:
        @handle_analysis_errors
        def analyze_file(file_path: str):
            # Function implementation
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except SyntaxError as e:
            # Extract file path from args if available
            file_path = None
            if args and isinstance(args[0], str):
                file_path = args[0]
            raise SyntaxAnalysisError(f"Python syntax error: {e}", file_path, e) from e
        except FileNotFoundError as e:
            raise FileAnalysisError(f"File not found: {e}") from e
        except PermissionError as e:
            raise FileAnalysisError(f"Permission denied: {e}") from e
        except UnicodeDecodeError as e:
            raise FileAnalysisError(f"File encoding error: {e}") from e
        except ImportError as e:
            # Check if it's a missing optional dependency
            dependency_name = str(e).split("'")[1] if "'" in str(e) else str(e)
            fallback = dependency_name in ['vulture']  # Known optional dependencies
            raise DependencyMissingError(
                f"Missing dependency: {e}",
                dependency=dependency_name,
                fallback_available=fallback
            ) from e
        except MemoryError as e:
            raise FileAnalysisError("File too large or insufficient memory") from e
        except RecursionError as e:
            raise ComplexityError("Code structure too complex (recursion limit exceeded)") from e
        except Exception as e:
            # Convert unexpected exceptions to base SemanticRefactorError
            if isinstance(e, SemanticRefactorError):
                raise
            raise SemanticRefactorError(f"Unexpected error during analysis: {e}") from e
    
    return wrapper


def create_error_response(error: Exception) -> Dict[str, Any]:
    """
    Create a standardized error response dictionary.
    
    Args:
        error: Exception to convert to response
        
    Returns:
        Dictionary with error information
    """
    if isinstance(error, SemanticRefactorError):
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
    Validate that a file path exists and is a Python file.
    
    Args:
        file_path: Path to validate
        
    Raises:
        FileAnalysisError: If file doesn't exist or isn't a Python file
    """
    import os
    from pathlib import Path
    
    path = Path(file_path)
    
    if not path.exists():
        raise FileAnalysisError(f"File not found: {file_path}", file_path=file_path)
    
    if not path.is_file():
        raise FileAnalysisError(f"Path is not a file: {file_path}", file_path=file_path)
    
    if path.suffix.lower() != '.py':
        raise FileAnalysisError(f"Not a Python file: {file_path}", file_path=file_path)
    
    try:
        # Test read access and basic file validity
        with open(path, 'r', encoding='utf-8') as f:
            f.read(1)  # Read just one character to test access
    except PermissionError:
        raise FileAnalysisError(f"No read permission for file: {file_path}", file_path=file_path)
    except UnicodeDecodeError:
        raise FileAnalysisError(f"File encoding error: {file_path}", file_path=file_path)