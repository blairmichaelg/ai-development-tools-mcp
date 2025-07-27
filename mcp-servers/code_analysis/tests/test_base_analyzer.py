#!/usr/bin/env python3
"""
Comprehensive test suite for BaseAnalyzer
Tests core functionality: file safety, I/O, tool execution, error handling
Target coverage: ~85% of base_analyzer.py
"""

import pytest
import os
import tempfile
import subprocess
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path
import time

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis.analyzers.base_analyzer import BaseAnalyzer
from code_analysis.core.errors import (
    CodeAnalysisError, FileSystemError, SecurityError, AnalysisError,
    ErrorCode
)


class TestBaseAnalyzerInitialization:
    """Test BaseAnalyzer initialization and basic setup."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_init_success(self, mock_get_logger, mock_get_config):
        """Test successful analyzer initialization."""
        mock_config = Mock()
        mock_logger = Mock()
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer("test_analyzer")
        
        assert analyzer.config == mock_config
        assert analyzer.logger == mock_logger
        assert analyzer.analyzer_name == "test_analyzer"
        mock_get_logger.assert_called_once_with("analyzer.test_analyzer")
        mock_logger.info.assert_called_once_with("Initialized test_analyzer analyzer")
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_init_default_name(self, mock_get_logger, mock_get_config):
        """Test initialization with default analyzer name."""
        mock_config = Mock()
        mock_logger = Mock()
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        assert analyzer.analyzer_name == "base"
        mock_get_logger.assert_called_once_with("analyzer.base")


class TestFilePathSafety:
    """Test file path safety validation and security checks."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_get_safe_directories(self, mock_get_logger, mock_get_config):
        """Test retrieval of safe directories from config."""
        mock_config = Mock()
        mock_config.security.allowed_directories = ["/safe/path1", "/safe/path2"]
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = Mock()
        
        analyzer = BaseAnalyzer()
        safe_dirs = analyzer._get_safe_directories()
        
        assert safe_dirs == ["/safe/path1", "/safe/path2"]
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_is_safe_path_allowed(self, mock_get_logger, mock_get_config):
        """Test path safety check for allowed paths."""
        mock_config = Mock()
        mock_config.security.allowed_directories = [os.path.normpath(os.path.abspath("/safe"))]
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        # Test safe path
        with patch('os.path.normpath') as mock_normpath, \
             patch('os.path.abspath') as mock_abspath:
            mock_abspath.return_value = "/safe/file.py"
            mock_normpath.return_value = "/safe/file.py"
            
            result = analyzer._is_safe_path("/safe/file.py")
            assert result is True
            mock_logger.warning.assert_not_called()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_is_safe_path_denied(self, mock_get_logger, mock_get_config):
        """Test path safety check for forbidden paths."""
        mock_config = Mock()
        mock_config.security.allowed_directories = ["/safe"]
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        # Test unsafe path
        with patch('os.path.normpath') as mock_normpath, \
             patch('os.path.abspath') as mock_abspath:
            mock_abspath.return_value = "/dangerous/file.py"
            mock_normpath.return_value = "/dangerous/file.py"
            
            result = analyzer._is_safe_path("/dangerous/file.py")
            assert result is False
            mock_logger.warning.assert_called_once()


