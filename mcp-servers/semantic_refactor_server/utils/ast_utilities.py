"""
Common AST utilities for semantic-refactor server.

Provides shared AST analysis functions and complexity calculations.
"""

import ast
from typing import List, Dict, Any, Optional, Set, Union
from dataclasses import dataclass


@dataclass
class ComplexityMetrics:
    """Complexity metrics for an AST node."""
    cyclomatic_complexity: int = 1
    cognitive_complexity: int = 0
    nesting_depth: int = 0
    parameter_count: int = 0
    line_count: int = 0
    statement_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'cyclomatic_complexity': self.cyclomatic_complexity,
            'cognitive_complexity': self.cognitive_complexity,
            'nesting_depth': self.nesting_depth,
            'parameter_count': self.parameter_count,
            'line_count': self.line_count,
            'statement_count': self.statement_count
        }


class ComplexityVisitor(ast.NodeVisitor):
    """AST visitor to calculate complexity metrics."""
    
    def __init__(self):
        self.cyclomatic_complexity = 1  # Start with 1 for the main path
        self.cognitive_complexity = 0
        self.max_nesting_depth = 0
        self.current_nesting_depth = 0
        self.statement_count = 0
        
        # Nodes that increase cyclomatic complexity
        self.cyclomatic_nodes = {
            ast.If, ast.While, ast.For, ast.AsyncFor,
            ast.ExceptHandler, ast.With, ast.AsyncWith,
            ast.Assert, ast.BoolOp
        }
        
        # Nodes that increase cognitive complexity
        self.cognitive_nodes = {
            ast.If, ast.While, ast.For, ast.AsyncFor,
            ast.ExceptHandler, ast.BoolOp
        }
        
        # Nodes that increase nesting
        self.nesting_nodes = {
            ast.If, ast.While, ast.For, ast.AsyncFor,
            ast.With, ast.AsyncWith, ast.Try,
            ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef
        }
    
    def visit(self, node):
        """Visit node and update complexity metrics."""
        # Count statements
        if isinstance(node, ast.stmt):
            self.statement_count += 1
        
        # Update cyclomatic complexity
        if type(node) in self.cyclomatic_nodes:
            if isinstance(node, ast.BoolOp):
                # For BoolOp, add one for each additional operand
                self.cyclomatic_complexity += len(node.values) - 1
            else:
                self.cyclomatic_complexity += 1
        
        # Update cognitive complexity
        if type(node) in self.cognitive_nodes:
            # Cognitive complexity increases with nesting
            increment = 1 + self.current_nesting_depth
            if isinstance(node, ast.BoolOp):
                increment += len(node.values) - 1
            self.cognitive_complexity += increment
        
        # Handle nesting
        if type(node) in self.nesting_nodes:
            self.current_nesting_depth += 1
            self.max_nesting_depth = max(self.max_nesting_depth, self.current_nesting_depth)
            
            try:
                self.generic_visit(node)
            finally:
                self.current_nesting_depth -= 1
        else:
            self.generic_visit(node)


def calculate_complexity(node: ast.AST) -> ComplexityMetrics:
    """
    Calculate complexity metrics for an AST node.
    
    Args:
        node: AST node to analyze
        
    Returns:
        ComplexityMetrics object
    """
    visitor = ComplexityVisitor()
    visitor.visit(node)
    
    # Calculate parameter count if it's a function
    parameter_count = 0
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        parameter_count = len(node.args.args) + len(node.args.posonlyargs)
        if node.args.vararg:
            parameter_count += 1
        if node.args.kwarg:
            parameter_count += 1
        parameter_count += len(node.args.kwonlyargs)
    
    # Calculate line count
    line_count = 0
    if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
        line_count = node.end_lineno - node.lineno + 1
    
    return ComplexityMetrics(
        cyclomatic_complexity=visitor.cyclomatic_complexity,
        cognitive_complexity=visitor.cognitive_complexity,
        nesting_depth=visitor.max_nesting_depth,
        parameter_count=parameter_count,
        line_count=line_count,
        statement_count=visitor.statement_count
    )


