#!/usr/bin/env python3
"""
Comprehensive test suite for core.errors module
Tests error handling, codes, custom exceptions, and error response formatting
Target coverage: ~90% of core/errors.py
"""

import pytest
import json
from unittest.mock import Mock, patch
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis.core.errors import (
    ErrorCode, CodeAnalysisError, FileSystemError, SecurityError, 
    AnalysisError, CacheError, ConfigurationError, ValidationError,
    file_not_found_error, access_denied_error, tool_execution_error,
    tool_timeout_error, syntax_error_from_exception, validation_error_from_dict
)


class TestErrorCode:
    """Test ErrorCode enum values and categories."""
    
    def test_general_error_codes(self):
        """Test general error code values."""
        assert ErrorCode.UNKNOWN_ERROR.value == "E100"
        assert ErrorCode.CONFIGURATION_ERROR.value == "E101"
        assert ErrorCode.INITIALIZATION_ERROR.value == "E102"
    
    def test_file_system_error_codes(self):
        """Test file system error code values."""
        assert ErrorCode.FILE_NOT_FOUND.value == "E200"
        assert ErrorCode.FILE_ACCESS_DENIED.value == "E201"
        assert ErrorCode.FILE_TOO_LARGE.value == "E202"
        assert ErrorCode.FILE_ENCODING_ERROR.value == "E203"
        assert ErrorCode.INVALID_FILE_TYPE.value == "E204"
    
    def test_analysis_error_codes(self):
        """Test analysis error code values."""
        assert ErrorCode.SYNTAX_ERROR.value == "E300"
        assert ErrorCode.ANALYSIS_FAILED.value == "E301"
        assert ErrorCode.TOOL_EXECUTION_FAILED.value == "E302"
        assert ErrorCode.TOOL_TIMEOUT.value == "E303"
        assert ErrorCode.TOOL_NOT_FOUND.value == "E304"
        assert ErrorCode.INVALID_PARAMETERS.value == "E305"
    
    def test_security_error_codes(self):
        """Test security error code values."""
        assert ErrorCode.SECURITY_VIOLATION.value == "E400"
        assert ErrorCode.PATH_TRAVERSAL.value == "E401"
        assert ErrorCode.DANGEROUS_OPERATION.value == "E402"
        assert ErrorCode.UNAUTHORIZED_ACCESS.value == "E403"
    
    def test_cache_error_codes(self):
        """Test cache error code values."""
        assert ErrorCode.CACHE_ERROR.value == "E500"
        assert ErrorCode.CACHE_BACKEND_UNAVAILABLE.value == "E501"
    
    def test_network_error_codes(self):
        """Test network error code values."""
        assert ErrorCode.NETWORK_ERROR.value == "E600"
    
    def test_error_code_enum_completeness(self):
        """Test that all expected error codes are present."""
        codes = [code.value for code in ErrorCode]
        expected_categories = ["E100", "E200", "E300", "E400", "E500", "E600"]
        
        for category in expected_categories:
            assert any(code.startswith(category[:-1]) for code in codes), f"Missing codes in {category} category"


class TestCodeAnalysisError:
    """Test base CodeAnalysisError exception class."""
    
    def test_basic_initialization(self):
        """Test basic error initialization."""
        error = CodeAnalysisError(
            message="Test error",
            error_code=ErrorCode.UNKNOWN_ERROR,
            context={"key": "value"}
        )
        
        assert str(error) == "Test error"
        assert error.error_code == ErrorCode.UNKNOWN_ERROR
        assert error.context == {"key": "value"}
        # CodeAnalysisError doesn't have timestamp directly
        response = error.to_response()
        assert response.timestamp is not None
    
    def test_initialization_without_context(self):
        """Test error initialization without context."""
        error = CodeAnalysisError(
            message="Test error",
            error_code=ErrorCode.CONFIGURATION_ERROR
        )
        
        assert str(error) == "Test error"
        assert error.error_code == ErrorCode.CONFIGURATION_ERROR
        assert error.context == {}
    
    def test_to_response_method(self):
        """Test error serialization to ErrorResponse."""
        error = CodeAnalysisError(
            message="Test error",
            error_code=ErrorCode.UNKNOWN_ERROR,
            context={"key": "value"}
        )
        
        response = error.to_response()
        
        assert response.message == "Test error"
        assert response.error_code == "E100"
        assert response.context == {"key": "value"}
        assert response.timestamp is not None
        assert response.success is False
    
    def test_to_response_json(self):
        """Test error response serialization to JSON."""
        error = CodeAnalysisError(
            message="Test error",
            error_code=ErrorCode.UNKNOWN_ERROR,
            context={"key": "value"}
        )
        
        response = error.to_response()
        json_str = response.to_json()
        parsed = json.loads(json_str)
        
        assert parsed["message"] == "Test error"
        assert parsed["error_code"] == "E100"
        assert parsed["context"] == {"key": "value"}
        assert "timestamp" in parsed