class TestFileSizeValidation:
    """Test file size validation and limits."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_check_file_size_success(self, mock_get_logger, mock_get_config):
        """Test successful file size validation."""
        mock_config = Mock()
        mock_config.security.max_file_size = 1000000  # 1MB
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.getsize', return_value=500000):  # 500KB
            analyzer._check_file_size("/test/file.py")  # Should not raise
            mock_logger.debug.assert_called_once()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_check_file_size_too_large(self, mock_get_logger, mock_get_config):
        """Test file size validation failure for oversized files."""
        mock_config = Mock()
        mock_config.security.max_file_size = 1000  # 1KB limit
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = Mock()
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.getsize', return_value=5000):  # 5KB file
            with pytest.raises(FileSystemError) as exc_info:
                analyzer._check_file_size("/test/large_file.py")
            
            assert exc_info.value.error_code == ErrorCode.FILE_TOO_LARGE
            assert "File too large" in str(exc_info.value)
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_check_file_size_os_error(self, mock_get_logger, mock_get_config):
        """Test file size validation with OS error."""
        mock_config = Mock()
        mock_config.security.max_file_size = 1000000
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = Mock()
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.getsize', side_effect=OSError("Permission denied")):
            with pytest.raises(FileSystemError) as exc_info:
                analyzer._check_file_size("/test/file.py")
            
            assert exc_info.value.error_code == ErrorCode.FILE_ACCESS_DENIED
            assert "Could not check file size" in str(exc_info.value)


class TestSafeFileReading:
    """Test safe file reading with multiple encodings and error handling."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_read_file_safely_success(self, mock_get_logger, mock_get_config):
        """Test successful file reading with UTF-8."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        test_content = "print('Hello, World!')"
        
        with patch.object(analyzer, '_is_safe_path', return_value=True), \
             patch.object(analyzer, '_check_file_size'), \
             patch('builtins.open', mock_open_multiple_encodings(test_content)):
            
            result = analyzer._read_file_safely("/test/file.py")
            assert result == test_content
            mock_logger.debug.assert_called()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_read_file_safely_unsafe_path(self, mock_get_logger, mock_get_config):
        """Test file reading with unsafe path."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = Mock()
        
        analyzer = BaseAnalyzer()
        
        with patch.object(analyzer, '_is_safe_path', return_value=False), \
             patch('code_analysis.analyzers.base_analyzer.access_denied_error') as mock_error:
            mock_error.side_effect = SecurityError("Access denied", ErrorCode.UNAUTHORIZED_ACCESS, {})
            
            with pytest.raises(SecurityError):
                analyzer._read_file_safely("/dangerous/file.py")
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_read_file_safely_encoding_fallback(self, mock_get_logger, mock_get_config):
        """Test file reading with encoding fallback."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        test_content = "print('Hello, World!')"
        
        with patch.object(analyzer, '_is_safe_path', return_value=True), \
             patch.object(analyzer, '_check_file_size'), \
             patch('builtins.open', mock_open_encoding_fallback(test_content)):
            
            result = analyzer._read_file_safely("/test/file.py")
            assert result == test_content
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_read_file_safely_all_encodings_fail(self, mock_get_logger, mock_get_config):
        """Test file reading when all encodings fail."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch.object(analyzer, '_is_safe_path', return_value=True), \
             patch.object(analyzer, '_check_file_size'), \
             patch('builtins.open', side_effect=UnicodeDecodeError('utf-8', b'', 0, 1, 'test')):
            
            with pytest.raises(FileSystemError) as exc_info:
                analyzer._read_file_safely("/test/file.py")
            
            assert exc_info.value.error_code == ErrorCode.FILE_ENCODING_ERROR
            assert "Could not decode file" in str(exc_info.value)


class TestToolExecution:
    """Test external tool execution with safety, timeouts, and error handling."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_run_tool_safely_success(self, mock_get_logger, mock_get_config):
        """Test successful tool execution."""
        mock_config = Mock()
        mock_config.tools.timeout = 30
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "success output"
        mock_result.stderr = ""
        
        with patch('subprocess.run', return_value=mock_result), \
             patch('time.time', side_effect=[1000.0, 1001.5]):  # 1.5s execution
            
            result = analyzer._run_tool_safely(["echo", "test"], "input")
            
            assert result["success"] is True
            assert result["stdout"] == "success output"
            assert result["stderr"] == ""
            assert result["returncode"] == 0
            assert result["duration"] == 1.5
            mock_logger.log_tool_execution.assert_called()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_run_tool_safely_failure(self, mock_get_logger, mock_get_config):
        """Test tool execution with non-zero return code."""
        mock_config = Mock()
        mock_config.tools.timeout = 30
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "error output"
        
        with patch('subprocess.run', return_value=mock_result), \
             patch('time.time', side_effect=[1000.0, 1001.0]):
            
            result = analyzer._run_tool_safely(["failing_tool"])
            
            assert result["success"] is False
            assert result["returncode"] == 1
            assert result["stderr"] == "error output"
            mock_logger.log_tool_execution.assert_called()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_run_tool_safely_timeout(self, mock_get_logger, mock_get_config):
        """Test tool execution timeout handling."""
        mock_config = Mock()
        mock_config.tools.timeout = 5
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('subprocess.run', side_effect=subprocess.TimeoutExpired("cmd", 5)), \
             patch('time.time', side_effect=[1000.0, 1005.1]), \
             patch('code_analysis.analyzers.base_analyzer.tool_timeout_error') as mock_error:
            mock_error.side_effect = AnalysisError("Timeout", ErrorCode.TOOL_TIMEOUT, {})
            
            with pytest.raises(AnalysisError):
                analyzer._run_tool_safely(["slow_tool"])
            
            mock_error.assert_called_once_with("slow_tool", 5)
            mock_logger.log_tool_execution.assert_called()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_run_tool_safely_exception(self, mock_get_logger, mock_get_config):
        """Test tool execution with unexpected exception."""
        mock_config = Mock()
        mock_config.tools.timeout = 30
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('subprocess.run', side_effect=OSError("Command not found")), \
             patch('time.time', side_effect=[1000.0, 1000.1]), \
             patch('code_analysis.analyzers.base_analyzer.tool_execution_error') as mock_error:
            mock_error.side_effect = AnalysisError("Execution failed", ErrorCode.TOOL_EXECUTION_FAILED, {})
            
            with pytest.raises(AnalysisError):
                analyzer._run_tool_safely(["nonexistent_tool"])
            
            mock_error.assert_called_once_with("nonexistent_tool", "Command not found")


class TestFilePathValidation:
    """Test comprehensive file path validation."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_validate_file_path_success(self, mock_get_logger, mock_get_config):
        """Test successful file path validation."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.exists', return_value=True), \
             patch.object(analyzer, '_is_safe_path', return_value=True), \
             patch('os.path.isfile', return_value=True):
            
            analyzer.validate_file_path("/test/file.py")  # Should not raise
            mock_logger.debug.assert_called()
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_validate_file_path_not_exists(self, mock_get_logger, mock_get_config):
        """Test file path validation for non-existent file."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.exists', return_value=False), \
             patch('code_analysis.analyzers.base_analyzer.file_not_found_error') as mock_error:
            mock_error.side_effect = FileSystemError("File not found", ErrorCode.FILE_NOT_FOUND, {})
            
            with pytest.raises(FileSystemError):
                analyzer.validate_file_path("/nonexistent/file.py")
            
            mock_error.assert_called_once_with("/nonexistent/file.py")
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_validate_file_path_unsafe(self, mock_get_logger, mock_get_config):
        """Test file path validation for unsafe path."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.exists', return_value=True), \
             patch.object(analyzer, '_is_safe_path', return_value=False), \
             patch('code_analysis.analyzers.base_analyzer.access_denied_error') as mock_error:
            mock_error.side_effect = SecurityError("Access denied", ErrorCode.UNAUTHORIZED_ACCESS, {})
            
            with pytest.raises(SecurityError):
                analyzer.validate_file_path("/dangerous/file.py")
            
            mock_error.assert_called_once_with("/dangerous/file.py")
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_validate_file_path_not_file(self, mock_get_logger, mock_get_config):
        """Test file path validation for directory instead of file."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        analyzer = BaseAnalyzer()
        
        with patch('os.path.exists', return_value=True), \
             patch.object(analyzer, '_is_safe_path', return_value=True), \
             patch('os.path.isfile', return_value=False):
            
            with pytest.raises(FileSystemError) as exc_info:
                analyzer.validate_file_path("/test/directory")
            
            assert exc_info.value.error_code == ErrorCode.INVALID_FILE_TYPE
            assert "Path is not a file" in str(exc_info.value)


