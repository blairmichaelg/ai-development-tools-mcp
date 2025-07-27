"""
Structure Analyzer - Analyzes code structure and AST information.

Extracted from analyze_code_structure function in tools.py to reduce complexity.
"""

import ast
import json
from typing import Dict, Any, List
from .base_analyzer import BaseAnalyzer


class StructureAnalyzer(BaseAnalyzer):
    """Analyzes code structure using AST parsing."""
    
    def analyze_structure(self, file_path: str) -> str:
        """
        Analyze code structure using AST parsing.
        
        Returns detailed information about classes, functions, imports, etc.
        """
        self.validate_file_path(file_path)
        
        try:
            code = self._read_file_safely(file_path)
            tree = ast.parse(code)
            
            structure = {
                "file": file_path,
                "classes": self._extract_classes(tree),
                "functions": self._extract_functions(tree),
                "imports": self._extract_imports(tree),
                "variables": self._extract_variables(tree),
                "complexity": self._calculate_complexity(tree)
            }
            
            return json.dumps(structure, indent=2)
            
        except Exception as e:
            return json.dumps({"error": f"Structure analysis failed: {str(e)}"})
    
    def _extract_classes(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract class information from AST."""
        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_info = {
                    "name": node.name,
                    "line": node.lineno,
                    "methods": self._extract_class_methods(node),
                    "docstring": ast.get_docstring(node)
                }
                classes.append(class_info)
        return classes
    
    def _extract_class_methods(self, class_node: ast.ClassDef) -> List[Dict[str, Any]]:
        """Extract methods from a class node."""
        methods = []
        for node in class_node.body:
            if isinstance(node, ast.FunctionDef):
                method_info = {
                    "name": node.name,
                    "line": node.lineno,
                    "args": [arg.arg for arg in node.args.args],
                    "docstring": ast.get_docstring(node)
                }
                methods.append(method_info)
        return methods
    
    def _extract_functions(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract function information from AST."""
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and not self._is_method(node, tree):
                func_info = {
                    "name": node.name,
                    "line": node.lineno,
                    "args": [arg.arg for arg in node.args.args],
                    "docstring": ast.get_docstring(node),
                    "returns_value": self._has_return_value(node)
                }
                functions.append(func_info)
        return functions
    
    def _extract_imports(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract import information from AST."""
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        "type": "import",
                        "module": alias.name,
                        "alias": alias.asname,
                        "line": node.lineno
                    })
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    imports.append({
                        "type": "from_import",
                        "module": node.module,
                        "name": alias.name,
                        "alias": alias.asname,
                        "line": node.lineno
                    })
        return imports
    
    def _extract_variables(self, tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract variable information from AST."""
        variables = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        variables.append({
                            "name": target.id,
                            "line": node.lineno,
                            "type": type(node.value).__name__
                        })
        return variables
    
    def _calculate_complexity(self, tree: ast.AST) -> Dict[str, Any]:
        """Calculate basic complexity metrics."""
        total_complexity = 0
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                complexity = self._calculate_cyclomatic_complexity(node)
                total_complexity += complexity
                functions.append({
                    "name": node.name,
                    "complexity": complexity,
                    "line": node.lineno
                })
        
        return {
            "total_complexity": total_complexity,
            "functions": functions
        }
    
    def _calculate_cyclomatic_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity for a node."""
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        
        return complexity
    
    def _is_method(self, node: ast.FunctionDef, tree: ast.AST) -> bool:
        """Check if function is a class method."""
        for parent in ast.walk(tree):
            if isinstance(parent, ast.ClassDef):
                if node in parent.body:
                    return True
        return False
    
    def _has_return_value(self, node: ast.FunctionDef) -> bool:
        """Check if function has return statements with values."""
        for child in ast.walk(node):
            if isinstance(child, ast.Return) and child.value is not None:
                return True
        return False