#!/usr/bin/env python3
"""
Comprehensive Code Analysis Tools
Optimized for efficiency, speed, quality, and capability.
"""

import ast
import sys
import os
import json
import subprocess
import tempfile
import pathlib
import re
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import contextlib
from io import StringIO

# Third-party imports (with fallbacks)
try:
    import black
    HAS_BLACK = True
except ImportError:
    HAS_BLACK = False

try:
    import isort
    HAS_ISORT = True
except ImportError:
    HAS_ISORT = False

try:
    import radon.complexity as cc
    import radon.metrics as metrics
    HAS_RADON = True
except ImportError:
    HAS_RADON = False

# Security and quality tools
SECURITY_TOOLS = ["bandit", "safety"]
QUALITY_TOOLS = ["flake8", "pylint", "mypy"]

@dataclass
class AnalysisResult:
    """Structured result for analysis operations."""
    success: bool
    data: Dict[str, Any]
    errors: List[str]
    warnings: List[str]
    execution_time: float

class CodeAnalyzer:
    """Advanced code analyzer with multiple analysis capabilities."""
    
    def __init__(self):
        self.allowed_dirs = self._get_safe_directories()
    
    def _get_safe_directories(self) -> List[str]:
        """Get list of safe directories for analysis."""
        return [
            os.path.normpath(os.getcwd()),
            os.path.normpath(os.path.expanduser("~/projects")),
            os.path.normpath(os.path.expanduser("~/Documents")),
        ]
    
    def _is_safe_path(self, file_path: str) -> bool:
        """Check if file path is in allowed directories."""
        abs_path = os.path.normpath(os.path.abspath(file_path))
        return any(abs_path.startswith(safe_dir) for safe_dir in self.allowed_dirs)
    
    def _read_file_safely(self, file_path: str) -> str:
        """Safely read file content with encoding detection."""
        if not self._is_safe_path(file_path):
            raise PermissionError(f"Access denied to {file_path}")
        
        encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Could not decode file {file_path}")
    
    def _run_tool_safely(self, cmd: List[str], input_text: str = None) -> Dict[str, Any]:
        """Run external tool safely with timeout and error handling."""
        try:
            result = subprocess.run(
                cmd,
                input=input_text,
                text=True,
                capture_output=True,
                timeout=30,
                cwd=os.getcwd()
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Tool execution timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}

# Core Analysis Tools

async def analyze_code_quality(file_path: str, tools: Optional[List[str]] = None) -> str:
    """
    Comprehensive code quality analysis using multiple tools.
    
    Args:
        file_path: Path to Python file to analyze
        tools: List of tools to use (flake8, pylint, mypy, bandit)
    
    Returns:
        JSON string with quality analysis results
    """
    from .analyzers import QualityAnalyzer
    
    analyzer = QualityAnalyzer()
    return analyzer.analyze_quality(file_path, tools)

async def analyze_code_structure(file_path: str) -> str:
    """
    Analyze code structure using AST parsing.
    
    Returns detailed information about classes, functions, imports, etc.
    """
    from .analyzers import StructureAnalyzer
    
    analyzer = StructureAnalyzer()
    return analyzer.analyze_structure(file_path)

async def analyze_code_metrics(file_path: str) -> str:
    """
    Calculate comprehensive code metrics.
    
    Returns metrics like LOC, complexity, maintainability index, etc.
    """
    from .analyzers import MetricsAnalyzer
    
    analyzer = MetricsAnalyzer()
    return analyzer.analyze_metrics(file_path)

async def analyze_security_issues(file_path: str) -> str:
    """
    Analyze code for security vulnerabilities using bandit and custom checks.
    """
    from .analyzers import SecurityAnalyzer
    
    analyzer = SecurityAnalyzer()
    return analyzer.analyze_security_issues(file_path)


# Formatting and Fixing Tools

