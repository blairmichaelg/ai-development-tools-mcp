"""
Base analyzer with common functionality for all analyzers.

Provides shared utilities and standardized analysis patterns.
"""

import ast
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Set, Union
from dataclasses import dataclass

from ..core import get_config, get_ast_cache
from ..core.errors import handle_analysis_errors, FileAnalysisError
from ..utils import read_python_file, FileInfo, get_file_info
from ..utils.ast_utilities import ComplexityMetrics, calculate_complexity

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """Base class for analysis results."""
    file_path: str
    analyzer_name: str
    success: bool = True
    execution_time: float = 0.0
    errors: List[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            'file_path': self.file_path,
            'analyzer': self.analyzer_name,
            'success': self.success,
            'execution_time': self.execution_time,
            'errors': self.errors,
            'warnings': self.warnings
        }


class BaseAnalyzer(ABC):
    """
    Abstract base class for all code analyzers.
    
    Provides common functionality including:
    - File reading and AST parsing
    - Configuration access
    - Error handling
    - Result formatting
    - Caching integration
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize base analyzer.
        
        Args:
            config: Optional configuration overrides
        """
        self.config = get_config()
        self.cache = get_ast_cache()
        self.custom_config = config or {}
        
        # Override config values if provided
        if config:
            for key, value in config.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the analyzer name."""
        pass
    
    @abstractmethod
    def analyze(self, file_path: str, **kwargs) -> AnalysisResult:
        """
        Analyze a Python file.
        
        Args:
            file_path: Path to Python file
            **kwargs: Additional analysis parameters
            
        Returns:
            Analysis result
        """
        pass
    
    @handle_analysis_errors
    def _prepare_analysis(self, file_path: str) -> tuple[str, ast.AST, FileInfo]:
        """
        Prepare file for analysis by reading content and parsing AST.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Tuple of (content, ast_tree, file_info)
            
        Raises:
            FileAnalysisError: If file cannot be prepared
        """
        # Get file information
        file_info = get_file_info(file_path)
        
        # Validate file
        if not file_info.is_valid_python:
            raise FileAnalysisError(
                f"Invalid Python file: {file_info.syntax_error}",
                file_path=file_path
            )
        
        # Read file and get AST
        content, ast_tree = read_python_file(file_path)
        
        logger.debug(f"Prepared file for analysis: {file_path} ({file_info.lines} lines)")
        
        return content, ast_tree, file_info
    
    def _extract_functions(self, tree: ast.AST) -> List[ast.FunctionDef]:
        """Extract all function definitions from AST."""
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(node)
        return functions
    
    def _extract_classes(self, tree: ast.AST) -> List[ast.ClassDef]:
        """Extract all class definitions from AST."""
        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node)
        return classes
    
    def _extract_imports(self, tree: ast.AST) -> List[Union[ast.Import, ast.ImportFrom]]:
        """Extract all import statements from AST."""
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append(node)
        return imports
    
    def _get_function_name(self, node: ast.FunctionDef) -> str:
        """Get qualified function name including class if it's a method."""
        # Find parent class if this is a method
        for parent in ast.walk(self._current_tree):
            if isinstance(parent, ast.ClassDef):
                if node in parent.body:
                    return f"{parent.name}.{node.name}"
        return node.name
    
    def _is_private_name(self, name: str) -> bool:
        """Check if a name is considered private (starts with underscore)."""
        return name.startswith('_') and not (name.startswith('__') and name.endswith('__'))
    
    def _is_dunder_method(self, name: str) -> bool:
        """Check if a name is a dunder method."""
        return name.startswith('__') and name.endswith('__') and len(name) > 4
    
    def _calculate_node_complexity(self, node: ast.AST) -> ComplexityMetrics:
        """Calculate complexity metrics for an AST node."""
        return calculate_complexity(node)
    
    def _get_node_source_lines(self, node: ast.AST, content: str) -> List[str]:
        """Extract source lines for an AST node."""
        if not hasattr(node, 'lineno') or not hasattr(node, 'end_lineno'):
            return []
        
        lines = content.split('\n')
        start_line = max(0, node.lineno - 1)
        end_line = min(len(lines), node.end_lineno or node.lineno)
        
        return lines[start_line:end_line]
    
    def _get_node_context(self, node: ast.AST, content: str, context_lines: int = 2) -> Dict[str, Any]:
        """Get context information for an AST node."""
        if not hasattr(node, 'lineno'):
            return {}
        
        lines = content.split('\n')
        start_line = max(0, node.lineno - context_lines - 1)
        end_line = min(len(lines), (node.end_lineno or node.lineno) + context_lines)
        
        return {
            'line_number': node.lineno,
            'end_line_number': getattr(node, 'end_lineno', node.lineno),
            'context_start': start_line + 1,
            'context_end': end_line,
            'context_lines': lines[start_line:end_line] if self.config.include_source_lines else []
        }
    
    def _format_suggestion(self, suggestion_type: str, message: str, 
                          node: Optional[ast.AST] = None, content: str = "",
                          priority: str = "medium", details: Optional[Dict] = None) -> Dict[str, Any]:
        """Format a refactoring suggestion."""
        suggestion = {
            'type': suggestion_type,
            'message': message,
            'priority': priority,
            'details': details or {}
        }
        
        if node and content:
            suggestion.update(self._get_node_context(node, content))
        
        return suggestion
    
    def _should_analyze_node(self, node: ast.AST, include_private: bool = False) -> bool:
        """Check if a node should be included in analysis."""
        if not hasattr(node, 'name'):
            return True
        
        # Skip private elements if not requested
        if not include_private and self._is_private_name(node.name):
            return False
        
        return True
    
    def _get_nested_functions(self, node: ast.AST) -> List[ast.FunctionDef]:
        """Get functions nested within a node."""
        nested = []
        for child in ast.walk(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child != node:
                nested.append(child)
        return nested
    
    def _get_decorators(self, node: Union[ast.FunctionDef, ast.ClassDef]) -> List[str]:
        """Extract decorator names from a function or class."""
        decorators = []
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name):
                decorators.append(decorator.id)
            elif isinstance(decorator, ast.Attribute):
                decorators.append(ast.unparse(decorator))
            elif isinstance(decorator, ast.Call):
                if isinstance(decorator.func, ast.Name):
                    decorators.append(decorator.func.id)
                elif isinstance(decorator.func, ast.Attribute):
                    decorators.append(ast.unparse(decorator.func))
        return decorators
    
    def _analyze_with_timeout(self, analysis_func, *args, **kwargs):
        """Execute analysis function with timeout protection."""
        import signal
        import time
        
        def timeout_handler(signum, frame):
            raise TimeoutError(f"Analysis timed out after {self.config.analysis_timeout} seconds")
        
        start_time = time.time()
        
        try:
            # Set timeout (Unix-like systems only)
            if hasattr(signal, 'SIGALRM'):
                signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(self.config.analysis_timeout)
            
            result = analysis_func(*args, **kwargs)
            
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)  # Cancel timeout
            
            execution_time = time.time() - start_time
            logger.debug(f"Analysis completed in {execution_time:.3f}s")
            
            return result, execution_time
            
        except TimeoutError:
            logger.warning(f"Analysis timed out after {self.config.analysis_timeout}s")
            raise
        except Exception as e:
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)  # Cancel timeout
            raise
    
    def _create_result(self, file_path: str, success: bool = True, 
                      execution_time: float = 0.0, **kwargs) -> AnalysisResult:
        """Create a standardized analysis result."""
        result = AnalysisResult(
            file_path=file_path,
            analyzer_name=self.name,
            success=success,
            execution_time=execution_time
        )
        
        # Add custom fields from kwargs
        for key, value in kwargs.items():
            setattr(result, key, value)
        
        return result
    
    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics."""
        cache_stats = self.cache.get_stats()
        
        return {
            'analyzer_name': self.name,
            'cache_stats': cache_stats,
            'config': {
                'max_function_complexity': self.config.max_function_complexity,
                'analysis_timeout': self.config.analysis_timeout,
                'detailed_output': self.config.detailed_output
            }
        }


class ASTVisitor(ast.NodeVisitor):
    """Enhanced AST visitor with common analysis patterns."""
    
    def __init__(self, analyzer: BaseAnalyzer):
        self.analyzer = analyzer
        self.results = []
        self.current_class = None
        self.current_function = None
        self.depth = 0
    
    def visit(self, node):
        """Visit a node with depth tracking."""
        self.depth += 1
        try:
            super().visit(node)
        finally:
            self.depth -= 1
    
    def visit_ClassDef(self, node):
        """Visit class definition with context tracking."""
        parent_class = self.current_class
        self.current_class = node
        try:
            self.generic_visit(node)
        finally:
            self.current_class = parent_class
    
    def visit_FunctionDef(self, node):
        """Visit function definition with context tracking."""
        parent_function = self.current_function
        self.current_function = node
        try:
            self.generic_visit(node)
        finally:
            self.current_function = parent_function
    
    def visit_AsyncFunctionDef(self, node):
        """Visit async function definition with context tracking."""
        self.visit_FunctionDef(node)  # Same logic as regular function