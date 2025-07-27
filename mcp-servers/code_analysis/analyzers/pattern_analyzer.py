"""
Pattern Analyzer - Code pattern and anti-pattern detection.

Extracted from detect_code_patterns function in tools.py to reduce complexity.
"""

import ast
import json
import re
from typing import Dict, Any, List
from .base_analyzer import BaseAnalyzer
from ..core.cache import cache
from ..core.errors import handle_error, create_success_response


class PatternAnalyzer(BaseAnalyzer):
    """Detect common code patterns and potential issues."""
    
    def __init__(self):
        super().__init__("pattern")
    
    @handle_error
    @cache(ttl=3600)  # Cache for 1 hour
    def detect_code_patterns(self, file_path: str) -> str:
        """
        Detect common code patterns and potential issues.
        
        Args:
            file_path: Path to Python file to analyze
            
        Returns:
            JSON string with pattern analysis results
        """
        self.validate_file_path(file_path)
        
        try:
            code = self._read_file_safely(file_path)
            tree = ast.parse(code)
            
            patterns = {
                "file": file_path,
                "design_patterns": [],
                "anti_patterns": [],
                "code_smells": []
            }
            
            # Detect design patterns
            self._detect_design_patterns(tree, patterns)
            
            # Detect anti-patterns and code smells
            self._detect_anti_patterns_and_smells(code, tree, patterns)
            
            self.logger.info(f"Pattern analysis completed",
                           file_path=file_path,
                           design_patterns=len(patterns["design_patterns"]),
                           anti_patterns=len(patterns["anti_patterns"]),
                           code_smells=len(patterns["code_smells"]))
            
            return create_success_response(patterns, "Pattern analysis completed successfully")
            
        except Exception as e:
            return json.dumps({"error": f"Pattern detection failed: {str(e)}"})
    
    def _detect_design_patterns(self, tree: ast.AST, patterns: Dict[str, Any]) -> None:
        """Detect common design patterns."""
        singleton_pattern = False
        factory_pattern = False
        observer_pattern = False
        strategy_pattern = False
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Check for Singleton pattern
                for method in node.body:
                    if isinstance(method, ast.FunctionDef) and method.name == '__new__':
                        singleton_pattern = True
                
                # Check for Factory pattern
                if 'factory' in node.name.lower() or 'Factory' in node.name:
                    factory_pattern = True
                
                # Check for Observer pattern
                if any(method.name in ['notify', 'update', 'subscribe', 'unsubscribe'] 
                       for method in node.body if isinstance(method, ast.FunctionDef)):
                    observer_pattern = True
                
                # Check for Strategy pattern
                if any(method.name in ['execute', 'algorithm', 'strategy'] 
                       for method in node.body if isinstance(method, ast.FunctionDef)):
                    strategy_pattern = True
        
        if singleton_pattern:
            patterns["design_patterns"].append("Singleton Pattern detected")
        if factory_pattern:
            patterns["design_patterns"].append("Factory Pattern detected")
        if observer_pattern:
            patterns["design_patterns"].append("Observer Pattern detected")
        if strategy_pattern:
            patterns["design_patterns"].append("Strategy Pattern detected")
    
    def _detect_anti_patterns_and_smells(self, code: str, tree: ast.AST, patterns: Dict[str, Any]) -> None:
        """Detect anti-patterns and code smells."""
        lines = code.split('\n')
        
        # Line-based analysis
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            # Long lines
            if len(line) > 120:
                patterns["code_smells"].append(f"Line {i}: Long line ({len(line)} characters)")
            
            # TODO comments
            if 'TODO' in stripped or 'FIXME' in stripped:
                patterns["code_smells"].append(f"Line {i}: TODO/FIXME comment found")
            
            # Magic numbers
            if re.search(r'\b\d{2,}\b', stripped) and not re.search(r'["\'].*\d+.*["\']', stripped):
                patterns["anti_patterns"].append(f"Line {i}: Possible magic number")
            
            # Commented out code
            if stripped.startswith('#') and any(keyword in stripped for keyword in ['def ', 'if ', 'for ', 'while ', 'class ']):
                patterns["code_smells"].append(f"Line {i}: Commented out code detected")
        
        # AST-based analysis
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # God class (too many methods)
                method_count = sum(1 for item in node.body if isinstance(item, ast.FunctionDef))
                if method_count > 20:
                    patterns["anti_patterns"].append(f"Class '{node.name}': God class (too many methods: {method_count})")
                
                # Data class without methods (anemic domain model)
                if method_count <= 2 and len(node.body) > 5:
                    patterns["anti_patterns"].append(f"Class '{node.name}': Anemic domain model (data without behavior)")
            
            elif isinstance(node, ast.FunctionDef):
                # Long parameter list
                param_count = len(node.args.args)
                if param_count > 7:
                    patterns["anti_patterns"].append(f"Function '{node.name}': Too many parameters ({param_count})")
                
                # Function with no docstring
                if not ast.get_docstring(node) and not node.name.startswith('_'):
                    patterns["code_smells"].append(f"Function '{node.name}': Missing docstring")
        
        # Check for code duplication
        self._detect_code_duplication(lines, patterns)
    
    def _detect_code_duplication(self, lines: List[str], patterns: Dict[str, Any]) -> None:
        """Detect potential code duplication."""
        line_counts = {}
        for i, line in enumerate(lines):
            stripped = line.strip()
            # Only consider non-trivial lines
            if len(stripped) > 15 and not stripped.startswith('#') and stripped not in ['{', '}', '(', ')', '[', ']']:
                if stripped in line_counts:
                    line_counts[stripped].append(i + 1)
                else:
                    line_counts[stripped] = [i + 1]
        
        for line_content, line_numbers in line_counts.items():
            if len(line_numbers) > 2:
                patterns["anti_patterns"].append({
                    "type": "code_duplication",
                    "lines": line_numbers,
                    "content": line_content,
                    "message": f"Duplicate code found on lines {line_numbers}"
                })