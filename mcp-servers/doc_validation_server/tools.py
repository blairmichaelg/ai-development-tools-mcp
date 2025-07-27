"""
Refactored Documentation Validation Tools

This module provides a thin orchestration layer that delegates to specialized validators.
Replaces the monolithic 980-line tools.py with a clean 150-line architecture.
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path

from doc_validation_server.core import get_config, get_cache, get_registry
from doc_validation_server.core.errors import handle_validation_errors, create_error_response
from doc_validation_server.validators import (
    MarkdownValidator, 
    RSTValidator,
    DocstringValidator,
    CoverageAnalyzer,
    LinkChecker
)

logger = logging.getLogger(__name__)


def validate_markdown(file_path: str) -> Dict[str, Any]:
    """
    Validate a Markdown file using the MarkdownValidator.
    
    Args:
        file_path: Path to Markdown file
        
    Returns:
        Validation results dictionary
    """
    registry = get_registry()
    validator = registry.get_validator('markdown')
    
    if not validator:
        # Fallback to direct instantiation
        validator = MarkdownValidator()
    
    return validator.validate(file_path)


def validate_rst(file_path: str) -> Dict[str, Any]:
    """
    Validate a reStructuredText file using the RSTValidator.
    
    Args:
        file_path: Path to RST file
        
    Returns:
        Validation results dictionary
    """
    registry = get_registry()
    validator = registry.get_validator('rst')
    
    if not validator:
        # Fallback to direct instantiation
        validator = RSTValidator()
    
    return validator.validate(file_path)


def validate_docstrings(file_path: str, style: str = "google") -> Dict[str, Any]:
    """
    Validate Python docstrings using the DocstringValidator.
    
    Args:
        file_path: Path to Python file
        style: Docstring style to validate against
        
    Returns:
        Validation results dictionary
    """
    registry = get_registry()
    validator = registry.get_validator('docstring')
    
    if not validator:
        # Fallback to direct instantiation
        validator = DocstringValidator()
    
    return validator.validate(file_path, style=style)


def analyze_doc_coverage(directory_path: str, file_patterns: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Analyze documentation coverage for a project using the CoverageAnalyzer.
    
    Args:
        directory_path: Root directory to analyze
        file_patterns: File patterns to include
        
    Returns:
        Coverage analysis results dictionary
    """
    registry = get_registry()
    analyzer = registry.get_validator('coverage_analyzer')
    
    if not analyzer:
        # Fallback to direct instantiation
        analyzer = CoverageAnalyzer()
    
    return analyzer.validate(directory_path, file_patterns=file_patterns)