async def format_code(file_path: str, formatter: str = "black") -> str:
    """
    Format code using specified formatter (black, autopep8).
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    if not analyzer._is_safe_path(file_path):
        return json.dumps({"error": "File path not allowed"})
    
    try:
        original_code = analyzer._read_file_safely(file_path)
        
        if formatter == "black" and HAS_BLACK:
            try:
                formatted_code = black.format_str(original_code, mode=black.FileMode())
                if formatted_code != original_code:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(formatted_code)
                    return json.dumps({
                        "success": True,
                        "formatter": "black",
                        "message": "Code formatted successfully",
                        "changes_made": True
                    })
                else:
                    return json.dumps({
                        "success": True,
                        "formatter": "black", 
                        "message": "Code already properly formatted",
                        "changes_made": False
                    })
            except black.parsing.InvalidInput as e:
                return json.dumps({
                    "error": f"Black formatting failed: {str(e)}"
                })
        
        elif formatter == "autopep8":
            result = analyzer._run_tool_safely(
                ["autopep8", "--in-place", "--aggressive", file_path]
            )
            if result["success"]:
                return json.dumps({
                    "success": True,
                    "formatter": "autopep8",
                    "message": "Code formatted successfully"
                })
            else:
                return json.dumps({
                    "error": f"autopep8 formatting failed: {result.get('stderr', 'Unknown error')}"
                })
        
        else:
            return json.dumps({
                "error": f"Formatter '{formatter}' not available or not supported"
            })
            
    except Exception as e:
        return json.dumps({
            "error": f"Formatting failed: {str(e)}"
        })

async def fix_code_issues(file_path: str, auto_fix: bool = False) -> str:
    """
    Identify and optionally auto-fix common code issues.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        fixes_applied = []
        
        # Check for common fixable issues
        issues_and_fixes = [
            (r'^\s*#\s*coding[:=]\s*([-_.\w]+)', "", "Remove obsolete encoding declaration"),
            (r'(\w+)\s*==\s*True', r'\1 is True', "Use 'is True' instead of '== True'"),
            (r'(\w+)\s*==\s*False', r'\1 is False', "Use 'is False' instead of '== False'"),
            (r'(\w+)\s*!=\s*None', r'\1 is not None', "Use 'is not None' instead of '!= None'"),
            (r'(\w+)\s*==\s*None', r'\1 is None', "Use 'is None' instead of '== None'"),
        ]
        
        fixed_code = code
        for pattern, replacement, description in issues_and_fixes:
            if re.search(pattern, fixed_code, re.MULTILINE):
                if auto_fix:
                    fixed_code = re.sub(pattern, replacement, fixed_code, flags=re.MULTILINE)
                    fixes_applied.append(description)
                else:
                    fixes_applied.append(f"Found (not fixed): {description}")
        
        result = {
            "file": file_path,
            "auto_fix_enabled": auto_fix,
            "issues_found": len(fixes_applied),
            "fixes": fixes_applied
        }
        
        if auto_fix and fixes_applied and fixed_code != code:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_code)
            result["file_updated"] = True
        else:
            result["file_updated"] = False
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Fix analysis failed: {str(e)}"})

