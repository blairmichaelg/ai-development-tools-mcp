"""
Symbol analyzer for unused symbol detection.

Breaks down the high-complexity symbol detection logic into focused methods.
"""

import ast
import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field

from .base_analyzer import BaseAnalyzer, AnalysisResult
from ..core.errors import handle_analysis_errors, DependencyMissingError
from ..utils.ast_utilities import get_call_targets, get_variable_names, find_imports

logger = logging.getLogger(__name__)


@dataclass
class SymbolInfo:
    """Information about a symbol."""
    name: str
    symbol_type: str  # function, class, variable, import
    line_number: int
    end_line_number: Optional[int] = None
    is_private: bool = False
    is_exported: bool = False
    is_used: bool = False
    usage_count: int = 0
    confidence: float = 1.0
    context: str = ""
    suggestions: List[str] = field(default_factory=list)


@dataclass
class SymbolAnalysisResult(AnalysisResult):
    """Result of symbol analysis."""
    unused_symbols: List[SymbolInfo] = field(default_factory=list)
    total_symbols: int = 0
    unused_count: int = 0
    confidence_threshold: float = 0.8
    analysis_method: str = "ast"  # ast or vulture
    
    def to_dict(self) -> Dict[str, Any]:
        base_dict = super().to_dict()
        base_dict.update({
            'unused_symbols': [symbol.__dict__ for symbol in self.unused_symbols],
            'total_symbols': self.total_symbols,
            'unused_count': self.unused_count,
            'confidence_threshold': self.confidence_threshold,
            'analysis_method': self.analysis_method
        })
        return base_dict


class SymbolCollector(ast.NodeVisitor):
    """AST visitor to collect all symbol definitions."""
    
    def __init__(self):
        self.symbols = {}
        self.current_class = None
        self.exported_names = set()
    
    def visit_FunctionDef(self, node):
        """Visit function definition."""
        symbol_info = SymbolInfo(
            name=node.name,
            symbol_type='method' if self.current_class else 'function',
            line_number=node.lineno,
            end_line_number=getattr(node, 'end_lineno', node.lineno),
            is_private=node.name.startswith('_'),
            context=f"in class {self.current_class.name}" if self.current_class else "module level"
        )
        self.symbols[node.name] = symbol_info
        self.generic_visit(node)
    
    def visit_AsyncFunctionDef(self, node):
        """Visit async function definition."""
        self.visit_FunctionDef(node)  # Same logic
    
    def visit_ClassDef(self, node):
        """Visit class definition."""
        symbol_info = SymbolInfo(
            name=node.name,
            symbol_type='class',
            line_number=node.lineno,
            end_line_number=getattr(node, 'end_lineno', node.lineno),
            is_private=node.name.startswith('_'),
            context="module level"
        )
        self.symbols[node.name] = symbol_info
        
        # Visit class body with context
        old_class = self.current_class
        self.current_class = node
        try:
            self.generic_visit(node)
        finally:
            self.current_class = old_class
    
    def visit_Import(self, node):
        """Visit import statement."""
        for alias in node.names:
            name = alias.asname if alias.asname else alias.name
            symbol_info = SymbolInfo(
                name=name,
                symbol_type='import',
                line_number=node.lineno,
                context=f"import {alias.name}"
            )
            self.symbols[name] = symbol_info
    
    def visit_ImportFrom(self, node):
        """Visit from-import statement."""
        for alias in node.names:
            if alias.name == '*':
                # Star imports are complex to analyze
                continue
            
            name = alias.asname if alias.asname else alias.name
            symbol_info = SymbolInfo(
                name=name,
                symbol_type='import',
                line_number=node.lineno,
                context=f"from {node.module} import {alias.name}"
            )
            self.symbols[name] = symbol_info
    
    def visit_Assign(self, node):
        """Visit assignment to collect variable definitions."""
        for target in node.targets:
            if isinstance(target, ast.Name):
                # Skip if it's already defined (function/class)
                if target.id not in self.symbols:
                    symbol_info = SymbolInfo(
                        name=target.id,
                        symbol_type='variable',
                        line_number=node.lineno,
                        is_private=target.id.startswith('_'),
                        context=f"in class {self.current_class.name}" if self.current_class else "module level"
                    )
                    self.symbols[target.id] = symbol_info


class UsageAnalyzer(ast.NodeVisitor):
    """AST visitor to track symbol usage."""
    
    def __init__(self, symbols: Dict[str, SymbolInfo]):
        self.symbols = symbols
        self.usage_counts = {name: 0 for name in symbols.keys()}
    
    def visit_Name(self, node):
        """Visit name usage."""
        if isinstance(node.ctx, ast.Load) and node.id in self.symbols:
            self.usage_counts[node.id] += 1
            self.symbols[node.id].is_used = True
            self.symbols[node.id].usage_count += 1
        
        self.generic_visit(node)
    
    def visit_Attribute(self, node):
        """Visit attribute access."""
        # This is more complex - we might be accessing a method/attribute
        # For now, we'll just mark the base object as used if it's a known symbol
        if isinstance(node.value, ast.Name) and node.value.id in self.symbols:
            self.usage_counts[node.value.id] += 1
            self.symbols[node.value.id].is_used = True
            self.symbols[node.value.id].usage_count += 1
        
        self.generic_visit(node)


