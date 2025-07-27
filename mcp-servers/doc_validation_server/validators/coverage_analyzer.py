"""
Documentation coverage analyzer for Python projects.

Analyzes documentation coverage across Python files and provides
detailed metrics and reports.
"""

import ast
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

from ..core import get_config, get_cache
from ..core.errors import ValidationError, ParsingError, handle_validation_errors
from .base_validator import BaseValidator

logger = logging.getLogger(__name__)


@dataclass
class ElementInfo:
    """Information about a documentable code element."""
    name: str
    element_type: str  # module, class, function, method
    file_path: str
    line_number: int
    has_docstring: bool
    docstring_length: int = 0
    docstring_quality: float = 0.0  # 0.0 to 1.0
    complexity_score: float = 0.0  # Estimated complexity
    is_public: bool = True  # Not starting with underscore
    parent_class: Optional[str] = None


@dataclass  
class FileAnalysis:
    """Analysis results for a single file."""
    file_path: str
    total_elements: int = 0
    documented_elements: int = 0
    coverage_percentage: float = 0.0
    elements: List[ElementInfo] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProjectCoverage:
    """Overall project coverage statistics."""
    total_files: int = 0
    analyzed_files: int = 0
    total_elements: int = 0
    documented_elements: int = 0
    overall_coverage: float = 0.0
    coverage_by_type: Dict[str, Dict[str, int]] = field(default_factory=dict)
    file_analyses: List[FileAnalysis] = field(default_factory=list)
    top_undocumented: List[ElementInfo] = field(default_factory=list)
    quality_distribution: Dict[str, int] = field(default_factory=dict)