class TestSpecializedExceptions:
    """Test specialized exception classes."""
    
    def test_file_system_error(self):
        """Test FileSystemError specialization."""
        error = FileSystemError(
            message="File not found",
            error_code=ErrorCode.FILE_NOT_FOUND,
            context={"file_path": "/test/file.py"}
        )
        
        assert isinstance(error, CodeAnalysisError)
        assert str(error) == "File not found"
        assert error.error_code == ErrorCode.FILE_NOT_FOUND
        assert error.context["file_path"] == "/test/file.py"
        
        response = error.to_response()
        assert response.error_code == "E200"
    
    def test_security_error(self):
        """Test SecurityError specialization."""
        error = SecurityError(
            message="Access denied",
            error_code=ErrorCode.SECURITY_VIOLATION,
            context={"path": "/dangerous/path"}
        )
        
        assert isinstance(error, CodeAnalysisError)
        assert str(error) == "Access denied"
        assert error.error_code == ErrorCode.SECURITY_VIOLATION
        
        response = error.to_response()
        assert response.error_code == "E400"
    
    def test_analysis_error(self):
        """Test AnalysisError specialization."""
        error = AnalysisError(
            message="Analysis failed",
            error_code=ErrorCode.ANALYSIS_FAILED,
            context={"tool": "flake8"}
        )
        
        assert isinstance(error, CodeAnalysisError)
        assert str(error) == "Analysis failed"
        assert error.error_code == ErrorCode.ANALYSIS_FAILED
        
        response = error.to_response()
        assert response.error_code == "E301"
    
    def test_cache_error(self):
        """Test CacheError specialization."""
        error = CacheError(
            message="Cache unavailable",
            error_code=ErrorCode.CACHE_BACKEND_UNAVAILABLE,
            context={"backend": "redis"}
        )
        
        assert isinstance(error, CodeAnalysisError)
        assert str(error) == "Cache unavailable"
        assert error.error_code == ErrorCode.CACHE_BACKEND_UNAVAILABLE
        
        response = error.to_response()
        assert response.error_code == "E501"
    
    def test_validation_error(self):
        """Test ValidationError specialization."""
        error = ValidationError(
            message="Validation failed",
            field_errors={"email": "Invalid format"},
            context={"form": "user_registration"}
        )
        
        assert isinstance(error, CodeAnalysisError)
        assert str(error) == "Validation failed"
        assert error.error_code == ErrorCode.INVALID_PARAMETERS
        
        response = error.to_response()
        assert response.error_code == "E305"


class TestErrorHelperFunctions:
    """Test error helper/factory functions."""
    
    def test_file_not_found_error(self):
        """Test file_not_found_error helper function."""
        error = file_not_found_error("/test/file.py")
        
        assert isinstance(error, FileSystemError)
        assert error.error_code == ErrorCode.FILE_NOT_FOUND
        assert "/test/file.py" in str(error)
        assert error.context["file_path"] == "/test/file.py"
    
    def test_access_denied_error(self):
        """Test access_denied_error helper function."""
        error = access_denied_error("/secure/file.py")
        
        assert isinstance(error, SecurityError)
        assert error.error_code == ErrorCode.FILE_ACCESS_DENIED
        assert "/secure/file.py" in str(error)
        assert error.context["file_path"] == "/secure/file.py"
    
    def test_tool_execution_error(self):
        """Test tool_execution_error helper function."""
        error = tool_execution_error("flake8", "Command not found")
        
        assert isinstance(error, AnalysisError)
        assert error.error_code == ErrorCode.TOOL_EXECUTION_FAILED
        assert "flake8" in str(error)
        assert "Command not found" in str(error)
        assert error.context["tool_name"] == "flake8"
        assert error.context["error_message"] == "Command not found"
    
    def test_tool_timeout_error(self):
        """Test tool_timeout_error helper function."""
        error = tool_timeout_error("pylint", 30)
        
        assert isinstance(error, AnalysisError)
        assert error.error_code == ErrorCode.TOOL_TIMEOUT
        assert "pylint" in str(error)
        assert "30" in str(error)
        assert error.context["tool_name"] == "pylint"
        assert error.context["timeout"] == 30
    
    def test_syntax_error_from_exception(self):
        """Test syntax_error_from_exception helper function."""
        syntax_err = SyntaxError("unexpected EOF while parsing")
        syntax_err.lineno = 10
        syntax_err.offset = 5
        syntax_err.text = "print('hello'"
        
        error = syntax_error_from_exception("/test/file.py", syntax_err)
        
        assert isinstance(error, AnalysisError)
        assert error.error_code == ErrorCode.SYNTAX_ERROR
        assert "unexpected EOF" in str(error)
        assert error.context["file_path"] == "/test/file.py"
        assert error.context["line"] == 10
        assert error.context["offset"] == 5
    
    def test_validation_error_from_dict(self):
        """Test validation_error_from_dict helper function."""
        field_errors = {"email": "Invalid format", "age": "Must be positive"}
        
        error = validation_error_from_dict(field_errors)
        
        assert isinstance(error, ValidationError)
        assert error.error_code == ErrorCode.INVALID_PARAMETERS
        assert "2 field(s)" in str(error)
        assert len(error.details) == 2


