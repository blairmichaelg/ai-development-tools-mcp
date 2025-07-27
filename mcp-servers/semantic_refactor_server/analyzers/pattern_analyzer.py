"""
Pattern analyzer for refactoring pattern detection.

Breaks down the high-complexity pattern analysis logic into focused methods.
"""

import ast
import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

from .base_analyzer import BaseAnalyzer, AnalysisResult
from ..core.errors import handle_analysis_errors, PatternAnalysisError
from ..utils.ast_utilities import calculate_complexity, extract_functions, extract_classes

logger = logging.getLogger(__name__)


@dataclass
class PatternMatch:
    """Represents a detected pattern match."""
    pattern_name: str
    pattern_type: str  # anti_pattern, design_pattern, refactoring_opportunity
    severity: str  # low, medium, high
    confidence: float
    description: str
    line_number: int
    end_line_number: Optional[int] = None
    affected_elements: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    effort_estimate: str = "medium"  # low, medium, high
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'pattern_name': self.pattern_name,
            'pattern_type': self.pattern_type,
            'severity': self.severity,
            'confidence': self.confidence,
            'description': self.description,
            'line_number': self.line_number,
            'end_line_number': self.end_line_number,
            'affected_elements': self.affected_elements,
            'suggestions': self.suggestions,
            'effort_estimate': self.effort_estimate
        }


@dataclass
class PatternAnalysisResult(AnalysisResult):
    """Result of pattern analysis."""
    patterns_found: List[PatternMatch] = field(default_factory=list)
    anti_patterns: List[PatternMatch] = field(default_factory=list)
    design_patterns: List[PatternMatch] = field(default_factory=list)
    refactoring_opportunities: List[PatternMatch] = field(default_factory=list)
    total_patterns: int = 0
    high_severity_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        base_dict = super().to_dict()
        base_dict.update({
            'patterns_found': [p.to_dict() for p in self.patterns_found],
            'anti_patterns': [p.to_dict() for p in self.anti_patterns],
            'design_patterns': [p.to_dict() for p in self.design_patterns],
            'refactoring_opportunities': [p.to_dict() for p in self.refactoring_opportunities],
            'total_patterns': self.total_patterns,
            'high_severity_count': self.high_severity_count
        })
        return base_dict


class PatternDetector(ABC):
    """Abstract base class for pattern detectors."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Pattern detector name."""
        pass
    
    @property
    @abstractmethod
    def pattern_type(self) -> str:
        """Type of patterns detected."""
        pass
    
    @abstractmethod
    def detect(self, tree: ast.AST, content: str, file_info: Any) -> List[PatternMatch]:
        """Detect patterns in AST."""
        pass


