"""
Performance analyzer for optimization suggestions.

Breaks down the high-complexity performance analysis logic into focused methods.
"""

import ast
import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field

from .base_analyzer import BaseAnalyzer, AnalysisResult
from ..core.errors import handle_analysis_errors, PerformanceAnalysisError
from ..utils.ast_utilities import calculate_complexity, extract_functions, extract_classes

logger = logging.getLogger(__name__)


@dataclass
class PerformanceOptimization:
    """Represents a performance optimization suggestion."""
    optimization_type: str  # loop, algorithm, data_structure, io, computation
    severity: str  # low, medium, high, critical
    confidence: float
    description: str
    line_number: int
    end_line_number: Optional[int] = None
    affected_code: str = ""
    suggestions: List[str] = field(default_factory=list)
    performance_impact: str = "medium"  # low, medium, high
    implementation_effort: str = "medium"  # low, medium, high
    estimated_speedup: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'optimization_type': self.optimization_type,
            'severity': self.severity,
            'confidence': self.confidence,
            'description': self.description,
            'line_number': self.line_number,
            'end_line_number': self.end_line_number,
            'affected_code': self.affected_code,
            'suggestions': self.suggestions,
            'performance_impact': self.performance_impact,
            'implementation_effort': self.implementation_effort,
            'estimated_speedup': self.estimated_speedup
        }


@dataclass
class PerformanceAnalysisResult(AnalysisResult):
    """Result of performance analysis."""
    optimizations: List[PerformanceOptimization] = field(default_factory=list)
    total_optimizations: int = 0
    critical_count: int = 0
    high_impact_count: int = 0
    performance_score: float = 100.0  # 0-100, higher is better
    
    def to_dict(self) -> Dict[str, Any]:
        base_dict = super().to_dict()
        base_dict.update({
            'optimizations': [opt.to_dict() for opt in self.optimizations],
            'total_optimizations': self.total_optimizations,
            'critical_count': self.critical_count,
            'high_impact_count': self.high_impact_count,
            'performance_score': self.performance_score
        })
        return base_dict


