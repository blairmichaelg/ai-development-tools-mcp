"""
Shared file operations for semantic-refactor server.

Eliminates code duplication by providing common file I/O operations.
"""

import os
import ast
import time
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass

from ..core import get_config, get_ast_cache
from ..core.errors import FileAnalysisError, handle_analysis_errors


@dataclass
class FileInfo:
    """Information about a Python file."""
    path: str
    size: int
    modified_time: float
    lines: int
    encoding: str = 'utf-8'
    is_valid_python: bool = True
    syntax_error: Optional[str] = None


@handle_analysis_errors
def read_python_file(file_path: str) -> Tuple[str, ast.AST]:
    """
    Read and parse a Python file with caching.
    
    Args:
        file_path: Path to Python file
        
    Returns:
        Tuple of (file_content, ast_tree)
        
    Raises:
        FileAnalysisError: If file cannot be read or parsed
    """
    config = get_config()
    
    # Validate file path and size
    path = Path(file_path)
    if not path.exists():
        raise FileAnalysisError(f"File not found: {file_path}", file_path=file_path)
    
    if not path.is_file():
        raise FileAnalysisError(f"Path is not a file: {file_path}", file_path=file_path)
    
    # Check file size limit
    file_size = path.stat().st_size
    if file_size > config.max_file_size:
        raise FileAnalysisError(
            f"File too large: {file_size} bytes (limit: {config.max_file_size})",
            file_path=file_path
        )
    
    # Read file content
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        # Try with different encodings
        for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue
        else:
            raise FileAnalysisError(f"Cannot decode file: {file_path}", file_path=file_path)
    except Exception as e:
        raise FileAnalysisError(f"Cannot read file: {e}", file_path=file_path) from e
    
    # Parse AST using cache
    cache = get_ast_cache()
    ast_tree = cache.get_or_parse(file_path)
    
    return content, ast_tree


@handle_analysis_errors
def get_file_info(file_path: str) -> FileInfo:
    """
    Get comprehensive information about a Python file.
    
    Args:
        file_path: Path to Python file
        
    Returns:
        FileInfo object with file metadata
        
    Raises:
        FileAnalysisError: If file cannot be accessed
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileAnalysisError(f"File not found: {file_path}", file_path=file_path)
    
    try:
        stat = path.stat()
        
        # Count lines
        line_count = 0
        encoding = 'utf-8'
        is_valid_python = True
        syntax_error = None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                line_count = content.count('\n') + 1
            
            # Validate Python syntax
            try:
                ast.parse(content, filename=file_path)
            except SyntaxError as e:
                is_valid_python = False
                syntax_error = str(e)
                
        except UnicodeDecodeError:
            # Try different encodings
            for enc in ['latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        content = f.read()
                        line_count = content.count('\n') + 1
                        encoding = enc
                    break
                except UnicodeDecodeError:
                    continue
            else:
                encoding = 'unknown'
                is_valid_python = False
                syntax_error = "Cannot decode file"
        
        return FileInfo(
            path=str(path.resolve()),
            size=stat.st_size,
            modified_time=stat.st_mtime,
            lines=line_count,
            encoding=encoding,
            is_valid_python=is_valid_python,
            syntax_error=syntax_error
        )
        
    except Exception as e:
        raise FileAnalysisError(f"Cannot get file info: {e}", file_path=file_path) from e


@handle_analysis_errors
def validate_python_file(file_path: str) -> Dict[str, Any]:
    """
    Validate that a file is a readable Python file.
    
    Args:
        file_path: Path to validate
        
    Returns:
        Dictionary with validation results
        
    Raises:
        FileAnalysisError: If file is not valid
    """
    file_info = get_file_info(file_path)
    config = get_config()
    
    validation_result = {
        'file_path': file_path,
        'is_valid': True,
        'issues': [],
        'warnings': [],
        'file_info': {
            'size': file_info.size,
            'lines': file_info.lines,
            'encoding': file_info.encoding,
            'modified': time.ctime(file_info.modified_time)
        }
    }
    
    # Check if it's a Python file
    if not file_path.endswith('.py'):
        validation_result['warnings'].append('File does not have .py extension')
    
    # Check syntax
    if not file_info.is_valid_python:
        validation_result['is_valid'] = False
        validation_result['issues'].append({
            'type': 'syntax_error',
            'message': file_info.syntax_error or 'Invalid Python syntax'
        })
    
    # Check file size
    if file_info.size > config.max_file_size:
        validation_result['is_valid'] = False
        validation_result['issues'].append({
            'type': 'file_too_large',
            'message': f'File size ({file_info.size} bytes) exceeds limit ({config.max_file_size} bytes)'
        })
    
    # Check if file is empty
    if file_info.size == 0:
        validation_result['warnings'].append('File is empty')
    
    # Check encoding issues
    if file_info.encoding != 'utf-8':
        validation_result['warnings'].append(f'File uses {file_info.encoding} encoding instead of UTF-8')
    
    return validation_result


def ensure_python_file(file_path: str) -> str:
    """
    Ensure the file path points to a valid Python file.
    
    Args:
        file_path: Path to check
        
    Returns:
        Normalized absolute path
        
    Raises:
        FileAnalysisError: If file is not valid
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileAnalysisError(f"File not found: {file_path}", file_path=file_path)
    
    if not path.is_file():
        raise FileAnalysisError(f"Path is not a file: {file_path}", file_path=file_path)
    
    if path.suffix.lower() != '.py':
        raise FileAnalysisError(f"Not a Python file: {file_path}", file_path=file_path)
    
    # Validate the file
    validation = validate_python_file(str(path))
    if not validation['is_valid']:
        issues = '; '.join([issue['message'] for issue in validation['issues']])
        raise FileAnalysisError(f"Invalid Python file: {issues}", file_path=file_path)
    
    return str(path.resolve())


def get_file_hash(file_path: str) -> str:
    """
    Get SHA-256 hash of file content.
    
    Args:
        file_path: Path to file
        
    Returns:
        Hex string of file hash
        
    Raises:
        FileAnalysisError: If file cannot be read
    """
    import hashlib
    
    try:
        hasher = hashlib.sha256()
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)
        
        return hasher.hexdigest()
        
    except Exception as e:
        raise FileAnalysisError(f"Cannot calculate file hash: {e}", file_path=file_path) from e


def safe_file_operation(operation: str, file_path: str, func, *args, **kwargs):
    """
    Safely execute a file operation with proper error handling.
    
    Args:
        operation: Description of the operation
        file_path: Path to file being operated on
        func: Function to execute
        *args: Arguments to pass to function
        **kwargs: Keyword arguments to pass to function
        
    Returns:
        Result of function execution
        
    Raises:
        FileAnalysisError: If operation fails
    """
    try:
        return func(*args, **kwargs)
    except FileNotFoundError:
        raise FileAnalysisError(f"File not found during {operation}: {file_path}", file_path=file_path)
    except PermissionError:
        raise FileAnalysisError(f"Permission denied during {operation}: {file_path}", file_path=file_path)
    except UnicodeDecodeError as e:
        raise FileAnalysisError(f"Encoding error during {operation}: {e}", file_path=file_path)
    except Exception as e:
        raise FileAnalysisError(f"Error during {operation}: {e}", file_path=file_path) from e