async def optimize_imports(file_path: str) -> str:
    """
    Optimize and sort imports using isort.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    if not analyzer._is_safe_path(file_path):
        return json.dumps({"error": "File path not allowed"})
    
    try:
        if HAS_ISORT:
            # Use isort Python API directly instead of subprocess
            import isort
            
            # Read the original file
            with open(file_path, 'r', encoding='utf-8') as f:
                original_code = f.read()
            
            # Sort imports and get the result
            sorted_code = isort.code(original_code, show_diff=False)
            
            if original_code != sorted_code:
                # Calculate diff manually for display
                import difflib
                diff_lines = list(difflib.unified_diff(
                    original_code.splitlines(keepends=True),
                    sorted_code.splitlines(keepends=True),
                    fromfile=file_path + ":before",
                    tofile=file_path + ":after"
                ))
                diff_text = ''.join(diff_lines)
                
                # Write the optimized version back
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(sorted_code)
                
                return json.dumps({
                    "success": True,
                    "message": "Imports optimized successfully",
                    "changes": diff_text
                })
            else:
                return json.dumps({
                    "success": True,
                    "message": "Imports already optimized",
                    "changes": None
                })
        else:
            return json.dumps({
                "error": "isort not available"
            })
            
    except Exception as e:
        return json.dumps({
            "error": f"Import optimization failed: {str(e)}"
        })

# Code Understanding Tools

async def extract_code_elements(file_path: str, element_type: str = "all") -> str:
    """
    Extract specific code elements (functions, classes, docstrings, etc.).
    
    Args:
        file_path: Path to the file
        element_type: Type of elements to extract (functions, classes, docstrings, all)
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        tree = ast.parse(code)
        
        elements = {
            "file": file_path,
            "extraction_type": element_type,
            "elements": []
        }
        
        for node in ast.walk(tree):
            if element_type in ["functions", "all"] and isinstance(node, ast.FunctionDef):
                elements["elements"].append({
                    "type": "function",
                    "name": node.name,
                    "line": node.lineno,
                    "args": [arg.arg for arg in node.args.args],
                    "docstring": ast.get_docstring(node),
                    "source": ast.get_source_segment(code, node) if hasattr(ast, 'get_source_segment') else None
                })
            
            elif element_type in ["classes", "all"] and isinstance(node, ast.ClassDef):
                elements["elements"].append({
                    "type": "class", 
                    "name": node.name,
                    "line": node.lineno,
                    "bases": [ast.unparse(base) if hasattr(ast, 'unparse') else str(base) for base in node.bases],
                    "docstring": ast.get_docstring(node),
                    "methods": [method.name for method in node.body if isinstance(method, ast.FunctionDef)],
                    "source": ast.get_source_segment(code, node) if hasattr(ast, 'get_source_segment') else None
                })
            
            elif element_type in ["docstrings", "all"] and isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
                docstring = ast.get_docstring(node)
                if docstring:
                    elements["elements"].append({
                        "type": "docstring",
                        "parent_type": type(node).__name__.lower().replace('def', ''),
                        "parent_name": getattr(node, 'name', 'module'),
                        "line": getattr(node, 'lineno', 1),  # Module nodes don't have lineno
                        "content": docstring
                    })
        
        return json.dumps(elements, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Element extraction failed: {str(e)}"})

async def generate_code_summary(file_path: str) -> str:
    """
    Generate a comprehensive summary of the code file.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        tree = ast.parse(code)
        
        summary = {
            "file": file_path,
            "overview": {
                "total_lines": len(code.split('\n')),
                "classes": 0,
                "functions": 0,
                "imports": 0
            },
            "main_components": [],
            "dependencies": [],
            "purpose": ""
        }
        
        # Analyze components
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                summary["overview"]["classes"] += 1
                summary["main_components"].append({
                    "type": "class",
                    "name": node.name,
                    "line": node.lineno,
                    "description": ast.get_docstring(node) or "No description"
                })
            
            elif isinstance(node, ast.FunctionDef):
                # Only count top-level functions
                if isinstance(node.parent if hasattr(node, 'parent') else None, ast.Module):
                    summary["overview"]["functions"] += 1
                    summary["main_components"].append({
                        "type": "function",
                        "name": node.name,
                        "line": node.lineno,
                        "description": ast.get_docstring(node) or "No description"
                    })
            
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                summary["overview"]["imports"] += 1
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        summary["dependencies"].append(alias.name)
                else:
                    if node.module:
                        summary["dependencies"].append(node.module)
        
        # Try to infer purpose from module docstring or filename
        module_docstring = ast.get_docstring(tree)
        if module_docstring:
            summary["purpose"] = module_docstring.split('\n')[0]  # First line
        else:
            filename = os.path.basename(file_path)
            summary["purpose"] = f"Implementation in {filename}"
        
        return json.dumps(summary, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Summary generation failed: {str(e)}"})

async def detect_code_patterns(file_path: str) -> str:
    """
    Detect common code patterns and potential issues.
    """
    from .analyzers import PatternAnalyzer
    
    analyzer = PatternAnalyzer()
    return analyzer.detect_code_patterns(file_path)

# Interactive Tools

async def execute_code_safely(code_snippet: str, timeout: int = 10) -> str:
    """
    Execute Python code snippet safely in isolated environment.
    """
    if len(code_snippet) > 1000:
        return json.dumps({"error": "Code snippet too long (max 1000 characters)"})
    
    # Check for dangerous patterns
    dangerous_patterns = [
        'import os', 'import sys', 'import subprocess', 'import shutil',
        'open(', 'file(', 'exec(', 'eval(', '__import__',
        'getattr(', 'setattr(', 'delattr(', 'globals(', 'locals()'
    ]
    
    for pattern in dangerous_patterns:
        if pattern in code_snippet:
            return json.dumps({"error": f"Dangerous operation not allowed: {pattern}"})
    
    try:
        # Capture stdout and stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        
        stdout_capture = StringIO()
        stderr_capture = StringIO()
        
        sys.stdout = stdout_capture
        sys.stderr = stderr_capture
        
        # Create restricted environment
        restricted_globals = {
            '__builtins__': {
                'print': print,
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'list': list,
                'dict': dict,
                'set': set,
                'tuple': tuple,
                'range': range,
                'enumerate': enumerate,
                'zip': zip,
                'sum': sum,
                'max': max,
                'min': min,
                'abs': abs,
                'round': round,
                'sorted': sorted,
                'reversed': reversed
            }
        }
        
        try:
            # Execute with timeout
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Code execution timed out")
            
            if sys.platform != 'win32':  # Signal handling doesn't work on Windows
                signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(timeout)
            
            exec(code_snippet, restricted_globals)
            
            if sys.platform != 'win32':
                signal.alarm(0)  # Cancel timeout
            
            output = stdout_capture.getvalue()
            errors = stderr_capture.getvalue()
            
            result = {
                "success": True,
                "output": output,
                "errors": errors if errors else None
            }
            
        except Exception as e:
            result = {
                "success": False,
                "error": str(e),
                "output": stdout_capture.getvalue(),
                "errors": stderr_capture.getvalue()
            }
        
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Execution failed: {str(e)}"})

async def generate_test_cases(file_path: str, function_name: Optional[str] = None) -> str:
    """
    Generate basic test cases for functions in the file.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        tree = ast.parse(code)
        
        test_cases = {
            "file": file_path,
            "target_function": function_name,
            "generated_tests": []
        }
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if function_name is None or node.name == function_name:
                    # Generate basic test structure
                    test_template = f"""
def test_{node.name}():
    \"\"\"Test {node.name} function.\"\"\"
    # TODO: Add test cases for {node.name}
    # Function signature: {node.name}({', '.join(arg.arg for arg in node.args.args)})
    
    # Test case 1: Normal case
    # result = {node.name}(...)
    # assert result == expected_value
    
    # Test case 2: Edge case
    # result = {node.name}(...)
    # assert result == expected_value
    
    # Test case 3: Error case
    # with pytest.raises(Exception):
    #     {node.name}(...)
    
    pass
"""
                    
                    test_cases["generated_tests"].append({
                        "function_name": node.name,
                        "test_name": f"test_{node.name}",
                        "template": test_template.strip(),
                        "arguments": [arg.arg for arg in node.args.args],
                        "docstring": ast.get_docstring(node)
                    })
        
        return json.dumps(test_cases, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Test generation failed: {str(e)}"})

async def suggest_refactoring(file_path: str) -> str:
    """
    Suggest refactoring opportunities based on code analysis.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        tree = ast.parse(code)
        
        suggestions = {
            "file": file_path,
            "refactoring_suggestions": []
        }
        
        # Analyze for refactoring opportunities
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Long function detection
                function_lines = node.end_lineno - node.lineno if hasattr(node, 'end_lineno') else 0
                if function_lines > 50:
                    suggestions["refactoring_suggestions"].append({
                        "type": "long_function",
                        "target": node.name,
                        "line": node.lineno,
                        "issue": f"Function is {function_lines} lines long",
                        "suggestion": "Consider breaking this function into smaller, more focused functions"
                    })
                
                # Too many parameters
                param_count = len(node.args.args)
                if param_count > 7:
                    suggestions["refactoring_suggestions"].append({
                        "type": "too_many_parameters",
                        "target": node.name,
                        "line": node.lineno,
                        "issue": f"Function has {param_count} parameters",
                        "suggestion": "Consider using a configuration object or data class to group related parameters"
                    })
            
            elif isinstance(node, ast.ClassDef):
                # Large class detection
                method_count = sum(1 for item in node.body if isinstance(item, ast.FunctionDef))
                if method_count > 15:
                    suggestions["refactoring_suggestions"].append({
                        "type": "large_class",
                        "target": node.name,
                        "line": node.lineno,
                        "issue": f"Class has {method_count} methods",
                        "suggestion": "Consider splitting this class into multiple smaller, more focused classes"
                    })
        
        # Check for code duplication (simplified)
        lines = code.split('\n')
        line_counts = {}
        for i, line in enumerate(lines):
            stripped = line.strip()
            if len(stripped) > 10 and not stripped.startswith('#'):
                if stripped in line_counts:
                    line_counts[stripped].append(i + 1)
                else:
                    line_counts[stripped] = [i + 1]
        
        for line_content, line_numbers in line_counts.items():
            if len(line_numbers) > 2:
                suggestions["refactoring_suggestions"].append({
                    "type": "code_duplication",
                    "target": "multiple_lines",
                    "lines": line_numbers,
                    "issue": f"Duplicate code found on lines {line_numbers}",
                    "suggestion": "Consider extracting this duplicated code into a separate function"
                })
        
        return json.dumps(suggestions, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Refactoring analysis failed: {str(e)}"})

# Utility Tools

async def validate_syntax(file_path: str) -> str:
    """
    Validate Python syntax without executing the code.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        
        try:
            ast.parse(code)
            return json.dumps({
                "valid": True,
                "message": "Syntax is valid"
            })
        except SyntaxError as e:
            return json.dumps({
                "valid": False,
                "error": str(e),
                "line": e.lineno,
                "offset": e.offset,
                "text": e.text
            })
            
    except Exception as e:
        return json.dumps({"error": f"Syntax validation failed: {str(e)}"})

async def compare_code_files(file1_path: str, file2_path: str) -> str:
    """
    Compare two code files and highlight differences.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file1_path):
        return json.dumps({"error": f"File not found: {file1_path}"})
    if not os.path.exists(file2_path):
        return json.dumps({"error": f"File not found: {file2_path}"})
    
    try:
        code1 = analyzer._read_file_safely(file1_path)
        code2 = analyzer._read_file_safely(file2_path)
        
        lines1 = code1.split('\n')
        lines2 = code2.split('\n')
        
        import difflib
        diff = list(difflib.unified_diff(
            lines1, lines2,
            fromfile=file1_path,
            tofile=file2_path,
            lineterm=''
        ))
        
        comparison = {
            "file1": file1_path,
            "file2": file2_path,
            "identical": code1 == code2,
            "diff": diff,
            "stats": {
                "lines_file1": len(lines1),
                "lines_file2": len(lines2),
                "diff_lines": len([line for line in diff if line.startswith(('+', '-'))])
            }
        }
        
        return json.dumps(comparison, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"File comparison failed: {str(e)}"})

async def get_code_dependencies(file_path: str) -> str:
    """
    Extract and analyze code dependencies.
    """
    analyzer = CodeAnalyzer()
    
    if not os.path.exists(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})
    
    try:
        code = analyzer._read_file_safely(file_path)
        tree = ast.parse(code)
        
        dependencies = {
            "file": file_path,
            "imports": {
                "standard_library": [],
                "third_party": [],
                "local": []
            },
            "internal_dependencies": []
        }
        
        # Standard library modules (simplified list)
        stdlib_modules = {
            'os', 'sys', 'json', 'datetime', 'collections', 'itertools',
            'functools', 'operator', 're', 'math', 'random', 'subprocess',
            'pathlib', 'typing', 'dataclasses', 'enum', 'abc', 'contextlib',
            'logging', 'unittest', 'sqlite3', 'urllib', 'http', 'email'
        }
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name.split('.')[0]
                    if module_name in stdlib_modules:
                        dependencies["imports"]["standard_library"].append(alias.name)
                    elif '.' in alias.name or alias.name.startswith('_'):
                        dependencies["imports"]["local"].append(alias.name)
                    else:
                        dependencies["imports"]["third_party"].append(alias.name)
            
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    module_name = node.module.split('.')[0]
                    if module_name in stdlib_modules:
                        dependencies["imports"]["standard_library"].append(node.module)
                    elif '.' in node.module or node.module.startswith('_'):
                        dependencies["imports"]["local"].append(node.module)
                    else:
                        dependencies["imports"]["third_party"].append(node.module)
        
        # Remove duplicates
        for category in dependencies["imports"]:
            dependencies["imports"][category] = list(set(dependencies["imports"][category]))
        
        # Check for internal function/class dependencies
        defined_names = set()
        used_names = set()
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                defined_names.add(node.name)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                used_names.add(node.id)
        
        dependencies["internal_dependencies"] = list(used_names.intersection(defined_names))
        
        return json.dumps(dependencies, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Dependency analysis failed: {str(e)}"})