def extract_functions(tree: ast.AST) -> List[Dict[str, Any]]:
    """
    Extract all function definitions with metadata.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        List of function information dictionaries
    """
    functions = []
    
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            complexity = calculate_complexity(node)
            
            # Determine if it's a method
            is_method = False
            parent_class = None
            for parent in ast.walk(tree):
                if isinstance(parent, ast.ClassDef) and node in parent.body:
                    is_method = True
                    parent_class = parent.name
                    break
            
            # Extract decorators
            decorators = []
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Name):
                    decorators.append(decorator.id)
                elif isinstance(decorator, ast.Attribute):
                    decorators.append(ast.unparse(decorator))
            
            functions.append({
                'name': node.name,
                'line_number': node.lineno,
                'end_line_number': getattr(node, 'end_lineno', node.lineno),
                'is_async': isinstance(node, ast.AsyncFunctionDef),
                'is_method': is_method,
                'parent_class': parent_class,
                'decorators': decorators,
                'complexity': complexity.to_dict(),
                'is_private': node.name.startswith('_'),
                'is_dunder': node.name.startswith('__') and node.name.endswith('__')
            })
    
    return functions


def extract_classes(tree: ast.AST) -> List[Dict[str, Any]]:
    """
    Extract all class definitions with metadata.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        List of class information dictionaries
    """
    classes = []
    
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            # Count methods
            methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            
            # Extract base classes
            bases = []
            for base in node.bases:
                if isinstance(base, ast.Name):
                    bases.append(base.id)
                elif isinstance(base, ast.Attribute):
                    bases.append(ast.unparse(base))
            
            # Extract decorators
            decorators = []
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Name):
                    decorators.append(decorator.id)
                elif isinstance(decorator, ast.Attribute):
                    decorators.append(ast.unparse(decorator))
            
            # Calculate class complexity (sum of method complexities)
            total_complexity = 0
            for method in methods:
                method_complexity = calculate_complexity(method)
                total_complexity += method_complexity.cyclomatic_complexity
            
            classes.append({
                'name': node.name,
                'line_number': node.lineno,
                'end_line_number': getattr(node, 'end_lineno', node.lineno),
                'method_count': len(methods),
                'base_classes': bases,
                'decorators': decorators,
                'total_complexity': total_complexity,
                'is_private': node.name.startswith('_'),
                'methods': [m.name for m in methods]
            })
    
    return classes


def get_function_parameters(node: ast.FunctionDef) -> Dict[str, Any]:
    """
    Extract parameter information from a function definition.
    
    Args:
        node: Function definition node
        
    Returns:
        Dictionary with parameter information
    """
    params = {
        'positional': [],
        'positional_only': [],
        'keyword_only': [],
        'vararg': None,
        'kwarg': None,
        'defaults': [],
        'total_count': 0
    }
    
    args = node.args
    
    # Positional-only parameters (Python 3.8+)
    for arg in args.posonlyargs:
        params['positional_only'].append(arg.arg)
    
    # Regular positional parameters
    for arg in args.args:
        params['positional'].append(arg.arg)
    
    # Keyword-only parameters
    for arg in args.kwonlyargs:
        params['keyword_only'].append(arg.arg)
    
    # *args parameter
    if args.vararg:
        params['vararg'] = args.vararg.arg
    
    # **kwargs parameter
    if args.kwarg:
        params['kwarg'] = args.kwarg.arg
    
    # Default values
    params['defaults'] = [ast.unparse(default) for default in args.defaults]
    
    # Total parameter count
    params['total_count'] = (
        len(args.posonlyargs) + len(args.args) + len(args.kwonlyargs) +
        (1 if args.vararg else 0) + (1 if args.kwarg else 0)
    )
    
    return params