class SymbolAnalyzer(BaseAnalyzer):
    """
    Analyzer for detecting unused symbols.
    
    Provides comprehensive symbol analysis including:
    - Function and class definitions
    - Import statements  
    - Variable assignments
    - Usage tracking
    - Confidence scoring
    """
    
    @property
    def name(self) -> str:
        return "symbol_analyzer"
    
    @handle_analysis_errors
    def analyze(self, file_path: str, scope: str = "file", **kwargs) -> SymbolAnalysisResult:
        """
        Analyze file for unused symbols.
        
        Args:
            file_path: Path to Python file
            scope: Analysis scope ('file' or 'project')
            **kwargs: Additional analysis parameters
            
        Returns:
            SymbolAnalysisResult with unused symbols
        """
        import time
        start_time = time.time()
        
        try:
            # Try vulture first if available
            result = self._analyze_with_vulture(file_path, scope, **kwargs)
            result.analysis_method = "vulture"
        except DependencyMissingError:
            # Fall back to AST analysis
            logger.info("Vulture not available, using AST-based analysis")
            result = self._analyze_with_ast(file_path, scope, **kwargs)
            result.analysis_method = "ast"
        
        result.execution_time = time.time() - start_time
        return result
    
    def _analyze_with_vulture(self, file_path: str, scope: str, **kwargs) -> SymbolAnalysisResult:
        """Analyze using vulture library."""
        try:
            import vulture
        except ImportError:
            raise DependencyMissingError(
                "vulture library not available",
                dependency="vulture",
                install_command="pip install vulture",
                fallback_available=True
            )
        
        # Initialize vulture
        v = vulture.Vulture(verbose=False)
        
        if scope == "file":
            v.scavenge([file_path])
        else:
            # For project scope, analyze the directory
            import os
            directory = os.path.dirname(file_path)
            v.scavenge([directory])
        
        # Convert vulture results to our format
        unused_symbols = []
        
        for item in v.get_unused_code():
            # Filter to only include items from the target file
            if scope == "file" and item.filename != file_path:
                continue
            
            symbol_info = SymbolInfo(
                name=item.name,
                symbol_type=self._get_vulture_symbol_type(item),
                line_number=item.first_lineno,
                confidence=item.confidence / 100.0,  # Convert to 0-1 range
                context=f"{item.typ} in {item.filename}",
                suggestions=self._generate_vulture_suggestions(item)
            )
            
            # Only include symbols above confidence threshold
            if symbol_info.confidence >= self.config.confidence_threshold:
                unused_symbols.append(symbol_info)
        
        return SymbolAnalysisResult(
            file_path=file_path,
            analyzer_name=self.name,
            unused_symbols=unused_symbols,
            total_symbols=len(v.defined_names),
            unused_count=len(unused_symbols),
            confidence_threshold=self.config.confidence_threshold
        )
    
    def _analyze_with_ast(self, file_path: str, scope: str, **kwargs) -> SymbolAnalysisResult:
        """Analyze using AST-based approach."""
        content, tree, file_info = self._prepare_analysis(file_path)
        
        # Collect all symbol definitions
        collector = SymbolCollector()
        collector.visit(tree)
        symbols = collector.symbols
        
        # Analyze usage
        usage_analyzer = UsageAnalyzer(symbols)
        usage_analyzer.visit(tree)
        
        # Find unused symbols
        unused_symbols = []
        for name, symbol in symbols.items():
            if not symbol.is_used:
                # Calculate confidence based on symbol type and context
                confidence = self._calculate_ast_confidence(symbol, content)
                
                if confidence >= self.config.confidence_threshold:
                    symbol.confidence = confidence
                    symbol.suggestions = self._generate_ast_suggestions(symbol)
                    unused_symbols.append(symbol)
        
        return SymbolAnalysisResult(
            file_path=file_path,
            analyzer_name=self.name,
            unused_symbols=unused_symbols,
            total_symbols=len(symbols),
            unused_count=len(unused_symbols),
            confidence_threshold=self.config.confidence_threshold
        )
    
    def _get_vulture_symbol_type(self, item) -> str:
        """Convert vulture item type to our symbol type."""
        type_mapping = {
            'function': 'function',
            'method': 'method',
            'class': 'class',
            'variable': 'variable',
            'attribute': 'attribute',
            'import': 'import',
            'property': 'property'
        }
        return type_mapping.get(item.typ, 'unknown')
    
    def _generate_vulture_suggestions(self, item) -> List[str]:
        """Generate suggestions for vulture-detected unused code."""
        suggestions = []
        
        if item.typ == 'import':
            suggestions.append(f"Remove unused import '{item.name}'")
        elif item.typ in ['function', 'method']:
            if item.name.startswith('_'):
                suggestions.append(f"Consider removing private {item.typ} '{item.name}' if truly unused")
            else:
                suggestions.append(f"Remove unused {item.typ} '{item.name}' or mark as private if intended for future use")
        elif item.typ == 'class':
            suggestions.append(f"Remove unused class '{item.name}' or add usage")
        elif item.typ == 'variable':
            suggestions.append(f"Remove unused variable '{item.name}'")
        
        if item.confidence < 100:
            suggestions.append(f"Confidence: {item.confidence}% - verify before removing")
        
        return suggestions
    
    def _calculate_ast_confidence(self, symbol: SymbolInfo, content: str) -> float:
        """Calculate confidence for AST-based detection."""
        confidence = 1.0
        
        # Lower confidence for private symbols (might be used externally)
        if symbol.is_private:
            confidence *= 0.7
        
        # Lower confidence for imports (might be used in string literals, etc.)
        if symbol.symbol_type == 'import':
            confidence *= 0.8
            
            # Check if import name appears in strings
            if f"'{symbol.name}'" in content or f'"{symbol.name}"' in content:
                confidence *= 0.5
        
        # Lower confidence for dunder methods
        if symbol.name.startswith('__') and symbol.name.endswith('__'):
            confidence *= 0.3
        
        # Lower confidence for variables (might be used in dynamic contexts)
        if symbol.symbol_type == 'variable':
            confidence *= 0.6
        
        # Higher confidence for functions/classes with clear unused status
        if symbol.symbol_type in ['function', 'class', 'method']:
            confidence *= 1.1
        
        return min(confidence, 1.0)
    
    def _generate_ast_suggestions(self, symbol: SymbolInfo) -> List[str]:
        """Generate suggestions for AST-detected unused symbols."""
        suggestions = []
        
        if symbol.symbol_type == 'import':
            suggestions.append(f"Remove unused import '{symbol.name}'")
            suggestions.append("Check if used in string literals or dynamic imports")
        
        elif symbol.symbol_type in ['function', 'method']:
            if symbol.is_private:
                suggestions.append(f"Remove private {symbol.symbol_type} '{symbol.name}' if truly unused")
            else:
                suggestions.append(f"Remove {symbol.symbol_type} '{symbol.name}' or mark as private with leading underscore")
                suggestions.append("Consider if this is part of a public API")
        
        elif symbol.symbol_type == 'class':
            suggestions.append(f"Remove unused class '{symbol.name}'")
            suggestions.append("Check if used through dynamic instantiation")
        
        elif symbol.symbol_type == 'variable':
            suggestions.append(f"Remove unused variable '{symbol.name}'")
            suggestions.append("Verify not used in eval() or similar dynamic contexts")
        
        # Add confidence note
        if symbol.confidence < 1.0:
            suggestions.append(f"Confidence: {symbol.confidence:.1%} - manual verification recommended")
        
        return suggestions
    
    def find_unused_in_scope(self, file_path: str, entity_name: str) -> Dict[str, Any]:
        """
        Find unused symbols within a specific scope (function, class, etc.).
        
        Args:
            file_path: Path to Python file
            entity_name: Name of function/class to analyze
            
        Returns:
            Dictionary with scoped unused symbol analysis
        """
        content, tree, file_info = self._prepare_analysis(file_path)
        
        # Find the target entity
        target_node = None
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name == entity_name:
                    target_node = node
                    break
        
        if not target_node:
            return {
                'entity_name': entity_name,
                'found': False,
                'error': f"Entity '{entity_name}' not found in {file_path}"
            }
        
        # Analyze just this scope
        collector = SymbolCollector()
        collector.visit(target_node)
        symbols = collector.symbols
        
        usage_analyzer = UsageAnalyzer(symbols)
        usage_analyzer.visit(target_node)
        
        # Find unused symbols in this scope
        unused_symbols = [
            symbol for symbol in symbols.values()
            if not symbol.is_used and 
            self._calculate_ast_confidence(symbol, content) >= self.config.confidence_threshold
        ]
        
        return {
            'entity_name': entity_name,
            'entity_type': type(target_node).__name__,
            'line_number': target_node.lineno,
            'total_symbols': len(symbols),
            'unused_symbols': [symbol.__dict__ for symbol in unused_symbols],
            'unused_count': len(unused_symbols),
            'found': True
        }
    
    def get_symbol_dependencies(self, file_path: str) -> Dict[str, Any]:
        """
        Get symbol dependency information.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Dictionary with dependency analysis
        """
        content, tree, file_info = self._prepare_analysis(file_path)
        
        # Get all imports
        imports = find_imports(tree)
        
        # Get all function calls
        calls = get_call_targets(tree)
        
        # Get all variable names
        variables = get_variable_names(tree)
        
        # Collect symbol definitions
        collector = SymbolCollector()
        collector.visit(tree)
        defined_symbols = set(collector.symbols.keys())
        
        # Find external dependencies
        external_calls = calls - defined_symbols
        
        return {
            'file_path': file_path,
            'imports': {
                'standard_library': len(imports['standard']),
                'third_party': len(imports['third_party']),
                'local': len(imports['local'])
            },
            'defined_symbols': len(defined_symbols),
            'external_calls': len(external_calls),
            'variables': len(variables),
            'dependency_ratio': len(external_calls) / max(len(defined_symbols), 1),
            'top_external_dependencies': list(external_calls)[:10]
        }