class ComplexityPatternDetector(PatternDetector):
    """Detects complexity-related anti-patterns."""
    
    @property
    def name(self) -> str:
        return "complexity_detector"
    
    @property
    def pattern_type(self) -> str:
        return "anti_pattern"
    
    def detect(self, tree: ast.AST, content: str, file_info: Any) -> List[PatternMatch]:
        """Detect complexity anti-patterns."""
        patterns = []
        
        # Detect long methods
        patterns.extend(self._detect_long_methods(tree))
        
        # Detect high cyclomatic complexity
        patterns.extend(self._detect_high_complexity(tree))
        
        # Detect too many parameters
        patterns.extend(self._detect_parameter_lists(tree))
        
        # Detect deep nesting
        patterns.extend(self._detect_deep_nesting(tree))
        
        return patterns
    
    def _detect_long_methods(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect methods that are too long."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if hasattr(node, 'end_lineno') and node.end_lineno:
                    line_count = node.end_lineno - node.lineno + 1
                    
                    if line_count > 50:  # Configurable threshold
                        severity = "high" if line_count > 100 else "medium"
                        
                        patterns.append(PatternMatch(
                            pattern_name="long_method",
                            pattern_type="anti_pattern",
                            severity=severity,
                            confidence=0.9,
                            description=f"Method '{node.name}' is {line_count} lines long",
                            line_number=node.lineno,
                            end_line_number=node.end_lineno,
                            affected_elements=[node.name],
                            suggestions=[
                                "Break method into smaller, focused methods",
                                "Extract logical sections into helper methods",
                                "Consider using composition over inheritance"
                            ],
                            effort_estimate="medium" if line_count < 80 else "high"
                        ))
        
        return patterns
    
    def _detect_high_complexity(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect methods with high cyclomatic complexity."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = calculate_complexity(node)
                
                if complexity.cyclomatic_complexity > 10:
                    severity = "high" if complexity.cyclomatic_complexity > 20 else "medium"
                    
                    patterns.append(PatternMatch(
                        pattern_name="high_complexity",
                        pattern_type="anti_pattern",
                        severity=severity,
                        confidence=1.0,
                        description=f"Method '{node.name}' has cyclomatic complexity of {complexity.cyclomatic_complexity}",
                        line_number=node.lineno,
                        end_line_number=getattr(node, 'end_lineno', node.lineno),
                        affected_elements=[node.name],
                        suggestions=[
                            "Reduce conditional logic complexity",
                            "Extract complex conditions into helper methods",
                            "Use polymorphism instead of complex conditionals",
                            "Consider using strategy pattern for complex logic"
                        ],
                        effort_estimate="high"
                    ))
        
        return patterns
    
    def _detect_parameter_lists(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect methods with too many parameters."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                param_count = len(node.args.args) + len(node.args.posonlyargs)
                if node.args.vararg:
                    param_count += 1
                if node.args.kwarg:
                    param_count += 1
                param_count += len(node.args.kwonlyargs)
                
                if param_count > 6:
                    severity = "high" if param_count > 10 else "medium"
                    
                    patterns.append(PatternMatch(
                        pattern_name="too_many_parameters",
                        pattern_type="anti_pattern",
                        severity=severity,
                        confidence=0.9,
                        description=f"Method '{node.name}' has {param_count} parameters",
                        line_number=node.lineno,
                        affected_elements=[node.name],
                        suggestions=[
                            "Group related parameters into a data class",
                            "Use builder pattern for complex object creation",
                            "Consider using configuration objects",
                            "Split method into smaller, focused methods"
                        ],
                        effort_estimate="medium"
                    ))
        
        return patterns
    
    def _detect_deep_nesting(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect deeply nested code structures."""
        patterns = []
        
        class NestingVisitor(ast.NodeVisitor):
            def __init__(self):
                self.current_depth = 0
                self.max_depth = 0
                self.max_depth_node = None
                self.current_function = None
                
                self.nesting_nodes = {
                    ast.If, ast.While, ast.For, ast.AsyncFor,
                    ast.With, ast.AsyncWith, ast.Try
                }
            
            def visit_FunctionDef(self, node):
                old_function = self.current_function
                old_depth = self.current_depth
                old_max_depth = self.max_depth
                old_max_node = self.max_depth_node
                
                self.current_function = node
                self.current_depth = 0
                self.max_depth = 0
                self.max_depth_node = None
                
                self.generic_visit(node)
                
                if self.max_depth > 4:  # Configurable threshold
                    patterns.append(PatternMatch(
                        pattern_name="deep_nesting",
                        pattern_type="anti_pattern",
                        severity="high" if self.max_depth > 6 else "medium",
                        confidence=0.9,
                        description=f"Method '{node.name}' has nesting depth of {self.max_depth}",
                        line_number=node.lineno,
                        affected_elements=[node.name],
                        suggestions=[
                            "Use early returns to reduce nesting",
                            "Extract nested logic into helper methods",
                            "Use guard clauses for preconditions",
                            "Consider using polymorphism"
                        ],
                        effort_estimate="medium"
                    ))
                
                self.current_function = old_function
                self.current_depth = old_depth
                self.max_depth = old_max_depth
                self.max_depth_node = old_max_node
            
            def visit_AsyncFunctionDef(self, node):
                self.visit_FunctionDef(node)
            
            def visit(self, node):
                if type(node) in self.nesting_nodes:
                    self.current_depth += 1
                    self.max_depth = max(self.max_depth, self.current_depth)
                    if self.current_depth == self.max_depth:
                        self.max_depth_node = node
                    
                    self.generic_visit(node)
                    self.current_depth -= 1
                else:
                    self.generic_visit(node)
        
        visitor = NestingVisitor()
        visitor.visit(tree)
        
        return patterns


class DesignPatternDetector(PatternDetector):
    """Detects common design patterns."""
    
    @property
    def name(self) -> str:
        return "design_pattern_detector"
    
    @property
    def pattern_type(self) -> str:
        return "design_pattern"
    
    def detect(self, tree: ast.AST, content: str, file_info: Any) -> List[PatternMatch]:
        """Detect design patterns."""
        patterns = []
        
        # Detect singleton pattern
        patterns.extend(self._detect_singleton_pattern(tree))
        
        # Detect factory pattern
        patterns.extend(self._detect_factory_pattern(tree))
        
        # Detect strategy pattern
        patterns.extend(self._detect_strategy_pattern(tree))
        
        # Detect observer pattern
        patterns.extend(self._detect_observer_pattern(tree))
        
        return patterns
    
    def _detect_singleton_pattern(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect singleton pattern implementation."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Look for singleton indicators
                has_instance_attr = False
                has_new_method = False
                
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        if item.name == '__new__':
                            has_new_method = True
                    elif isinstance(item, ast.Assign):
                        for target in item.targets:
                            if isinstance(target, ast.Name) and target.id == '_instance':
                                has_instance_attr = True
                
                if has_instance_attr or has_new_method:
                    patterns.append(PatternMatch(
                        pattern_name="singleton_pattern",
                        pattern_type="design_pattern",
                        severity="low",
                        confidence=0.7,
                        description=f"Class '{node.name}' appears to implement singleton pattern",
                        line_number=node.lineno,
                        affected_elements=[node.name],
                        suggestions=[
                            "Consider using module-level variables instead",
                            "Ensure thread safety in singleton implementation",
                            "Document singleton behavior clearly"
                        ],
                        effort_estimate="low"
                    ))
        
        return patterns
    
    def _detect_factory_pattern(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect factory pattern implementation."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Look for factory method indicators
                if (node.name.startswith('create_') or 
                    node.name.startswith('make_') or
                    node.name.endswith('_factory')):
                    
                    # Check if it returns different types based on input
                    has_conditional_returns = False
                    return_types = set()
                    
                    for child in ast.walk(node):
                        if isinstance(child, ast.Return) and child.value:
                            if isinstance(child.value, ast.Call):
                                if isinstance(child.value.func, ast.Name):
                                    return_types.add(child.value.func.id)
                            # Check if return is inside conditional
                            for parent in ast.walk(node):
                                if isinstance(parent, ast.If):
                                    if child in list(ast.walk(parent)):
                                        has_conditional_returns = True
                    
                    if has_conditional_returns and len(return_types) > 1:
                        patterns.append(PatternMatch(
                            pattern_name="factory_pattern",
                            pattern_type="design_pattern",
                            severity="low",
                            confidence=0.8,
                            description=f"Method '{node.name}' appears to implement factory pattern",
                            line_number=node.lineno,
                            affected_elements=[node.name],
                            suggestions=[
                                "Consider using abstract factory for related products",
                                "Document factory method behavior",
                                "Ensure consistent interface for created objects"
                            ],
                            effort_estimate="low"
                        ))
        
        return patterns
    
    def _detect_strategy_pattern(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect strategy pattern implementation."""
        patterns = []
        
        # Look for classes with similar methods (strategy implementations)
        classes_with_methods = {}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods = [item.name for item in node.body 
                          if isinstance(item, ast.FunctionDef) and not item.name.startswith('_')]
                if methods:
                    classes_with_methods[node.name] = (methods, node.lineno)
        
        # Find classes with similar method signatures
        for name1, (methods1, line1) in classes_with_methods.items():
            for name2, (methods2, line2) in classes_with_methods.items():
                if name1 < name2:  # Avoid duplicates
                    common_methods = set(methods1) & set(methods2)
                    if len(common_methods) > 0 and len(common_methods) == len(methods1) == len(methods2):
                        patterns.append(PatternMatch(
                            pattern_name="strategy_pattern",
                            pattern_type="design_pattern",
                            severity="low",
                            confidence=0.6,
                            description=f"Classes '{name1}' and '{name2}' may implement strategy pattern",
                            line_number=min(line1, line2),
                            affected_elements=[name1, name2],
                            suggestions=[
                                "Consider using abstract base class for strategies",
                                "Implement context class for strategy selection",
                                "Document strategy interface"
                            ],
                            effort_estimate="low"
                        ))
        
        return patterns
    
    def _detect_observer_pattern(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect observer pattern implementation."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                has_observers_list = False
                has_notify_method = False
                has_subscribe_method = False
                
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        if item.name in ['notify', 'notify_all', 'update_observers']:
                            has_notify_method = True
                        elif item.name in ['subscribe', 'add_observer', 'register']:
                            has_subscribe_method = True
                    elif isinstance(item, ast.Assign):
                        for target in item.targets:
                            if isinstance(target, ast.Name) and 'observer' in target.id.lower():
                                has_observers_list = True
                
                if has_observers_list and (has_notify_method or has_subscribe_method):
                    patterns.append(PatternMatch(
                        pattern_name="observer_pattern",
                        pattern_type="design_pattern",
                        severity="low",
                        confidence=0.7,
                        description=f"Class '{node.name}' appears to implement observer pattern",
                        line_number=node.lineno,
                        affected_elements=[node.name],
                        suggestions=[
                            "Ensure proper observer lifecycle management",
                            "Consider using weak references to prevent memory leaks",
                            "Document observer interface"
                        ],
                        effort_estimate="low"
                    ))
        
        return patterns


class RefactoringOpportunityDetector(PatternDetector):
    """Detects refactoring opportunities."""
    
    @property
    def name(self) -> str:
        return "refactoring_detector"
    
    @property
    def pattern_type(self) -> str:
        return "refactoring_opportunity"
    
    def detect(self, tree: ast.AST, content: str, file_info: Any) -> List[PatternMatch]:
        """Detect refactoring opportunities."""
        patterns = []
        
        # Detect code duplication
        patterns.extend(self._detect_code_duplication(tree, content))
        
        # Detect large classes
        patterns.extend(self._detect_large_classes(tree))
        
        # Detect unused variables
        patterns.extend(self._detect_unused_variables(tree))
        
        # Detect string concatenation
        patterns.extend(self._detect_string_concatenation(tree))
        
        return patterns
    
    def _detect_code_duplication(self, tree: ast.AST, content: str) -> List[PatternMatch]:
        """Detect potential code duplication."""
        patterns = []
        
        # Simple approach: look for similar function bodies
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Get function body as string
                if hasattr(node, 'end_lineno'):
                    lines = content.split('\n')
                    body_lines = lines[node.lineno:node.end_lineno]
                    body = '\n'.join(body_lines)
                    functions.append((node.name, node.lineno, body, len(body_lines)))
        
        # Compare functions for similarity
        for i, (name1, line1, body1, len1) in enumerate(functions):
            for j, (name2, line2, body2, len2) in enumerate(functions[i+1:], i+1):
                # Simple similarity check (could be improved)
                if len1 > 5 and len2 > 5:  # Only check substantial functions
                    # Calculate simple similarity based on common lines
                    lines1 = set(line.strip() for line in body1.split('\n') if line.strip())
                    lines2 = set(line.strip() for line in body2.split('\n') if line.strip())
                    
                    if lines1 and lines2:
                        similarity = len(lines1 & lines2) / len(lines1 | lines2)
                        
                        if similarity > 0.5:  # 50% similarity threshold
                            patterns.append(PatternMatch(
                                pattern_name="code_duplication",
                                pattern_type="refactoring_opportunity",
                                severity="medium",
                                confidence=similarity,
                                description=f"Functions '{name1}' and '{name2}' have {similarity:.1%} similarity",
                                line_number=min(line1, line2),
                                affected_elements=[name1, name2],
                                suggestions=[
                                    "Extract common logic into shared helper method",
                                    "Use template method pattern",
                                    "Consider using composition over duplication"
                                ],
                                effort_estimate="medium"
                            ))
        
        return patterns
    
    def _detect_large_classes(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect classes that are too large."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                method_count = len([item for item in node.body 
                                  if isinstance(item, ast.FunctionDef)])
                
                if method_count > 15:  # Configurable threshold
                    severity = "high" if method_count > 25 else "medium"
                    
                    patterns.append(PatternMatch(
                        pattern_name="large_class",
                        pattern_type="refactoring_opportunity",
                        severity=severity,
                        confidence=0.9,
                        description=f"Class '{node.name}' has {method_count} methods",
                        line_number=node.lineno,
                        affected_elements=[node.name],
                        suggestions=[
                            "Split class into smaller, focused classes",
                            "Extract related methods into separate classes",
                            "Use composition to break down responsibilities",
                            "Consider using mixins for shared behavior"
                        ],
                        effort_estimate="high"
                    ))
        
        return patterns
    
    def _detect_unused_variables(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect potentially unused variables."""
        patterns = []
        
        # This is a simplified detection - the SymbolAnalyzer handles this better
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Collect assigned variables
                assigned_vars = set()
                used_vars = set()
                
                for child in ast.walk(node):
                    if isinstance(child, ast.Name):
                        if isinstance(child.ctx, ast.Store):
                            assigned_vars.add(child.id)
                        elif isinstance(child.ctx, ast.Load):
                            used_vars.add(child.id)
                
                unused_vars = assigned_vars - used_vars
                if unused_vars:
                    patterns.append(PatternMatch(
                        pattern_name="unused_variables",
                        pattern_type="refactoring_opportunity",
                        severity="low",
                        confidence=0.6,
                        description=f"Function '{node.name}' has unused variables: {', '.join(unused_vars)}",
                        line_number=node.lineno,
                        affected_elements=[node.name],
                        suggestions=[
                            "Remove unused variables",
                            "Use underscore prefix for intentionally unused variables",
                            "Consider if variables are needed for future use"
                        ],
                        effort_estimate="low"
                    ))
        
        return patterns
    
    def _detect_string_concatenation(self, tree: ast.AST) -> List[PatternMatch]:
        """Detect inefficient string concatenation."""
        patterns = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
                # Check if both operands are strings
                left_is_str = isinstance(node.left, ast.Str) or (
                    isinstance(node.left, ast.Call) and 
                    isinstance(node.left.func, ast.Name) and 
                    node.left.func.id == 'str'
                )
                right_is_str = isinstance(node.right, ast.Str) or (
                    isinstance(node.right, ast.Call) and 
                    isinstance(node.right.func, ast.Name) and 
                    node.right.func.id == 'str'
                )
                
                if left_is_str and right_is_str:
                    patterns.append(PatternMatch(
                        pattern_name="string_concatenation",
                        pattern_type="refactoring_opportunity",
                        severity="low",
                        confidence=0.8,
                        description="String concatenation using + operator",
                        line_number=node.lineno,
                        affected_elements=[],
                        suggestions=[
                            "Use f-strings for better performance and readability",
                            "Use str.join() for multiple concatenations",
                            "Consider using string templates"
                        ],
                        effort_estimate="low"
                    ))
        
        return patterns


class PatternAnalyzer(BaseAnalyzer):
    """
    Analyzer for detecting code patterns and refactoring opportunities.
    
    Provides comprehensive pattern analysis including:
    - Anti-pattern detection
    - Design pattern recognition
    - Refactoring opportunity identification
    - Code quality assessment
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Initialize pattern detectors
        self.detectors = [
            ComplexityPatternDetector(),
            DesignPatternDetector(),
            RefactoringOpportunityDetector()
        ]
    
    @property
    def name(self) -> str:
        return "pattern_analyzer"
    
    @handle_analysis_errors
    def analyze(self, file_path: str, pattern_name: Optional[str] = None, **kwargs) -> PatternAnalysisResult:
        """
        Analyze file for patterns.
        
        Args:
            file_path: Path to Python file
            pattern_name: Specific pattern to detect (optional)
            **kwargs: Additional analysis parameters
            
        Returns:
            PatternAnalysisResult with detected patterns
        """
        import time
        start_time = time.time()
        
        content, tree, file_info = self._prepare_analysis(file_path)
        
        all_patterns = []
        
        # Run all detectors
        for detector in self.detectors:
            try:
                if pattern_name is None or detector.name == pattern_name:
                    patterns = detector.detect(tree, content, file_info)
                    all_patterns.extend(patterns)
            except Exception as e:
                logger.error(f"Error in detector {detector.name}: {e}")
                self.errors.append(f"Detector {detector.name} failed: {e}")
        
        # Categorize patterns
        anti_patterns = [p for p in all_patterns if p.pattern_type == "anti_pattern"]
        design_patterns = [p for p in all_patterns if p.pattern_type == "design_pattern"]
        refactoring_opportunities = [p for p in all_patterns if p.pattern_type == "refactoring_opportunity"]
        
        # Filter by confidence threshold
        min_confidence = self.config.min_pattern_confidence
        filtered_patterns = [p for p in all_patterns if p.confidence >= min_confidence]
        
        result = PatternAnalysisResult(
            file_path=file_path,
            analyzer_name=self.name,
            patterns_found=filtered_patterns,
            anti_patterns=[p for p in anti_patterns if p.confidence >= min_confidence],
            design_patterns=[p for p in design_patterns if p.confidence >= min_confidence],
            refactoring_opportunities=[p for p in refactoring_opportunities if p.confidence >= min_confidence],
            total_patterns=len(filtered_patterns),
            high_severity_count=len([p for p in filtered_patterns if p.severity == "high"]),
            execution_time=time.time() - start_time
        )
        
        return result
    
    def suggest_refactoring_for_pattern(self, file_path: str, pattern_name: str) -> Dict[str, Any]:
        """
        Get specific refactoring suggestions for a pattern.
        
        Args:
            file_path: Path to Python file
            pattern_name: Name of pattern to analyze
            
        Returns:
            Dictionary with specific refactoring suggestions
        """
        result = self.analyze(file_path, pattern_name)
        
        pattern_suggestions = {
            'file_path': file_path,
            'pattern_name': pattern_name,
            'matches_found': [],
            'general_suggestions': [],
            'effort_estimate': 'unknown'
        }
        
        matching_patterns = [p for p in result.patterns_found if p.pattern_name == pattern_name]
        
        if matching_patterns:
            pattern_suggestions['matches_found'] = [p.to_dict() for p in matching_patterns]
            
            # Aggregate suggestions
            all_suggestions = []
            effort_levels = []
            
            for pattern in matching_patterns:
                all_suggestions.extend(pattern.suggestions)
                effort_levels.append(pattern.effort_estimate)
            
            # Remove duplicates and sort
            pattern_suggestions['general_suggestions'] = list(set(all_suggestions))
            
            # Determine overall effort
            if 'high' in effort_levels:
                pattern_suggestions['effort_estimate'] = 'high'
            elif 'medium' in effort_levels:
                pattern_suggestions['effort_estimate'] = 'medium'
            else:
                pattern_suggestions['effort_estimate'] = 'low'
        
        return pattern_suggestions