class CoverageAnalyzer(BaseValidator):
    """
    Analyzer for documentation coverage across Python projects.
    
    Provides detailed metrics on documentation coverage including:
    - Overall project coverage percentage
    - Coverage by element type (module, class, function, method)
    - File-by-file analysis
    - Quality scoring
    - Identification of improvement opportunities
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        self.cache = get_cache()
        
        # Configuration
        self.coverage_threshold = self.config.get('coverage_threshold', 80)
        self.min_docstring_length = self.config.get('min_docstring_length', 10)
        self.include_private = self.config.get('include_private', False)
        self.max_concurrent_files = self.config.get('max_concurrent_files', 10)
    
    @property
    def name(self) -> str:
        return "coverage_analyzer"
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.py']
    
    def check_dependencies(self) -> List[str]:
        """Check if required dependencies are available."""
        missing = []
        
        try:
            import ast
        except ImportError:
            missing.append('ast')
        
        try:
            from concurrent.futures import ThreadPoolExecutor
        except ImportError:
            missing.append('concurrent.futures')
        
        return missing
    
    @handle_validation_errors
    def validate(self, directory_path: str, file_patterns: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
        """
        Analyze documentation coverage for a project directory.
        
        Args:
            directory_path: Root directory to analyze
            file_patterns: List of file patterns to include (default: ['*.py'])
            **kwargs: Additional analysis parameters
            
        Returns:
            Dictionary with coverage analysis results
        """
        # Use cache for project-level analysis
        def compute_coverage():
            return self._analyze_project_coverage(directory_path, file_patterns, **kwargs)
        
        cache_params = {
            'file_patterns': file_patterns or ['*.py'],
            **kwargs
        }
        
        return self.cache.get_or_compute(
            file_path=directory_path,
            validator_name=f"{self.name}_project",
            compute_func=compute_coverage,
            extra_params=cache_params
        )
    
    def analyze_file(self, file_path: str, **kwargs) -> FileAnalysis:
        """
        Analyze documentation coverage for a single file.
        
        Args:
            file_path: Path to Python file
            **kwargs: Additional analysis parameters
            
        Returns:
            FileAnalysis object with results
        """
        def compute_file_analysis():
            return self._analyze_single_file(file_path, **kwargs)
        
        return self.cache.get_or_compute(
            file_path=file_path,
            validator_name=f"{self.name}_file",
            compute_func=compute_file_analysis,
            extra_params=kwargs
        )
    
    def _analyze_project_coverage(self, directory_path: str, 
                                file_patterns: Optional[List[str]] = None, 
                                **kwargs) -> Dict[str, Any]:
        """Analyze coverage for entire project."""
        directory = Path(directory_path)
        
        if not directory.exists():
            raise ValidationError(f"Directory not found: {directory_path}")
        
        if not directory.is_dir():
            raise ValidationError(f"Path is not a directory: {directory_path}")
        
        # Find Python files with limit to prevent hanging
        patterns = file_patterns or ['*.py']
        python_files = []
        max_files = kwargs.get('max_files', 50)  # Limit to prevent hanging
        
        for pattern in patterns:
            files_found = list(directory.rglob(pattern))
            python_files.extend(files_found[:max_files - len(python_files)])
            if len(python_files) >= max_files:
                logger.warning(f"Limiting analysis to {max_files} files to prevent timeout")
                break
        
        if not python_files:
            logger.warning(f"No Python files found in {directory_path}")
            return self._create_empty_results(directory_path)
        
        logger.info(f"Analyzing {len(python_files)} Python files in {directory_path} (limited to {max_files})")
        
        # Analyze files concurrently
        file_analyses = []
        failed_files = []
        
        with ThreadPoolExecutor(max_workers=self.max_concurrent_files) as executor:
            # Submit analysis tasks
            future_to_file = {
                executor.submit(self._analyze_single_file, str(file_path), **kwargs): file_path
                for file_path in python_files
            }
            
            # Collect results
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    analysis = future.result()
                    file_analyses.append(analysis)
                except Exception as e:
                    logger.error(f"Failed to analyze {file_path}: {e}")
                    failed_files.append(str(file_path))
        
        # Create project-level summary
        project_coverage = self._calculate_project_coverage(file_analyses, failed_files)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(project_coverage)
        
        return {
            'directory_path': str(directory),
            'analysis_timestamp': self._get_timestamp(),
            'project_coverage': self._coverage_to_dict(project_coverage),
            'recommendations': recommendations,
            'file_analyses': [self._file_analysis_to_dict(fa) for fa in file_analyses],
            'failed_files': failed_files,
            'summary': {
                'total_files_found': len(python_files),
                'successfully_analyzed': len(file_analyses),
                'failed_analyses': len(failed_files),
                'overall_coverage': project_coverage.overall_coverage,
                'meets_threshold': project_coverage.overall_coverage >= self.coverage_threshold
            }
        }
    
    def _analyze_single_file(self, file_path: str, **kwargs) -> FileAnalysis:
        """Analyze a single Python file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
        except SyntaxError as e:
            raise ParsingError(f"Python syntax error: {e}", file_path=file_path, parser_type='ast')
        except Exception as e:
            raise ParsingError(f"Error parsing Python file: {e}", file_path=file_path, parser_type='ast')
        
        analysis = FileAnalysis(file_path=file_path)
        
        # Analyze module docstring
        module_docstring = ast.get_docstring(tree)
        module_element = ElementInfo(
            name=Path(file_path).stem,
            element_type='module',
            file_path=file_path,
            line_number=1,
            has_docstring=bool(module_docstring),
            docstring_length=len(module_docstring) if module_docstring else 0,
            docstring_quality=self._assess_docstring_quality(module_docstring) if module_docstring else 0.0
        )
        analysis.elements.append(module_element)
        analysis.total_elements += 1
        if module_element.has_docstring:
            analysis.documented_elements += 1
        
        # Analyze all classes and functions
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                element = self._analyze_class(node, file_path)
                if self._should_include_element(element):
                    analysis.elements.append(element)
                    analysis.total_elements += 1
                    if element.has_docstring:
                        analysis.documented_elements += 1
                
                # Analyze methods within class
                for method_node in node.body:
                    if isinstance(method_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        method_element = self._analyze_function(method_node, file_path, parent_class=node.name)
                        if self._should_include_element(method_element):
                            analysis.elements.append(method_element)
                            analysis.total_elements += 1
                            if method_element.has_docstring:
                                analysis.documented_elements += 1
            
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Only analyze top-level functions (not methods within classes)
                if not any(isinstance(parent, ast.ClassDef) for parent in ast.walk(tree) 
                          if hasattr(parent, 'body') and node in getattr(parent, 'body', [])):
                    element = self._analyze_function(node, file_path)
                    if self._should_include_element(element):
                        analysis.elements.append(element)
                        analysis.total_elements += 1
                        if element.has_docstring:
                            analysis.documented_elements += 1
        
        # Calculate coverage percentage
        if analysis.total_elements > 0:
            analysis.coverage_percentage = (analysis.documented_elements / analysis.total_elements) * 100
        
        # Calculate metrics
        analysis.metrics = self._calculate_file_metrics(analysis)
        
        return analysis
    
    def _analyze_class(self, node: ast.ClassDef, file_path: str) -> ElementInfo:
        """Analyze a class definition."""
        docstring = ast.get_docstring(node)
        
        return ElementInfo(
            name=node.name,
            element_type='class',
            file_path=file_path,
            line_number=node.lineno,
            has_docstring=bool(docstring),
            docstring_length=len(docstring) if docstring else 0,
            docstring_quality=self._assess_docstring_quality(docstring) if docstring else 0.0,
            complexity_score=self._estimate_class_complexity(node),
            is_public=not node.name.startswith('_')
        )
    
    def _analyze_function(self, node: ast.FunctionDef, file_path: str, 
                         parent_class: Optional[str] = None) -> ElementInfo:
        """Analyze a function or method definition."""
        docstring = ast.get_docstring(node)
        element_type = 'method' if parent_class else 'function'
        
        return ElementInfo(
            name=node.name,
            element_type=element_type,
            file_path=file_path,
            line_number=node.lineno,
            has_docstring=bool(docstring),
            docstring_length=len(docstring) if docstring else 0,
            docstring_quality=self._assess_docstring_quality(docstring) if docstring else 0.0,
            complexity_score=self._estimate_function_complexity(node),
            is_public=not node.name.startswith('_'),
            parent_class=parent_class
        )
    
    def _assess_docstring_quality(self, docstring: str) -> float:
        """Assess the quality of a docstring (0.0 to 1.0)."""
        if not docstring:
            return 0.0
        
        score = 0.0
        max_score = 5.0
        
        # Length check
        if len(docstring.strip()) >= self.min_docstring_length:
            score += 1.0
        else:
            score += len(docstring.strip()) / self.min_docstring_length
        
        # Multi-line check
        if '\n' in docstring.strip():
            score += 1.0
        
        # Has parameters section (basic heuristic)
        if any(keyword in docstring.lower() for keyword in ['args:', 'parameters:', 'param ']):
            score += 1.0
        
        # Has returns section
        if any(keyword in docstring.lower() for keyword in ['returns:', 'return ']):
            score += 1.0
        
        # Has examples
        if any(keyword in docstring.lower() for keyword in ['example:', 'examples:', '>>>']):
            score += 1.0
        
        return min(score / max_score, 1.0)
    
    def _estimate_class_complexity(self, node: ast.ClassDef) -> float:
        """Estimate complexity of a class."""
        # Simple heuristic based on number of methods and inheritance
        method_count = len([n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))])
        base_count = len(node.bases)
        
        complexity = method_count * 0.5 + base_count * 0.3
        return min(complexity / 10.0, 1.0)  # Normalize to 0-1
    
    def _estimate_function_complexity(self, node: ast.FunctionDef) -> float:
        """Estimate complexity of a function."""
        # Simple cyclomatic complexity estimation
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.Try, ast.With)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
        
        return min(complexity / 15.0, 1.0)  # Normalize to 0-1
    
    def _should_include_element(self, element: ElementInfo) -> bool:
        """Check if element should be included in analysis."""
        # Skip private elements unless configured to include them
        if not element.is_public and not self.include_private:
            return False
        
        # Skip certain special methods by default
        if element.element_type == 'method' and element.name in ['__init__', '__str__', '__repr__']:
            return True  # These are important to document
        
        return True
    
    def _calculate_project_coverage(self, file_analyses: List[FileAnalysis], 
                                  failed_files: List[str]) -> ProjectCoverage:
        """Calculate overall project coverage statistics."""
        coverage = ProjectCoverage()
        
        coverage.total_files = len(file_analyses) + len(failed_files)
        coverage.analyzed_files = len(file_analyses)
        
        # Aggregate statistics
        all_elements = []
        for analysis in file_analyses:
            coverage.total_elements += analysis.total_elements
            coverage.documented_elements += analysis.documented_elements
            all_elements.extend(analysis.elements)
        
        # Calculate overall coverage
        if coverage.total_elements > 0:
            coverage.overall_coverage = (coverage.documented_elements / coverage.total_elements) * 100
        
        # Coverage by element type
        coverage.coverage_by_type = self._calculate_coverage_by_type(all_elements)
        
        # Store file analyses
        coverage.file_analyses = file_analyses
        
        # Find top undocumented elements (high complexity, no docs)
        undocumented = [e for e in all_elements if not e.has_docstring and e.is_public]
        coverage.top_undocumented = sorted(undocumented, 
                                         key=lambda x: x.complexity_score, 
                                         reverse=True)[:10]
        
        # Quality distribution
        quality_ranges = {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0}
        documented_elements = [e for e in all_elements if e.has_docstring]
        
        for element in documented_elements:
            if element.docstring_quality >= 0.8:
                quality_ranges['excellent'] += 1
            elif element.docstring_quality >= 0.6:
                quality_ranges['good'] += 1
            elif element.docstring_quality >= 0.4:
                quality_ranges['fair'] += 1
            else:
                quality_ranges['poor'] += 1
        
        coverage.quality_distribution = quality_ranges
        
        return coverage
    
    def _calculate_coverage_by_type(self, elements: List[ElementInfo]) -> Dict[str, Dict[str, int]]:
        """Calculate coverage statistics by element type."""
        by_type = {}
        
        for element in elements:
            if element.element_type not in by_type:
                by_type[element.element_type] = {'total': 0, 'documented': 0, 'coverage': 0.0}
            
            by_type[element.element_type]['total'] += 1
            if element.has_docstring:
                by_type[element.element_type]['documented'] += 1
        
        # Calculate coverage percentages
        for type_stats in by_type.values():
            if type_stats['total'] > 0:
                type_stats['coverage'] = (type_stats['documented'] / type_stats['total']) * 100
        
        return by_type
    
    def _calculate_file_metrics(self, analysis: FileAnalysis) -> Dict[str, Any]:
        """Calculate additional metrics for file analysis."""
        metrics = {
            'avg_docstring_length': 0.0,
            'avg_quality_score': 0.0,
            'high_complexity_undocumented': 0,
            'private_elements_count': 0,
            'coverage_by_type': {}
        }
        
        documented_elements = [e for e in analysis.elements if e.has_docstring]
        
        if documented_elements:
            metrics['avg_docstring_length'] = sum(e.docstring_length for e in documented_elements) / len(documented_elements)
            metrics['avg_quality_score'] = sum(e.docstring_quality for e in documented_elements) / len(documented_elements)
        
        # High complexity undocumented elements
        metrics['high_complexity_undocumented'] = len([
            e for e in analysis.elements 
            if not e.has_docstring and e.complexity_score > 0.5
        ])
        
        # Private elements count
        metrics['private_elements_count'] = len([e for e in analysis.elements if not e.is_public])
        
        # Coverage by type for this file
        metrics['coverage_by_type'] = self._calculate_coverage_by_type(analysis.elements)
        
        return metrics
    
    def _generate_recommendations(self, coverage: ProjectCoverage) -> List[Dict[str, Any]]:
        """Generate improvement recommendations."""
        recommendations = []
        
        # Overall coverage recommendation
        if coverage.overall_coverage < self.coverage_threshold:
            recommendations.append({
                'type': 'coverage',
                'priority': 'high',
                'title': 'Improve Overall Documentation Coverage',
                'description': f'Project coverage is {coverage.overall_coverage:.1f}%, below the {self.coverage_threshold}% threshold',
                'suggestion': f'Add documentation to {coverage.total_elements - coverage.documented_elements} undocumented elements',
                'effort_estimate': 'medium'
            })
        
        # Type-specific recommendations
        for element_type, stats in coverage.coverage_by_type.items():
            if stats['coverage'] < 70:  # Below 70% for any type
                recommendations.append({
                    'type': 'type_coverage',
                    'priority': 'medium',
                    'title': f'Improve {element_type.title()} Documentation',
                    'description': f'{element_type.title()} coverage is {stats["coverage"]:.1f}%',
                    'suggestion': f'Focus on documenting {stats["total"] - stats["documented"]} {element_type}s',
                    'effort_estimate': 'low' if stats['total'] < 10 else 'medium'
                })
        
        # High-priority undocumented elements
        if coverage.top_undocumented:
            top_element = coverage.top_undocumented[0]
            recommendations.append({
                'type': 'priority_element',
                'priority': 'high',
                'title': 'Document High-Complexity Elements',
                'description': f'Complex {top_element.element_type} "{top_element.name}" lacks documentation',
                'suggestion': f'Start with {top_element.name} in {Path(top_element.file_path).name}',
                'effort_estimate': 'low',
                'file_path': top_element.file_path,
                'line_number': top_element.line_number
            })
        
        # Quality improvement
        poor_quality_count = coverage.quality_distribution.get('poor', 0)
        if poor_quality_count > 0:
            recommendations.append({
                'type': 'quality',
                'priority': 'medium',
                'title': 'Improve Documentation Quality',
                'description': f'{poor_quality_count} elements have poor quality documentation',
                'suggestion': 'Add examples, parameter descriptions, and return value documentation',
                'effort_estimate': 'medium'
            })
        
        return recommendations
    
    def _coverage_to_dict(self, coverage: ProjectCoverage) -> Dict[str, Any]:
        """Convert ProjectCoverage to dictionary."""
        return {
            'total_files': coverage.total_files,
            'analyzed_files': coverage.analyzed_files,
            'total_elements': coverage.total_elements,
            'documented_elements': coverage.documented_elements,
            'overall_coverage': coverage.overall_coverage,
            'coverage_by_type': coverage.coverage_by_type,
            'top_undocumented': [self._element_to_dict(e) for e in coverage.top_undocumented],
            'quality_distribution': coverage.quality_distribution
        }
    
    def _file_analysis_to_dict(self, analysis: FileAnalysis) -> Dict[str, Any]:
        """Convert FileAnalysis to dictionary."""
        return {
            'file_path': analysis.file_path,
            'total_elements': analysis.total_elements,
            'documented_elements': analysis.documented_elements,
            'coverage_percentage': analysis.coverage_percentage,
            'elements': [self._element_to_dict(e) for e in analysis.elements],
            'issues': analysis.issues,
            'metrics': analysis.metrics
        }
    
    def _element_to_dict(self, element: ElementInfo) -> Dict[str, Any]:
        """Convert ElementInfo to dictionary."""
        return {
            'name': element.name,
            'element_type': element.element_type,
            'file_path': element.file_path,
            'line_number': element.line_number,
            'has_docstring': element.has_docstring,
            'docstring_length': element.docstring_length,
            'docstring_quality': element.docstring_quality,
            'complexity_score': element.complexity_score,
            'is_public': element.is_public,
            'parent_class': element.parent_class
        }
    
    def _create_empty_results(self, directory_path: str) -> Dict[str, Any]:
        """Create empty results structure."""
        return {
            'directory_path': directory_path,
            'analysis_timestamp': self._get_timestamp(),
            'project_coverage': self._coverage_to_dict(ProjectCoverage()),
            'recommendations': [],
            'file_analyses': [],
            'failed_files': [],
            'summary': {
                'total_files_found': 0,
                'successfully_analyzed': 0,
                'failed_analyses': 0,
                'overall_coverage': 0.0,
                'meets_threshold': False
            }
        }
    
    def _get_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime
        return datetime.now().isoformat()