class TestErrorContextHandling:
    """Test error context and metadata handling."""
    
    def test_error_with_complex_context(self):
        """Test error with complex nested context."""
        complex_context = {
            "file_info": {
                "path": "/test/file.py",
                "size": 1024,
                "encoding": "utf-8"
            },
            "analysis_config": {
                "tools": ["flake8", "pylint"],
                "timeout": 30
            },
            "metadata": {
                "user": "test_user",
                "timestamp": "2025-07-25T12:00:00Z"
            }
        }
        
        error = CodeAnalysisError(
            message="Complex error",
            error_code=ErrorCode.ANALYSIS_FAILED,
            context=complex_context
        )
        
        assert error.context == complex_context
        
        # Test JSON serialization with complex context
        response = error.to_response()
        json_str = response.to_json()
        parsed = json.loads(json_str)
        assert parsed["context"]["file_info"]["path"] == "/test/file.py"
        assert parsed["context"]["analysis_config"]["tools"] == ["flake8", "pylint"]
    
    def test_error_context_modification(self):
        """Test that error context can be modified after creation."""
        original_context = {"key": "value"}
        
        error = CodeAnalysisError(
            message="Test error",
            error_code=ErrorCode.UNKNOWN_ERROR,
            context=original_context
        )
        
        # Modify error context
        error.context["new_key"] = "new_value"
        
        # The context is shared so modification affects both
        assert "new_key" in error.context
        assert error.context["new_key"] == "new_value"
    
    def test_error_timestamp_generation(self):
        """Test that error response timestamp is automatically generated."""
        import datetime
        
        before_time = datetime.datetime.utcnow()
        error = CodeAnalysisError(
            message="Test error",
            error_code=ErrorCode.UNKNOWN_ERROR
        )
        response = error.to_response()
        after_time = datetime.datetime.utcnow()
        
        # Parse timestamp from response
        error_time = datetime.datetime.fromisoformat(response.timestamp.replace('Z', '+00:00'))
        
        assert before_time <= error_time.replace(tzinfo=None) <= after_time


class TestErrorInheritance:
    """Test error inheritance and polymorphism."""
    
    def test_inheritance_chain(self):
        """Test that all custom errors inherit from CodeAnalysisError."""
        file_error = FileSystemError("test", ErrorCode.FILE_NOT_FOUND, {})
        security_error = SecurityError("test", ErrorCode.SECURITY_VIOLATION, {})
        analysis_error = AnalysisError("test", ErrorCode.ANALYSIS_FAILED, {})
        cache_error = CacheError("test", ErrorCode.CACHE_ERROR, {})
        config_error = ConfigurationError("test", ErrorCode.CONFIGURATION_ERROR, {})
        
        assert isinstance(file_error, CodeAnalysisError)
        assert isinstance(security_error, CodeAnalysisError)
        assert isinstance(analysis_error, CodeAnalysisError)
        assert isinstance(cache_error, CodeAnalysisError)
        assert isinstance(config_error, CodeAnalysisError)
    
    def test_polymorphic_handling(self):
        """Test polymorphic error handling."""
        errors = [
            FileSystemError("File error", ErrorCode.FILE_NOT_FOUND, {}),
            SecurityError("Security error", ErrorCode.SECURITY_VIOLATION, {}),
            AnalysisError("Analysis error", ErrorCode.ANALYSIS_FAILED, {})
        ]
        
        # All should be handleable as CodeAnalysisError
        for error in errors:
            assert hasattr(error, "to_response")
            assert hasattr(error, "error_code")
            assert hasattr(error, "context")
            assert hasattr(error, "message")
            
            # All should serialize properly via response
            response = error.to_response()
            assert hasattr(response, "message")
            assert hasattr(response, "error_code")
            assert hasattr(response, "context")
            assert hasattr(response, "timestamp")
            assert hasattr(response, "success")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])