"""
Error Handling Module
Provides standardized error handling and response structures.
"""

import json
import traceback
from typing import Dict, Any, Optional, List
from enum import Enum
from dataclasses import dataclass, asdict
from .logger import get_logger

logger = get_logger("errors")


class ErrorCode(Enum):
    """Standardized error codes."""
    
    # General errors (100-199)
    UNKNOWN_ERROR = "E100"
    CONFIGURATION_ERROR = "E101"
    INITIALIZATION_ERROR = "E102"
    
    # File system errors (200-299)
    FILE_NOT_FOUND = "E200"
    FILE_ACCESS_DENIED = "E201"
    FILE_TOO_LARGE = "E202"
    FILE_ENCODING_ERROR = "E203"
    INVALID_FILE_TYPE = "E204"
    
    # Analysis errors (300-399)
    SYNTAX_ERROR = "E300"
    ANALYSIS_FAILED = "E301"
    TOOL_EXECUTION_FAILED = "E302"
    TOOL_TIMEOUT = "E303"
    TOOL_NOT_FOUND = "E304"
    INVALID_PARAMETERS = "E305"
    
    # Security errors (400-499)
    SECURITY_VIOLATION = "E400"
    PATH_TRAVERSAL = "E401"
    DANGEROUS_OPERATION = "E402"
    UNAUTHORIZED_ACCESS = "E403"
    
    # Cache errors (500-599)
    CACHE_ERROR = "E500"
    CACHE_BACKEND_UNAVAILABLE = "E501"
    
    # Network errors (600-699)
    NETWORK_ERROR = "E600"
    TIMEOUT_ERROR = "E601"
    CONNECTION_ERROR = "E602"


@dataclass
class ErrorDetail:
    """Detailed error information."""
    field: Optional[str] = None
    message: Optional[str] = None
    code: Optional[str] = None


@dataclass
class ErrorResponse:
    """Standardized error response structure."""
    success: bool = False
    error_code: str = ErrorCode.UNKNOWN_ERROR.value
    message: str = "An error occurred"
    details: Optional[List[ErrorDetail]] = None
    context: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None
    stack_trace: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error response to dictionary."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert error response to JSON string."""
        return json.dumps(self.to_dict(), default=str, indent=2)