def find_imports(tree: ast.AST) -> Dict[str, List[Dict[str, Any]]]:
    """
    Find all import statements with metadata.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        Dictionary with import information
    """
    imports = {
        'standard': [],
        'third_party': [],
        'local': [],
        'from_imports': [],
        'import_errors': []
    }
    
    # Standard library modules (partial list)
    stdlib_modules = {
        'os', 'sys', 'json', 'ast', 're', 'time', 'datetime', 'pathlib',
        'collections', 'itertools', 'functools', 'typing', 'dataclasses',
        'logging', 'urllib', 'http', 'email', 'html', 'xml', 'hashlib',
        'base64', 'uuid', 'random', 'math', 'statistics', 'decimal',
        'fractions', 'sqlite3', 'csv', 'configparser', 'argparse',
        'subprocess', 'threading', 'multiprocessing', 'asyncio', 'concurrent'
    }
    
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = alias.name.split('.')[0]
                import_info = {
                    'module': alias.name,
                    'alias': alias.asname,
                    'line_number': node.lineno,
                    'type': 'import'
                }
                
                if module_name in stdlib_modules:
                    imports['standard'].append(import_info)
                elif module_name.startswith('.'):
                    imports['local'].append(import_info)
                else:
                    imports['third_party'].append(import_info)
        
        elif isinstance(node, ast.ImportFrom):
            module_name = node.module
            if module_name:
                base_module = module_name.split('.')[0]
                import_info = {
                    'module': module_name,
                    'names': [(alias.name, alias.asname) for alias in node.names],
                    'line_number': node.lineno,
                    'level': node.level,
                    'type': 'from_import'
                }
                
                if node.level > 0 or (module_name and module_name.startswith('.')):
                    imports['local'].append(import_info)
                elif base_module in stdlib_modules:
                    imports['standard'].append(import_info)
                else:
                    imports['third_party'].append(import_info)
            else:
                # Handle "from . import ..." cases
                imports['local'].append({
                    'module': None,
                    'names': [(alias.name, alias.asname) for alias in node.names],
                    'line_number': node.lineno,
                    'level': node.level,
                    'type': 'relative_import'
                })
    
    return imports


def get_call_targets(tree: ast.AST) -> Set[str]:
    """
    Get all function/method call targets in the AST.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        Set of called function/method names
    """
    calls = set()
    
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.add(node.func.attr)
    
    return calls


def get_variable_names(tree: ast.AST) -> Set[str]:
    """
    Get all variable names defined in the AST.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        Set of variable names
    """
    variables = set()
    
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            variables.add(node.id)
        elif isinstance(node, ast.arg):
            variables.add(node.arg)
    
    return variables


def find_nested_functions(tree: ast.AST) -> List[Dict[str, Any]]:
    """
    Find functions defined inside other functions.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        List of nested function information
    """
    nested_functions = []
    
    def find_nested_in_node(node, parent_name=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if parent_name:  # This is a nested function
                    nested_functions.append({
                        'name': child.name,
                        'parent': parent_name,
                        'line_number': child.lineno,
                        'is_async': isinstance(child, ast.AsyncFunctionDef)
                    })
                
                # Recursively look for more nested functions
                find_nested_in_node(child, f"{parent_name}.{child.name}" if parent_name else child.name)
            else:
                find_nested_in_node(child, parent_name)
    
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            find_nested_in_node(node, node.name)
    
    return nested_functions


def analyze_control_flow(tree: ast.AST) -> Dict[str, Any]:
    """
    Analyze control flow patterns in the AST.
    
    Args:
        tree: AST tree to analyze
        
    Returns:
        Dictionary with control flow analysis
    """
    analysis = {
        'total_branches': 0,
        'nested_loops': 0,
        'try_except_blocks': 0,
        'max_nesting_level': 0,
        'early_returns': 0,
        'break_statements': 0,
        'continue_statements': 0
    }
    
    nesting_level = 0
    max_nesting = 0
    
    def analyze_node(node, level=0):
        nonlocal max_nesting
        max_nesting = max(max_nesting, level)
        
        if isinstance(node, (ast.If, ast.While, ast.For, ast.AsyncFor)):
            analysis['total_branches'] += 1
            if level > 0:  # Nested control structure
                if isinstance(node, (ast.While, ast.For, ast.AsyncFor)):
                    analysis['nested_loops'] += 1
            
            for child in ast.iter_child_nodes(node):
                analyze_node(child, level + 1)
        
        elif isinstance(node, ast.Try):
            analysis['try_except_blocks'] += 1
            for child in ast.iter_child_nodes(node):
                analyze_node(child, level + 1)
        
        elif isinstance(node, ast.Return):
            # Check if this is an early return (not at the end of function)
            parent_func = None
            for parent in ast.walk(tree):
                if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node in list(ast.walk(parent)):
                        parent_func = parent
                        break
            
            if parent_func and parent_func.body[-1] != node:
                analysis['early_returns'] += 1
        
        elif isinstance(node, ast.Break):
            analysis['break_statements'] += 1
        
        elif isinstance(node, ast.Continue):
            analysis['continue_statements'] += 1
        
        else:
            for child in ast.iter_child_nodes(node):
                analyze_node(child, level)
    
    analyze_node(tree)
    analysis['max_nesting_level'] = max_nesting
    
    return analysis