class PerformanceAnalyzer(BaseAnalyzer):
    """
    Analyzer for detecting performance optimization opportunities.
    
    Provides comprehensive performance analysis including:
    - Loop optimization opportunities
    - Algorithm complexity issues
    - Data structure inefficiencies
    - I/O bottlenecks
    - Computational improvements
    """
    
    @property
    def name(self) -> str:
        return "performance_analyzer"
    
    @handle_analysis_errors
    def analyze(self, file_path: str, **kwargs) -> PerformanceAnalysisResult:
        """
        Analyze file for performance optimization opportunities.
        
        Args:
            file_path: Path to Python file
            **kwargs: Additional analysis parameters
            
        Returns:
            PerformanceAnalysisResult with optimization suggestions
        """
        import time
        start_time = time.time()
        
        content, tree, file_info = self._prepare_analysis(file_path)
        
        optimizations = []
        
        # Detect various performance issues
        optimizations.extend(self._detect_loop_optimizations(tree, content))
        optimizations.extend(self._detect_algorithm_issues(tree, content))
        optimizations.extend(self._detect_data_structure_issues(tree, content))
        optimizations.extend(self._detect_io_issues(tree, content))
        optimizations.extend(self._detect_computation_issues(tree, content))
        optimizations.extend(self._detect_memory_issues(tree, content))
        
        # Filter by confidence threshold
        min_confidence = getattr(self.config, 'min_performance_confidence', 0.6)
        filtered_optimizations = [opt for opt in optimizations if opt.confidence >= min_confidence]
        
        # Calculate performance score
        performance_score = self._calculate_performance_score(filtered_optimizations, file_info)
        
        result = PerformanceAnalysisResult(
            file_path=file_path,
            analyzer_name=self.name,
            optimizations=filtered_optimizations,
            total_optimizations=len(filtered_optimizations),
            critical_count=len([opt for opt in filtered_optimizations if opt.severity == "critical"]),
            high_impact_count=len([opt for opt in filtered_optimizations if opt.performance_impact == "high"]),
            performance_score=performance_score,
            execution_time=time.time() - start_time
        )
        
        return result
    
    def _detect_loop_optimizations(self, tree: ast.AST, content: str) -> List[PerformanceOptimization]:
        """Detect loop optimization opportunities."""
        optimizations = []
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.AsyncFor)):
                optimizations.extend(self._analyze_for_loop(node, content))
            elif isinstance(node, ast.While):
                optimizations.extend(self._analyze_while_loop(node, content))
            elif isinstance(node, ast.ListComp):
                optimizations.extend(self._analyze_list_comprehension(node, content))
        
        return optimizations
    
    def _analyze_for_loop(self, node: ast.For, content: str) -> List[PerformanceOptimization]:
        """Analyze for loop for optimization opportunities."""
        optimizations = []
        
        # Check for range(len()) pattern
        if (isinstance(node.iter, ast.Call) and 
            isinstance(node.iter.func, ast.Name) and 
            node.iter.func.id == 'range'):
            
            if (len(node.iter.args) == 1 and 
                isinstance(node.iter.args[0], ast.Call) and
                isinstance(node.iter.args[0].func, ast.Name) and
                node.iter.args[0].func.id == 'len'):
                
                optimizations.append(PerformanceOptimization(
                    optimization_type="loop",
                    severity="medium",
                    confidence=0.9,
                    description="Using range(len()) instead of direct iteration",
                    line_number=node.lineno,
                    end_line_number=getattr(node, 'end_lineno', node.lineno),
                    suggestions=[
                        "Use 'for item in iterable:' instead of 'for i in range(len(iterable)):'",
                        "Use 'for i, item in enumerate(iterable):' if you need the index",
                        "Direct iteration is more readable and slightly faster"
                    ],
                    performance_impact="medium",
                    implementation_effort="low",
                    estimated_speedup="5-10%"
                ))
        
        # Check for nested loops with potential optimization
        nested_loops = []
        for child in ast.walk(node):
            if isinstance(child, (ast.For, ast.While)) and child != node:
                nested_loops.append(child)
        
        if len(nested_loops) >= 2:
            optimizations.append(PerformanceOptimization(
                optimization_type="algorithm",
                severity="high",
                confidence=0.7,
                description="Deeply nested loops detected - potential O(n²) or worse complexity",
                line_number=node.lineno,
                suggestions=[
                    "Consider using data structures like sets or dictionaries for faster lookups",
                    "Evaluate if the algorithm can be optimized to reduce time complexity",
                    "Consider using built-in functions like map(), filter(), or list comprehensions",
                    "Profile the code to identify actual bottlenecks"
                ],
                performance_impact="high",
                implementation_effort="medium",
                estimated_speedup="10x-100x possible"
            ))
        
        # Check for inefficient operations inside loops
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                # Detect string concatenation in loops
                if (isinstance(child.func, ast.Attribute) and 
                    child.func.attr in ['append', 'extend'] and
                    isinstance(child.args[0], ast.BinOp) and
                    isinstance(child.args[0].op, ast.Add)):
                    
                    optimizations.append(PerformanceOptimization(
                        optimization_type="loop",
                        severity="medium",
                        confidence=0.8,
                        description="String concatenation inside loop",
                        line_number=child.lineno,
                        suggestions=[
                            "Collect strings in a list and use ''.join() after the loop",
                            "Use f-strings or string formatting for better performance",
                            "Consider using io.StringIO for complex string building"
                        ],
                        performance_impact="medium",
                        implementation_effort="low",
                        estimated_speedup="2x-5x"
                    ))
        
        return optimizations
    
    def _analyze_while_loop(self, node: ast.While, content: str) -> List[PerformanceOptimization]:
        """Analyze while loop for optimization opportunities."""
        optimizations = []
        
        # Check for infinite loop patterns
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            optimizations.append(PerformanceOptimization(
                optimization_type="loop",
                severity="medium",
                confidence=0.6,
                description="Infinite loop detected - ensure proper exit conditions",
                line_number=node.lineno,
                suggestions=[
                    "Verify that break statements are reachable",
                    "Consider using a for loop with a reasonable limit",
                    "Add timeout or iteration limit for safety"
                ],
                performance_impact="critical",
                implementation_effort="low"
            ))
        
        return optimizations
    
    def _analyze_list_comprehension(self, node: ast.ListComp, content: str) -> List[PerformanceOptimization]:
        """Analyze list comprehension for optimization opportunities."""
        optimizations = []
        
        # Check for nested list comprehensions
        nested_comps = []
        for child in ast.walk(node):
            if isinstance(child, (ast.ListComp, ast.DictComp, ast.SetComp)) and child != node:
                nested_comps.append(child)
        
        if nested_comps:
            optimizations.append(PerformanceOptimization(
                optimization_type="algorithm",
                severity="medium",
                confidence=0.7,
                description="Nested comprehensions can be inefficient",
                line_number=node.lineno,
                suggestions=[
                    "Consider flattening with itertools.chain()",
                    "Use generator expressions for memory efficiency",
                    "Break complex comprehensions into multiple steps for readability"
                ],
                performance_impact="medium",
                implementation_effort="medium"
            ))
        
        return optimizations
    
    def _detect_algorithm_issues(self, tree: ast.AST, content: str) -> List[PerformanceOptimization]:
        """Detect algorithmic complexity issues."""
        optimizations = []
        
        # Detect potential O(n²) patterns
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = calculate_complexity(node)
                
                if complexity.cyclomatic_complexity > 15:
                    optimizations.append(PerformanceOptimization(
                        optimization_type="algorithm",
                        severity="high",
                        confidence=0.8,
                        description=f"High complexity function ({complexity.cyclomatic_complexity}) may have performance issues",
                        line_number=node.lineno,
                        suggestions=[
                            "Break down complex function into smaller parts",
                            "Look for opportunities to reduce algorithmic complexity",
                            "Consider caching results of expensive operations",
                            "Profile the function to identify bottlenecks"
                        ],
                        performance_impact="high",
                        implementation_effort="high"
                    ))
        
        # Detect inefficient searching patterns
        optimizations.extend(self._detect_inefficient_searches(tree))
        
        return optimizations
    
    def _detect_inefficient_searches(self, tree: ast.AST) -> List[PerformanceOptimization]:
        """Detect inefficient search patterns."""
        optimizations = []
        
        for node in ast.walk(tree):
            # Detect 'in' operator with lists (should use sets)
            if (isinstance(node, ast.Compare) and 
                any(isinstance(op, ast.In) for op in node.ops)):
                
                for comparator in node.comparators:
                    if isinstance(comparator, ast.List) and len(comparator.elts) > 5:
                        optimizations.append(PerformanceOptimization(
                            optimization_type="data_structure",
                            severity="medium",
                            confidence=0.9,
                            description="Using 'in' operator with list - consider using set",
                            line_number=node.lineno,
                            suggestions=[
                                "Convert list to set for O(1) lookup instead of O(n)",
                                "Use frozenset for immutable data",
                                "Consider using dictionary for key-value mappings"
                            ],
                            performance_impact="high",
                            implementation_effort="low",
                            estimated_speedup="10x-100x for large lists"
                        ))
        
        return optimizations
    
    def _detect_data_structure_issues(self, tree: ast.AST, content: str) -> List[PerformanceOptimization]:
        """Detect data structure inefficiencies."""
        optimizations = []
        
        # Detect frequent list.append() vs list extension
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                append_calls = []
                for child in ast.walk(node):
                    if (isinstance(child, ast.Call) and
                        isinstance(child.func, ast.Attribute) and
                        child.func.attr == 'append'):
                        append_calls.append(child)
                
                if len(append_calls) > 1:
                    optimizations.append(PerformanceOptimization(
                        optimization_type="data_structure",
                        severity="low",
                        confidence=0.7,
                        description="Multiple append() calls in loop",
                        line_number=node.lineno,
                        suggestions=[
                            "Consider using list.extend() for multiple items",
                            "Use list comprehension if possible",
                            "Pre-allocate list size if known"
                        ],
                        performance_impact="low",
                        implementation_effort="low"
                    ))
        
        return optimizations
    
    def _detect_io_issues(self, tree: ast.AST, content: str) -> List[PerformanceOptimization]:
        """Detect I/O bottlenecks."""
        optimizations = []
        
        # Detect file operations in loops
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                io_calls = []
                for child in ast.walk(node):
                    if (isinstance(child, ast.Call) and
                        isinstance(child.func, ast.Name) and
                        child.func.id in ['open', 'print', 'input']):
                        io_calls.append(child)
                    elif (isinstance(child, ast.Call) and
                          isinstance(child.func, ast.Attribute) and
                          child.func.attr in ['read', 'write', 'readline']):
                        io_calls.append(child)
                
                if io_calls:
                    optimizations.append(PerformanceOptimization(
                        optimization_type="io",
                        severity="high",
                        confidence=0.9,
                        description="I/O operations inside loop",
                        line_number=node.lineno,
                        suggestions=[
                            "Batch I/O operations outside the loop",
                            "Use buffered I/O for better performance",
                            "Consider using async I/O for concurrent operations",
                            "Read/write data in chunks rather than line by line"
                        ],
                        performance_impact="critical",
                        implementation_effort="medium",
                        estimated_speedup="10x-100x"
                    ))
        
        return optimizations
    
    def _detect_computation_issues(self, tree: ast.AST, content: str) -> List[PerformanceOptimization]:
        """Detect computational inefficiencies."""
        optimizations = []
        
        # Detect repeated expensive operations
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                expensive_ops = []
                for child in ast.walk(node):
                    if (isinstance(child, ast.Call) and
                        isinstance(child.func, ast.Name) and
                        child.func.id in ['sorted', 'max', 'min', 'sum']):
                        expensive_ops.append(child)
                
                if len(expensive_ops) > 1:
                    optimizations.append(PerformanceOptimization(
                        optimization_type="computation",
                        severity="medium",
                        confidence=0.8,
                        description="Repeated expensive operations in loop",
                        line_number=node.lineno,
                        suggestions=[
                            "Move expensive operations outside the loop",
                            "Cache results of expensive computations",
                            "Use more efficient algorithms for repeated operations"
                        ],
                        performance_impact="medium",
                        implementation_effort="low",
                        estimated_speedup="2x-10x"
                    ))
        
        # Detect inefficient mathematical operations
        for node in ast.walk(tree):
            if (isinstance(node, ast.BinOp) and
                isinstance(node.op, ast.Pow) and
                isinstance(node.right, ast.Constant) and
                node.right.value == 2):
                
                optimizations.append(PerformanceOptimization(
                    optimization_type="computation",
                    severity="low",
                    confidence=0.9,
                    description="Using x**2 instead of x*x",
                    line_number=node.lineno,
                    suggestions=[
                        "Use x*x instead of x**2 for squaring",
                        "Multiplication is faster than exponentiation"
                    ],
                    performance_impact="low",
                    implementation_effort="low",
                    estimated_speedup="20-30%"
                ))
        
        return optimizations
    
    def _detect_memory_issues(self, tree: ast.AST, content: str) -> List[PerformanceOptimization]:
        """Detect memory usage issues."""
        optimizations = []
        
        # Detect large list creations
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and
                isinstance(node.func, ast.Name) and
                node.func.id == 'range' and
                len(node.args) >= 1):
                
                # Check if range is used with very large numbers
                if (isinstance(node.args[-1], ast.Constant) and
                    isinstance(node.args[-1].value, int) and
                    node.args[-1].value > 1000000):
                    
                    optimizations.append(PerformanceOptimization(
                        optimization_type="memory",
                        severity="medium",
                        confidence=0.8,
                        description="Large range() call may consume significant memory",
                        line_number=node.lineno,
                        suggestions=[
                            "Consider using generators or iterators for large ranges",
                            "Process data in chunks to reduce memory usage",
                            "Use xrange() in Python 2 or range() with step parameter"
                        ],
                        performance_impact="medium",
                        implementation_effort="low"
                    ))
        
        # Detect potential memory leaks with unclosed resources
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and
                isinstance(node.func, ast.Name) and
                node.func.id == 'open'):
                
                # Check if open() is not in a with statement
                in_with_statement = False
                for parent in ast.walk(tree):
                    if isinstance(parent, ast.With):
                        if node in list(ast.walk(parent)):
                            in_with_statement = True
                            break
                
                if not in_with_statement:
                    optimizations.append(PerformanceOptimization(
                        optimization_type="memory",
                        severity="high",
                        confidence=0.9,
                        description="File opened without context manager",
                        line_number=node.lineno,
                        suggestions=[
                            "Use 'with open()' to ensure files are properly closed",
                            "Context managers prevent resource leaks",
                            "Automatically handles exceptions and cleanup"
                        ],
                        performance_impact="medium",
                        implementation_effort="low"
                    ))
        
        return optimizations
    
    def _calculate_performance_score(self, optimizations: List[PerformanceOptimization], 
                                   file_info: Any) -> float:
        """Calculate overall performance score."""
        base_score = 100.0
        
        # Deduct points based on optimization severity
        for opt in optimizations:
            if opt.severity == "critical":
                base_score -= 20
            elif opt.severity == "high":
                base_score -= 10
            elif opt.severity == "medium":
                base_score -= 5
            elif opt.severity == "low":
                base_score -= 2
        
        # Additional deductions for high-impact issues
        high_impact_count = sum(1 for opt in optimizations if opt.performance_impact == "high")
        base_score -= high_impact_count * 5
        
        # Ensure score doesn't go below 0
        return max(0.0, base_score)
    
    def get_optimization_summary(self, file_path: str) -> Dict[str, Any]:
        """
        Get a summary of optimization opportunities.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Dictionary with optimization summary
        """
        result = self.analyze(file_path)
        
        # Group optimizations by type
        by_type = {}
        for opt in result.optimizations:
            if opt.optimization_type not in by_type:
                by_type[opt.optimization_type] = []
            by_type[opt.optimization_type].append(opt)
        
        # Calculate potential impact
        potential_speedup = []
        for opt in result.optimizations:
            if opt.estimated_speedup:
                potential_speedup.append(opt.estimated_speedup)
        
        return {
            'file_path': file_path,
            'performance_score': result.performance_score,
            'total_optimizations': result.total_optimizations,
            'by_severity': {
                'critical': len([opt for opt in result.optimizations if opt.severity == "critical"]),
                'high': len([opt for opt in result.optimizations if opt.severity == "high"]),
                'medium': len([opt for opt in result.optimizations if opt.severity == "medium"]),
                'low': len([opt for opt in result.optimizations if opt.severity == "low"])
            },
            'by_type': {opt_type: len(opts) for opt_type, opts in by_type.items()},
            'high_impact_count': result.high_impact_count,
            'potential_speedups': potential_speedup,
            'top_recommendations': [
                opt.description for opt in sorted(
                    result.optimizations, 
                    key=lambda x: (x.severity == "critical", x.performance_impact == "high", x.confidence),
                    reverse=True
                )[:5]
            ]
        }