"""
Enhanced Base Analyzer - Common functionality for all analyzers.

Integrates with new core modules for configuration, logging, caching, and error handling.
"""

import os
import subprocess
from typing import List, Dict, Any, Optional
from pathlib import Path
from ..core.config import get_config
from ..core.logger import get_logger
from ..core.errors import (
    CodeAnalysisError, FileSystemError, SecurityError, AnalysisError,
    ErrorCode, file_not_found_error, access_denied_error, 
    tool_execution_error, tool_timeout_error
)


class BaseAnalyzer:
    """Enhanced base class for all code analyzers with integrated core functionality."""
    
    def __init__(self, analyzer_name: str = "base"):
        self.config = get_config()
        self.logger = get_logger(f"analyzer.{analyzer_name}")
        self.analyzer_name = analyzer_name
        
        # Log initialization
        self.logger.info(f"Initialized {analyzer_name} analyzer")
    
    def _get_safe_directories(self) -> List[str]:
        """Get list of safe directories from configuration."""
        return self.config.security.allowed_directories
    
    def _is_safe_path(self, file_path: str) -> bool:
        """Check if file path is in allowed directories."""
        abs_path = os.path.normpath(os.path.abspath(file_path))
        allowed_dirs = self._get_safe_directories()
        
        is_safe = any(abs_path.startswith(safe_dir) for safe_dir in allowed_dirs)
        
        if not is_safe:
            self.logger.warning(f"Path access denied: {file_path}", 
                              attempted_path=abs_path,
                              allowed_directories=allowed_dirs)
        
        return is_safe
    
    def _check_file_size(self, file_path: str) -> None:
        """Check if file size is within limits."""
        try:
            file_size = os.path.getsize(file_path)
            max_size = self.config.security.max_file_size
            
            if file_size > max_size:
                raise FileSystemError(
                    message=f"File too large: {file_size} bytes (max: {max_size})",
                    error_code=ErrorCode.FILE_TOO_LARGE,
                    context={"file_path": file_path, "size": file_size, "max_size": max_size}
                )
                
            self.logger.debug(f"File size check passed: {file_size} bytes", 
                            file_path=file_path, size=file_size)
                            
        except OSError as e:
            raise FileSystemError(
                message=f"Could not check file size: {str(e)}",
                error_code=ErrorCode.FILE_ACCESS_DENIED,
                context={"file_path": file_path, "os_error": str(e)}
            )
    
    def _read_file_safely(self, file_path: str) -> str:
        """Safely read file content with enhanced error handling."""
        # Validate path safety
        if not self._is_safe_path(file_path):
            raise access_denied_error(file_path)
        
        # Check file size
        self._check_file_size(file_path)
        
        # Try different encodings
        encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                
                self.logger.debug(f"File read successfully with {encoding} encoding",
                                file_path=file_path, 
                                encoding=encoding,
                                content_length=len(content))
                return content
                
            except (UnicodeDecodeError, UnicodeError) as e:
                self.logger.debug(f"Failed to read with {encoding}: {str(e)}",
                                file_path=file_path, encoding=encoding)
                continue
            except Exception as e:
                self.logger.error(f"Unexpected error reading file: {str(e)}",
                                file_path=file_path, encoding=encoding)
                raise FileSystemError(
                    message=f"Failed to read file: {str(e)}",
                    error_code=ErrorCode.FILE_ACCESS_DENIED,
                    context={"file_path": file_path, "encoding": encoding, "error": str(e)}
                )
        
        # If all encodings failed
        raise FileSystemError(
            message=f"Could not decode file with any encoding: {', '.join(encodings)}",
            error_code=ErrorCode.FILE_ENCODING_ERROR,
            context={"file_path": file_path, "attempted_encodings": encodings}
        )
    
    def _run_tool_safely(self, cmd: List[str], input_text: str = None) -> Dict[str, Any]:
        """Run external tool safely with enhanced error handling and logging."""
        tool_name = cmd[0] if cmd else "unknown"
        timeout = self.config.tools.timeout
        
        self.logger.log_function_call("_run_tool_safely", 
                                    tool=tool_name, 
                                    timeout=timeout,
                                    has_input=input_text is not None)
        
        import time
        start_time = time.time()
        
        try:
            # Prepare environment
            env = os.environ.copy()
            
            result = subprocess.run(
                cmd,
                input=input_text,
                text=True,
                capture_output=True,
                timeout=timeout,
                cwd=os.getcwd(),
                env=env,
                check=False  # Don't raise CalledProcessError automatically
            )
            
            duration = time.time() - start_time
            success = result.returncode == 0
            
            # Log tool execution
            self.logger.log_tool_execution(
                tool_name=tool_name,
                file_path=input_text[:100] if input_text else "N/A",
                success=success,
                duration=duration,
                return_code=result.returncode,
                stdout_length=len(result.stdout) if result.stdout else 0,
                stderr_length=len(result.stderr) if result.stderr else 0
            )
            
            return {
                "success": success,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
                "duration": duration
            }
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            error_msg = f"Tool execution timed out after {timeout}s"
            
            self.logger.log_tool_execution(
                tool_name=tool_name,
                file_path="N/A",
                success=False,
                duration=duration,
                error=error_msg
            )
            
            raise tool_timeout_error(tool_name, timeout)
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            
            self.logger.log_tool_execution(
                tool_name=tool_name,
                file_path="N/A", 
                success=False,
                duration=duration,
                error=error_msg
            )
            
            raise tool_execution_error(tool_name, error_msg)
    
    def validate_file_path(self, file_path: str) -> None:
        """Validate file path exists and is accessible with enhanced error handling."""
        self.logger.debug(f"Validating file path: {file_path}")
        
        if not os.path.exists(file_path):
            self.logger.error(f"File not found: {file_path}")
            raise file_not_found_error(file_path)
        
        if not self._is_safe_path(file_path):
            self.logger.error(f"Access denied to file: {file_path}")
            raise access_denied_error(file_path)
        
        # Additional validations
        if not os.path.isfile(file_path):
            raise FileSystemError(
                message=f"Path is not a file: {file_path}",
                error_code=ErrorCode.INVALID_FILE_TYPE,
                context={"file_path": file_path}
            )
        
        self.logger.debug(f"File path validation passed: {file_path}")
    
    def get_analysis_context(self, file_path: str) -> Dict[str, Any]:
        """Get common analysis context information."""
        return {
            "analyzer": self.analyzer_name,
            "file_path": file_path,
            "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
            "timestamp": __import__('datetime').datetime.utcnow().isoformat() + 'Z'
        }