class TestAnalysisContext:
    """Test analysis context generation."""
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_get_analysis_context_existing_file(self, mock_get_logger, mock_get_config):
        """Test analysis context for existing file."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = Mock()
        
        analyzer = BaseAnalyzer("test_analyzer")
        
        with patch('os.path.exists', return_value=True), \
             patch('os.path.getsize', return_value=1024), \
             patch('datetime.datetime') as mock_datetime:
            
            mock_datetime.utcnow.return_value.isoformat.return_value = "2025-07-25T12:00:00.000000"
            
            context = analyzer.get_analysis_context("/test/file.py")
            
            assert context["analyzer"] == "test_analyzer"
            assert context["file_path"] == "/test/file.py"
            assert context["file_size"] == 1024
            assert context["timestamp"] == "2025-07-25T12:00:00.000000Z"
    
    @patch('code_analysis.analyzers.base_analyzer.get_config')
    @patch('code_analysis.analyzers.base_analyzer.get_logger')
    def test_get_analysis_context_nonexistent_file(self, mock_get_logger, mock_get_config):
        """Test analysis context for non-existent file."""
        mock_config = Mock()
        mock_get_config.return_value = mock_config
        mock_get_logger.return_value = Mock()
        
        analyzer = BaseAnalyzer("test_analyzer")
        
        with patch('os.path.exists', return_value=False), \
             patch('datetime.datetime') as mock_datetime:
            
            mock_datetime.utcnow.return_value.isoformat.return_value = "2025-07-25T12:00:00.000000"
            
            context = analyzer.get_analysis_context("/nonexistent/file.py")
            
            assert context["analyzer"] == "test_analyzer"
            assert context["file_path"] == "/nonexistent/file.py"
            assert context["file_size"] == 0
            assert context["timestamp"] == "2025-07-25T12:00:00.000000Z"


# Test helper functions
def mock_open_multiple_encodings(content):
    """Mock open function that succeeds on first encoding."""
    from unittest.mock import mock_open
    return mock_open(read_data=content)


def mock_open_encoding_fallback(content):
    """Mock open function that fails on UTF-8 but succeeds on UTF-16."""
    from unittest.mock import mock_open
    
    # Create two mock_open instances: first fails, second succeeds
    first_mock = Mock(side_effect=UnicodeDecodeError('utf-8', b'', 0, 1, 'test'))
    second_mock = mock_open(read_data=content)
    
    call_count = 0
    def side_effect(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return first_mock(*args, **kwargs)
        else:
            return second_mock(*args, **kwargs)
    
    return side_effect


if __name__ == "__main__":
    pytest.main([__file__, "-v"])