class CodeAnalysisError(Exception):
    """Base exception class for code analysis errors."""
    
    def __init__(self, message: str, error_code: ErrorCode = ErrorCode.UNKNOWN_ERROR,
                 context: Optional[Dict[str, Any]] = None, details: Optional[List[ErrorDetail]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.context = context or {}
        self.details = details or []
    
    def to_response(self, include_stack_trace: bool = False) -> ErrorResponse:
        """Convert exception to standardized error response."""
        import datetime
        
        response = ErrorResponse(
            error_code=self.error_code.value,
            message=self.message,
            details=self.details,
            context=self.context,
            timestamp=datetime.datetime.utcnow().isoformat() + 'Z'
        )
        
        if include_stack_trace:
            response.stack_trace = traceback.format_exc()
        
        return response


class FileSystemError(CodeAnalysisError):
    """File system related errors."""
    pass


class AnalysisError(CodeAnalysisError):
    """Analysis operation errors."""
    pass


class SecurityError(CodeAnalysisError):
    """Security related errors."""
    pass


class ConfigurationError(CodeAnalysisError):
    """Configuration related errors."""
    pass


class CacheError(CodeAnalysisError):
    """Cache related errors."""
    pass


class ValidationError(CodeAnalysisError):
    """Input validation errors."""
    
    def __init__(self, message: str, field_errors: Optional[Dict[str, str]] = None,
                 context: Optional[Dict[str, Any]] = None):
        details = []
        if field_errors:
            details = [
                ErrorDetail(field=field, message=msg, code="VALIDATION_ERROR")
                for field, msg in field_errors.items()
            ]
        
        super().__init__(
            message=message,
            error_code=ErrorCode.INVALID_PARAMETERS,
            context=context,
            details=details
        )


def handle_error(func):
    """Decorator for standardized error handling."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except CodeAnalysisError as e:
            # Log the error
            logger.log_error_with_context(e, e.context)
            # Return structured error response
            return e.to_response().to_json()
        except Exception as e:
            # Convert unexpected errors to CodeAnalysisError
            analysis_error = CodeAnalysisError(
                message=f"Unexpected error in {func.__name__}: {str(e)}",
                error_code=ErrorCode.UNKNOWN_ERROR,
                context={'function': func.__name__, 'args': str(args)[:200]}
            )
            logger.log_error_with_context(analysis_error, analysis_error.context)
            return analysis_error.to_response(include_stack_trace=True).to_json()
    
    return wrapper


def create_error_response(error_code: ErrorCode, message: str, 
                         context: Optional[Dict[str, Any]] = None,
                         details: Optional[List[ErrorDetail]] = None) -> str:
    """Create a standardized error response JSON string."""
    error = CodeAnalysisError(
        message=message,
        error_code=error_code,
        context=context,
        details=details
    )
    return error.to_response().to_json()


def create_success_response(data: Any, message: str = "Operation completed successfully") -> str:
    """Create a standardized success response JSON string."""
    response = {
        "success": True,
        "message": message,
        "data": data,
        "timestamp": __import__('datetime').datetime.utcnow().isoformat() + 'Z'
    }
    return json.dumps(response, default=str, indent=2)


class ErrorCollector:
    """Collects and manages multiple errors during batch operations."""
    
    def __init__(self):
        self.errors: List[ErrorResponse] = []
        self.warnings: List[str] = []
    
    def add_error(self, error: CodeAnalysisError) -> None:
        """Add an error to the collection."""
        self.errors.append(error.to_response())
    
    def add_warning(self, message: str) -> None:
        """Add a warning message."""
        self.warnings.append(message)
    
    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return len(self.errors) > 0
    
    def has_warnings(self) -> bool:
        """Check if there are any warnings."""
        return len(self.warnings) > 0
    
    def get_summary(self) -> Dict[str, Any]:
        """Get error summary."""
        return {
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": [error.to_dict() for error in self.errors],
            "warnings": self.warnings
        }
    
    def to_json(self) -> str:
        """Convert error collection to JSON."""
        return json.dumps(self.get_summary(), default=str, indent=2)


# Common error factories

def file_not_found_error(file_path: str) -> CodeAnalysisError:
    """Create file not found error."""
    return FileSystemError(
        message=f"File not found: {file_path}",
        error_code=ErrorCode.FILE_NOT_FOUND,
        context={"file_path": file_path}
    )


def access_denied_error(file_path: str) -> CodeAnalysisError:
    """Create access denied error."""
    return SecurityError(
        message=f"Access denied to file: {file_path}",
        error_code=ErrorCode.FILE_ACCESS_DENIED,
        context={"file_path": file_path}
    )


def tool_execution_error(tool_name: str, error_message: str) -> CodeAnalysisError:
    """Create tool execution error."""
    return AnalysisError(
        message=f"Tool execution failed: {tool_name} - {error_message}",
        error_code=ErrorCode.TOOL_EXECUTION_FAILED,
        context={"tool_name": tool_name, "error_message": error_message}
    )


def tool_timeout_error(tool_name: str, timeout: int) -> CodeAnalysisError:
    """Create tool timeout error."""
    return AnalysisError(
        message=f"Tool execution timed out: {tool_name} (timeout: {timeout}s)",
        error_code=ErrorCode.TOOL_TIMEOUT,
        context={"tool_name": tool_name, "timeout": timeout}
    )


def syntax_error_from_exception(file_path: str, syntax_error: SyntaxError) -> CodeAnalysisError:
    """Create analysis error from Python SyntaxError."""
    return AnalysisError(
        message=f"Syntax error in {file_path}: {syntax_error.msg}",
        error_code=ErrorCode.SYNTAX_ERROR,
        context={
            "file_path": file_path,
            "line": syntax_error.lineno,
            "offset": syntax_error.offset,
            "text": syntax_error.text
        }
    )


def validation_error_from_dict(field_errors: Dict[str, str]) -> ValidationError:
    """Create validation error from field error dictionary."""
    message = f"Validation failed for {len(field_errors)} field(s)"
    return ValidationError(message=message, field_errors=field_errors)