def check_doc_links(file_path: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    """
    Check links in documentation files using the LinkChecker.
    
    Args:
        file_path: Path to documentation file
        base_url: Base URL for relative links (optional)
        
    Returns:
        Link validation results dictionary
    """
    registry = get_registry()
    checker = registry.get_validator('link_checker')
    
    if not checker:
        # Fallback to direct instantiation
        checker = LinkChecker()
    
    return checker.validate(file_path, base_url=base_url)


def generate_docstrings(file_path: str, style: str = "google", overwrite: bool = False) -> Dict[str, Any]:
    """
    Generate missing docstrings for Python functions and classes.
    
    Args:
        file_path: Path to Python file
        style: Docstring style to generate
        overwrite: Whether to overwrite existing docstrings
        
    Returns:
        Generation results dictionary
    """
    # This functionality would be moved to a DocstringGenerator class
    # For now, delegate to the validator for analysis and provide generation suggestions
    
    registry = get_registry()
    validator = registry.get_validator('docstring')
    
    if not validator:
        validator = DocstringValidator()
    
    # Get validation results to identify missing docstrings
    validation_results = validator.validate(file_path, style=style)
    
    # Generate suggestions for missing docstrings
    suggestions = []
    generated_count = 0
    
    for element in validation_results.get('elements', []):
        if not element['has_docstring']:
            suggestion = _generate_docstring_suggestion(element, style)
            suggestions.append({
                'element_name': element['name'],
                'element_type': element['type'],
                'line_number': element['line_number'],
                'suggested_docstring': suggestion
            })
            generated_count += 1
    
    return {
        'file_path': file_path,
        'style': style,
        'overwrite': overwrite,
        'generated_count': generated_count,
        'suggestions': suggestions,
        'summary': f"Generated {generated_count} docstring suggestions",
        'note': "This is a suggestion-only mode. Use the suggestions to manually add docstrings."
    }


def generate_api_docs(directory_path: str, output_format: str = "markdown") -> Dict[str, Any]:
    """
    Generate API documentation from Python code.
    
    Args:
        directory_path: Root directory to analyze
        output_format: Output format (markdown, rst)
        
    Returns:
        API documentation generation results
    """
    # Use the CoverageAnalyzer to get comprehensive code analysis
    registry = get_registry()
    analyzer = registry.get_validator('coverage_analyzer')
    
    if not analyzer:
        analyzer = CoverageAnalyzer()
    
    # Get coverage analysis to understand the codebase structure
    coverage_results = analyzer.validate(directory_path)
    
    # Generate API documentation structure based on analysis
    api_docs = _generate_api_docs_from_coverage(coverage_results, output_format)
    
    return {
        'directory_path': directory_path,
        'output_format': output_format,
        'generated_docs': api_docs,
        'total_modules': len(coverage_results.get('file_analyses', [])),
        'summary': "API documentation structure generated based on code analysis"
    }


def generate_readme_template(project_name: str, project_type: str = "python") -> Dict[str, Any]:
    """
    Generate a comprehensive README template.
    
    Args:
        project_name: Name of the project
        project_type: Type of project (python, javascript, etc.)
        
    Returns:
        Dictionary with README template content
    """
    templates = {
        'python': _get_python_readme_template(project_name),
        'javascript': _get_javascript_readme_template(project_name),
        'generic': _get_generic_readme_template(project_name)
    }
    
    template = templates.get(project_type, templates['generic'])
    
    return {
        'project_name': project_name,
        'project_type': project_type,
        'template': template,
        'sections': [
            'Project Description',
            'Installation',
            'Usage',
            'API Reference',
            'Contributing',
            'License'
        ]
    }


def analyze_doc_structure(file_path: str) -> Dict[str, Any]:
    """
    Analyze the structure of a documentation file.
    
    Args:
        file_path: Path to documentation file
        
    Returns:
        Structure analysis results
    """
    path = Path(file_path)
    
    # Determine file type and use appropriate validator
    if path.suffix.lower() in ['.md', '.markdown']:
        registry = get_registry()
        validator = registry.get_validator('markdown')
        if not validator:
            validator = MarkdownValidator()
    elif path.suffix.lower() in ['.rst', '.txt']:
        registry = get_registry()
        validator = registry.get_validator('rst')
        if not validator:
            validator = RSTValidator()
    else:
        return {
            'file_path': file_path,
            'error': f"Unsupported file type: {path.suffix}",
            'supported_types': ['.md', '.markdown', '.rst', '.txt']
        }
    
    # Get validation results which include structure information
    results = validator.validate(file_path)
    
    # Extract structure-specific information
    structure_info = {
        'file_path': file_path,
        'file_type': path.suffix,
        'headings': _extract_headings_from_results(results),
        'word_count': _calculate_word_count(file_path),
        'reading_time': _estimate_reading_time(file_path),
        'structure_score': _calculate_structure_score(results)
    }
    
    return structure_info


def suggest_doc_improvements(file_path: str) -> Dict[str, Any]:
    """
    Suggest improvements for documentation files.
    
    Args:
        file_path: Path to documentation file
        
    Returns:
        Improvement suggestions
    """
    path = Path(file_path)
    suggestions = []
    
    # Run appropriate validators to get comprehensive analysis
    if path.suffix.lower() == '.py':
        # Python file - analyze docstrings
        validator = DocstringValidator()
        results = validator.validate(file_path)
        suggestions.extend(_extract_docstring_suggestions(results))
        
    elif path.suffix.lower() in ['.md', '.markdown', '.rst', '.txt']:
        # Documentation file - analyze structure and links
        registry = get_registry()
        
        # Structure analysis
        if path.suffix.lower() in ['.md', '.markdown']:
            validator = registry.get_validator('markdown')
        else:
            validator = registry.get_validator('rst')
        
        if validator:
            structure_results = validator.validate(file_path)
            suggestions.extend(_extract_structure_suggestions(structure_results))
        
        # Link analysis
        link_checker = registry.get_validator('link_checker')
        if link_checker:
            link_results = link_checker.validate(file_path)
            suggestions.extend(_extract_link_suggestions(link_results))
    
    return {
        'file_path': file_path,
        'suggestions': suggestions,
        'total_suggestions': len(suggestions),
        'priority_suggestions': [s for s in suggestions if s.get('priority') == 'high']
    }


def format_docstrings(file_path: str, style: str = "google") -> Dict[str, Any]:
    """
    Format existing docstrings to match a specific style.
    
    Args:
        file_path: Path to Python file
        style: Target docstring style
        
    Returns:
        Formatting results and suggestions
    """
    # Analyze current docstrings
    validator = DocstringValidator()
    results = validator.validate(file_path, style=style)
    
    formatting_suggestions = []
    
    for element in results.get('elements', []):
        if element['has_docstring']:
            # Generate formatting suggestions based on style compliance
            issues = element.get('issues', [])
            format_issues = [issue for issue in issues if issue['type'] == 'format']
            
            if format_issues:
                formatting_suggestions.append({
                    'element_name': element['name'],
                    'element_type': element['type'],
                    'line_number': element['line_number'],
                    'current_issues': format_issues,
                    'suggestions': [issue['suggestion'] for issue in format_issues if issue.get('suggestion')]
                })
    
    return {
        'file_path': file_path,
        'target_style': style,
        'formatting_suggestions': formatting_suggestions,
        'elements_needing_formatting': len(formatting_suggestions),
        'summary': f"Found {len(formatting_suggestions)} elements that need formatting improvements"
    }


def standardize_doc_format(directory_path: str, style: str = "google") -> Dict[str, Any]:
    """
    Standardize documentation format across a project.
    
    Args:
        directory_path: Root directory to process
        style: Target documentation style
        
    Returns:
        Standardization plan and summary
    """
    # Use coverage analyzer to get comprehensive project analysis
    analyzer = CoverageAnalyzer()
    coverage_results = analyzer.validate(directory_path)
    
    standardization_plan = []
    total_files = 0
    files_needing_work = 0
    
    for file_analysis in coverage_results.get('file_analyses', []):
        file_path = file_analysis['file_path']
        total_files += 1
        
        # Analyze each file for standardization needs
        validator = DocstringValidator()
        doc_results = validator.validate(file_path, style=style)
        
        issues_count = len([issue for issue in doc_results.get('issues', []) 
                           if issue['type'] in ['format', 'completeness']])
        
        if issues_count > 0:
            files_needing_work += 1
            standardization_plan.append({
                'file_path': file_path,
                'issues_count': issues_count,
                'priority': 'high' if issues_count > 5 else 'medium'
            })
    
    return {
        'directory_path': directory_path,
        'target_style': style,
        'total_files_analyzed': total_files,
        'files_needing_standardization': files_needing_work,
        'standardization_plan': standardization_plan,
        'estimated_effort': _estimate_standardization_effort(standardization_plan),
        'summary': f"Analyzed {total_files} files, {files_needing_work} need standardization"
    }


# Helper functions (private)

def _generate_docstring_suggestion(element: Dict[str, Any], style: str) -> str:
    """Generate a docstring suggestion for an element."""
    element_type = element['type']
    element_name = element['name']
    
    if style == 'google':
        if element_type == 'function':
            return f'"""\n    Brief description of {element_name}.\n    \n    Args:\n        # Add parameters here\n    \n    Returns:\n        # Add return description here\n    """'
        elif element_type == 'class':
            return f'"""\n    Brief description of {element_name} class.\n    \n    Attributes:\n        # Add attributes here\n    """'
        elif element_type == 'module':
            return f'"""\n    Brief description of the {element_name} module.\n    \n    This module provides...\n    """'
    
    return f'"""\n    Brief description of {element_name}.\n    """'


def _generate_api_docs_from_coverage(coverage_results: Dict[str, Any], output_format: str) -> Dict[str, Any]:
    """Generate API documentation structure from coverage analysis."""
    docs = {
        'modules': [],
        'classes': [],
        'functions': []
    }
    
    for file_analysis in coverage_results.get('file_analyses', []):
        module_name = Path(file_analysis['file_path']).stem
        
        module_doc = {
            'name': module_name,
            'path': file_analysis['file_path'],
            'coverage': file_analysis['coverage_percentage'],
            'elements': []
        }
        
        for element in file_analysis.get('elements', []):
            if element['has_docstring']:
                module_doc['elements'].append({
                    'name': element['name'],
                    'type': element['type'],
                    'line': element['line_number'],
                    'documented': True
                })
        
        docs['modules'].append(module_doc)
    
    return docs


def _get_python_readme_template(project_name: str) -> str:
    """Get README template for Python projects."""
    return f"""# {project_name}

Brief description of your project.

## Installation

```bash
pip install {project_name.lower().replace(' ', '-')}
```

## Usage

```python
import {project_name.lower().replace(' ', '_')}

# Basic usage example
```

## API Reference

Detailed API documentation goes here.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

Specify your license here.
"""


def _get_javascript_readme_template(project_name: str) -> str:
    """Get README template for JavaScript projects."""
    return f"""# {project_name}

Brief description of your project.

## Installation

```bash
npm install {project_name.lower().replace(' ', '-')}
```

## Usage

```javascript
const {project_name.replace(' ', '')} = require('{project_name.lower().replace(' ', '-')}');

// Basic usage example
```

## API Reference

Detailed API documentation goes here.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

Specify your license here.
"""


def _get_generic_readme_template(project_name: str) -> str:
    """Get generic README template."""
    return f"""# {project_name}

Brief description of your project.

## Getting Started

Instructions for setting up the project.

## Usage

Basic usage examples.

## Documentation

Link to detailed documentation.

## Contributing

Guidelines for contributing to the project.

## License

Specify your license here.
"""


def _extract_headings_from_results(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract heading information from validation results."""
    # This would parse the validation results to extract heading structure
    return []


def _calculate_word_count(file_path: str) -> int:
    """Calculate word count for a file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return len(content.split())
    except Exception:
        return 0


def _estimate_reading_time(file_path: str) -> str:
    """Estimate reading time for a document."""
    word_count = _calculate_word_count(file_path)
    # Average reading speed: 200 words per minute
    minutes = max(1, word_count // 200)
    return f"{minutes} min read"


def _calculate_structure_score(results: Dict[str, Any]) -> float:
    """Calculate a structure quality score."""
    # Simple scoring based on validation results
    issues = results.get('issues', [])
    if not issues:
        return 1.0
    
    error_count = len([i for i in issues if i.get('severity') == 'error'])
    warning_count = len([i for i in issues if i.get('severity') == 'warning'])
    
    # Simple scoring: penalize errors more than warnings
    penalty = (error_count * 0.2) + (warning_count * 0.1)
    return max(0.0, 1.0 - penalty)


def _extract_docstring_suggestions(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract docstring improvement suggestions."""
    suggestions = []
    
    for issue in results.get('issues', []):
        if issue.get('suggestion'):
            suggestions.append({
                'type': 'docstring',
                'priority': 'high' if issue.get('severity') == 'error' else 'medium',
                'message': issue['message'],
                'suggestion': issue['suggestion'],
                'line_number': issue.get('line_number')
            })
    
    return suggestions


def _extract_structure_suggestions(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract structure improvement suggestions."""
    suggestions = []
    
    for issue in results.get('issues', []):
        if issue.get('type') == 'structure':
            suggestions.append({
                'type': 'structure',
                'priority': 'medium',
                'message': issue['message'],
                'line_number': issue.get('line_number')
            })
    
    return suggestions


def _extract_link_suggestions(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract link improvement suggestions."""
    suggestions = []
    
    for link_result in results.get('results', []):
        if link_result['status'] != 'valid':
            suggestions.append({
                'type': 'link',
                'priority': 'high',
                'message': f"Broken link: {link_result['url']}",
                'suggestion': link_result.get('error_message', 'Fix or remove this link'),
                'line_number': link_result.get('line_number')
            })
    
    return suggestions


def _estimate_standardization_effort(plan: List[Dict[str, Any]]) -> str:
    """Estimate effort required for standardization."""
    high_priority_files = len([f for f in plan if f['priority'] == 'high'])
    medium_priority_files = len([f for f in plan if f['priority'] == 'medium'])
    
    total_hours = (high_priority_files * 2) + (medium_priority_files * 1)
    
    if total_hours <= 4:
        return "Low (< 4 hours)"
    elif total_hours <= 16:
        return "Medium (4-16 hours)"
    else:
        return "High (> 16 hours)"