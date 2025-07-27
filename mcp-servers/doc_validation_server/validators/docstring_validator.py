"""
Docstring validator for Python files.

Validates docstring presence, format, and completeness according to
various style guides (Google, NumPy, Sphinx).
"""

import ast
import re
import logging
from typing import Dict, List, Any, Optional, Tuple, Set
from pathlib import Path
from dataclasses import dataclass

from ..core import get_config, get_cache
from ..core.errors import ValidationError, ParsingError, handle_validation_errors
from .base_validator import BaseValidator

logger = logging.getLogger(__name__)


@dataclass
class DocstringIssue:
    """Represents a docstring validation issue."""
    type: str
    severity: str  # error, warning, info
    message: str
    line_number: Optional[int] = None
    element_name: Optional[str] = None
    suggestion: Optional[str] = None


@dataclass
class Completeness:
    """Docstring completeness metrics."""
    score: float  # 0.0 to 1.0
    has_description: bool = False
    has_args_section: bool = False
    has_returns_section: bool = False
    has_raises_section: bool = False
    has_examples: bool = False
    missing_args: List[str] = None
    missing_sections: List[str] = None
    
    def __post_init__(self):
        if self.missing_args is None:
            self.missing_args = []
        if self.missing_sections is None:
            self.missing_sections = []


class DocstringStyleParser:
    """Base class for docstring style parsers."""
    
    def __init__(self, style: str):
        self.style = style
        self.config = get_config()
    
    def parse_docstring(self, docstring: str) -> Dict[str, Any]:
        """Parse docstring and extract sections."""
        return {
            'description': '',
            'args': {},
            'returns': None,
            'raises': {},
            'examples': [],
            'sections': []
        }
    
    def validate_format(self, docstring: str) -> List[DocstringIssue]:
        """Validate docstring format."""
        return []


class GoogleStyleParser(DocstringStyleParser):
    """Parser for Google-style docstrings."""
    
    def __init__(self):
        super().__init__('google')
        
        # Section patterns for Google style
        self.section_patterns = {
            'args': re.compile(r'^Args?:\s*$', re.MULTILINE | re.IGNORECASE),
            'arguments': re.compile(r'^Arguments?:\s*$', re.MULTILINE | re.IGNORECASE),
            'parameters': re.compile(r'^Parameters?:\s*$', re.MULTILINE | re.IGNORECASE),
            'returns': re.compile(r'^Returns?:\s*$', re.MULTILINE | re.IGNORECASE),
            'yields': re.compile(r'^Yields?:\s*$', re.MULTILINE | re.IGNORECASE),
            'raises': re.compile(r'^Raises?:\s*$', re.MULTILINE | re.IGNORECASE),
            'examples': re.compile(r'^Examples?:\s*$', re.MULTILINE | re.IGNORECASE),
            'note': re.compile(r'^Note:\s*$', re.MULTILINE | re.IGNORECASE),
            'todo': re.compile(r'^Todo:\s*$', re.MULTILINE | re.IGNORECASE)
        }
        
        # Argument pattern: "    arg_name (type): description"
        self.arg_pattern = re.compile(r'^\s+(\w+)\s*(?:\(([^)]+)\))?\s*:\s*(.+)', re.MULTILINE)
    
    def parse_docstring(self, docstring: str) -> Dict[str, Any]:
        """Parse Google-style docstring."""
        if not docstring:
            return super().parse_docstring(docstring)
        
        lines = docstring.strip().split('\n')
        sections = {'description': '', 'args': {}, 'returns': None, 'raises': {}, 'examples': [], 'sections': []}
        
        current_section = 'description'
        current_content = []
        
        i = 0
        while i < len(lines):
            line = lines[i].rstrip()
            
            # Check for section headers
            section_found = None
            for section_name, pattern in self.section_patterns.items():
                if pattern.match(line):
                    section_found = section_name
                    break
            
            if section_found:
                # Save previous section content
                if current_section == 'description':
                    sections['description'] = '\n'.join(current_content).strip()
                elif current_section in ['args', 'arguments', 'parameters']:
                    sections['args'] = self._parse_args_section('\n'.join(current_content))
                elif current_section == 'returns':
                    sections['returns'] = '\n'.join(current_content).strip()
                elif current_section == 'raises':
                    sections['raises'] = self._parse_raises_section('\n'.join(current_content))
                elif current_section == 'examples':
                    sections['examples'] = self._parse_examples_section('\n'.join(current_content))
                
                # Start new section
                current_section = section_found
                sections['sections'].append(section_found)
                current_content = []
            else:
                current_content.append(line)
            
            i += 1
        
        # Handle final section
        if current_section == 'description':
            sections['description'] = '\n'.join(current_content).strip()
        elif current_section in ['args', 'arguments', 'parameters']:
            sections['args'] = self._parse_args_section('\n'.join(current_content))
        elif current_section == 'returns':
            sections['returns'] = '\n'.join(current_content).strip()
        elif current_section == 'raises':
            sections['raises'] = self._parse_raises_section('\n'.join(current_content))
        elif current_section == 'examples':
            sections['examples'] = self._parse_examples_section('\n'.join(current_content))
        
        return sections
    
    def _parse_args_section(self, content: str) -> Dict[str, Dict[str, str]]:
        """Parse arguments section."""
        args = {}
        
        for match in self.arg_pattern.finditer(content):
            arg_name = match.group(1)
            arg_type = match.group(2) or ''
            arg_desc = match.group(3) or ''
            
            args[arg_name] = {
                'type': arg_type.strip(),
                'description': arg_desc.strip()
            }
        
        return args
    
    def _parse_raises_section(self, content: str) -> Dict[str, str]:
        """Parse raises section."""
        raises = {}
        
        # Pattern for "    ExceptionType: description"
        exception_pattern = re.compile(r'^\s+(\w+(?:\.\w+)*)\s*:\s*(.+)', re.MULTILINE)
        
        for match in exception_pattern.finditer(content):
            exception_type = match.group(1)
            description = match.group(2)
            raises[exception_type] = description.strip()
        
        return raises
    
    def _parse_examples_section(self, content: str) -> List[str]:
        """Parse examples section."""
        if not content.strip():
            return []
        
        # Split by empty lines to separate examples
        examples = []
        current_example = []
        
        for line in content.split('\n'):
            if line.strip() == '' and current_example:
                examples.append('\n'.join(current_example))
                current_example = []
            else:
                current_example.append(line)
        
        if current_example:
            examples.append('\n'.join(current_example))
        
        return [ex.strip() for ex in examples if ex.strip()]
    
    def validate_format(self, docstring: str) -> List[DocstringIssue]:
        """Validate Google-style docstring format."""
        issues = []
        
        if not docstring:
            return issues
        
        lines = docstring.split('\n')
        
        # Check for proper section formatting
        for i, line in enumerate(lines):
            for section_name, pattern in self.section_patterns.items():
                if pattern.match(line):
                    # Check if section header is properly formatted
                    if not line.strip().endswith(':'):
                        issues.append(DocstringIssue(
                            type='format',
                            severity='warning',
                            message=f"Section header '{section_name}' should end with colon",
                            line_number=i + 1
                        ))
                    
                    # Check indentation of following lines
                    if i + 1 < len(lines) and lines[i + 1].strip():
                        if not lines[i + 1].startswith('    '):
                            issues.append(DocstringIssue(
                                type='format',
                                severity='warning',
                                message=f"Content under '{section_name}' section should be indented",
                                line_number=i + 2
                            ))
        
        return issues


class NumpyStyleParser(DocstringStyleParser):
    """Parser for NumPy-style docstrings."""
    
    def __init__(self):
        super().__init__('numpy')
        
        # Section patterns for NumPy style (underlined headers)
        self.section_patterns = {
            'parameters': re.compile(r'^Parameters\s*\n-+\s*$', re.MULTILINE),
            'returns': re.compile(r'^Returns\s*\n-+\s*$', re.MULTILINE),
            'yields': re.compile(r'^Yields\s*\n-+\s*$', re.MULTILINE),
            'raises': re.compile(r'^Raises\s*\n-+\s*$', re.MULTILINE),
            'examples': re.compile(r'^Examples\s*\n-+\s*$', re.MULTILINE),
            'notes': re.compile(r'^Notes\s*\n-+\s*$', re.MULTILINE)
        }
    
    def parse_docstring(self, docstring: str) -> Dict[str, Any]:
        """Parse NumPy-style docstring."""
        # Simplified implementation - would need more complex parsing
        return super().parse_docstring(docstring)


class SphinxStyleParser(DocstringStyleParser):
    """Parser for Sphinx-style docstrings."""
    
    def __init__(self):
        super().__init__('sphinx')
        
        # Sphinx field patterns
        self.field_patterns = {
            'param': re.compile(r':param\s+(\w+)\s*:\s*(.+)', re.MULTILINE),
            'type': re.compile(r':type\s+(\w+)\s*:\s*(.+)', re.MULTILINE),
            'returns': re.compile(r':returns?\s*:\s*(.+)', re.MULTILINE),
            'rtype': re.compile(r':rtype\s*:\s*(.+)', re.MULTILINE),
            'raises': re.compile(r':raises?\s+(\w+)\s*:\s*(.+)', re.MULTILINE)
        }
    
    def parse_docstring(self, docstring: str) -> Dict[str, Any]:
        """Parse Sphinx-style docstring."""
        # Simplified implementation - would need more complex parsing
        return super().parse_docstring(docstring)


class DocstringValidator(BaseValidator):
    """
    Validator for Python docstrings.
    
    Validates docstring presence, format, and completeness according to
    various style guides (Google, NumPy, Sphinx).
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        self.cache = get_cache()
        
        # Initialize style parsers
        self.parsers = {
            'google': GoogleStyleParser(),
            'numpy': NumpyStyleParser(),
            'sphinx': SphinxStyleParser()
        }
        
        # Minimum docstring length threshold
        self.min_length = self.config.get('min_docstring_length', 10)
        self.min_completeness = self.config.get('min_completeness_score', 0.5)
    
    @property
    def name(self) -> str:
        return "docstring"
    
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
        
        return missing
    
    @handle_validation_errors
    def validate(self, file_path: str, style: str = 'google', **kwargs) -> Dict[str, Any]:
        """
        Validate docstrings in a Python file.
        
        Args:
            file_path: Path to Python file
            style: Docstring style to validate against ('google', 'numpy', 'sphinx')
            **kwargs: Additional validation parameters
            
        Returns:
            Dictionary with validation results
        """
        # Use cache to avoid re-parsing
        def compute_validation():
            return self._validate_file(file_path, style, **kwargs)
        
        return self.cache.get_or_compute(
            file_path=file_path,
            validator_name=self.name,
            compute_func=compute_validation,
            extra_params={'style': style, **kwargs}
        )
    
    def _validate_file(self, file_path: str, style: str, **kwargs) -> Dict[str, Any]:
        """Internal validation method."""
        if style not in self.parsers:
            raise ValidationError(f"Unsupported docstring style: {style}")
        
        parser = self.parsers[style]
        
        try:
            # Parse Python file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
        except SyntaxError as e:
            raise ParsingError(f"Python syntax error: {e}", file_path=file_path, parser_type='ast')
        except Exception as e:
            raise ParsingError(f"Error parsing Python file: {e}", file_path=file_path, parser_type='ast')
        
        # Analyze docstrings
        results = {
            'file_path': file_path,
            'style': style,
            'summary': {
                'total_elements': 0,
                'documented_elements': 0,
                'missing_docstrings': 0,
                'format_issues': 0,
                'completeness_issues': 0,
                'overall_score': 0.0
            },
            'elements': [],
            'issues': [],
            'statistics': {
                'functions': {'total': 0, 'documented': 0},
                'classes': {'total': 0, 'documented': 0},
                'methods': {'total': 0, 'documented': 0},
                'modules': {'total': 1, 'documented': 0}
            }
        }
        
        # Check module docstring
        module_docstring = ast.get_docstring(tree)
        if module_docstring:
            results['statistics']['modules']['documented'] = 1
            module_analysis = self._analyze_docstring(
                docstring=module_docstring,
                element_type='module',
                element_name=Path(file_path).stem,
                parser=parser,
                node=tree
            )
            results['elements'].append(module_analysis)
            results['issues'].extend(module_analysis['issues'])
        else:
            results['issues'].append(DocstringIssue(
                type='missing',
                severity='warning',
                message='Module docstring is missing',
                element_name=Path(file_path).stem,
                suggestion='Add a module-level docstring at the top of the file'
            ))
        
        # Analyze all functions and classes
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                element_type = 'method' if self._is_method(node, tree) else 'function'
                results['statistics'][element_type + 's']['total'] += 1
                results['summary']['total_elements'] += 1
                
                docstring = ast.get_docstring(node)
                if docstring:
                    results['statistics'][element_type + 's']['documented'] += 1
                    results['summary']['documented_elements'] += 1
                    
                    analysis = self._analyze_docstring(
                        docstring=docstring,
                        element_type=element_type,
                        element_name=node.name,
                        parser=parser,
                        node=node
                    )
                    results['elements'].append(analysis)
                    results['issues'].extend(analysis['issues'])
                else:
                    results['summary']['missing_docstrings'] += 1
                    results['issues'].append(DocstringIssue(
                        type='missing',
                        severity='error',
                        message=f'{element_type.capitalize()} docstring is missing',
                        line_number=node.lineno,
                        element_name=node.name,
                        suggestion=f'Add a {style}-style docstring to document this {element_type}'
                    ))
                    
                    # Create placeholder analysis
                    results['elements'].append({
                        'name': node.name,
                        'type': element_type,
                        'line_number': node.lineno,
                        'has_docstring': False,
                        'docstring_length': 0,
                        'completeness': Completeness(score=0.0),
                        'issues': []
                    })
            
            elif isinstance(node, ast.ClassDef):
                results['statistics']['classes']['total'] += 1
                results['summary']['total_elements'] += 1
                
                docstring = ast.get_docstring(node)
                if docstring:
                    results['statistics']['classes']['documented'] += 1
                    results['summary']['documented_elements'] += 1
                    
                    analysis = self._analyze_docstring(
                        docstring=docstring,
                        element_type='class',
                        element_name=node.name,
                        parser=parser,
                        node=node
                    )
                    results['elements'].append(analysis)
                    results['issues'].extend(analysis['issues'])
                else:
                    results['summary']['missing_docstrings'] += 1
                    results['issues'].append(DocstringIssue(
                        type='missing',
                        severity='error',
                        message='Class docstring is missing',
                        line_number=node.lineno,
                        element_name=node.name,
                        suggestion=f'Add a {style}-style docstring to document this class'
                    ))
        
        # Calculate summary statistics
        results['issues'] = [self._issue_to_dict(issue) for issue in results['issues']]
        results['summary']['format_issues'] = len([i for i in results['issues'] if i['type'] == 'format'])
        results['summary']['completeness_issues'] = len([i for i in results['issues'] if i['type'] == 'completeness'])
        
        # Calculate overall score
        if results['summary']['total_elements'] > 0:
            documentation_score = results['summary']['documented_elements'] / results['summary']['total_elements']
            completeness_scores = [elem['completeness']['score'] for elem in results['elements'] if elem['has_docstring']]
            avg_completeness = sum(completeness_scores) / len(completeness_scores) if completeness_scores else 0
            results['summary']['overall_score'] = (documentation_score + avg_completeness) / 2
        
        return results
    
    def _analyze_docstring(self, docstring: str, element_type: str, element_name: str,
                          parser: DocstringStyleParser, node: ast.AST) -> Dict[str, Any]:
        """Analyze a single docstring."""
        issues = []
        
        # Parse docstring
        parsed = parser.parse_docstring(docstring)
        
        # Check format
        format_issues = parser.validate_format(docstring)
        issues.extend(format_issues)
        
        # Check length
        if len(docstring.strip()) < self.min_length:
            issues.append(DocstringIssue(
                type='completeness',
                severity='warning',
                message=f'Docstring is too short ({len(docstring)} chars, minimum {self.min_length})',
                element_name=element_name,
                suggestion='Provide more detailed description'
            ))
        
        # Calculate completeness
        completeness = self._calculate_completeness(parsed, node, element_type)
        
        # Check completeness threshold
        if completeness.score < (self.min_completeness / 100):
            issues.append(DocstringIssue(
                type='completeness',
                severity='warning',
                message=f'Docstring completeness below threshold ({completeness.score:.1%} < {self.min_completeness}%)',
                element_name=element_name,
                suggestion=f'Add missing sections: {", ".join(completeness.missing_sections)}'
            ))
        
        return {
            'name': element_name,
            'type': element_type,
            'line_number': getattr(node, 'lineno', None),
            'has_docstring': True,
            'docstring_length': len(docstring),
            'docstring_content': docstring[:200] + '...' if len(docstring) > 200 else docstring,
            'parsed_sections': list(parsed.keys()),
            'completeness': {
                'score': completeness.score,
                'has_description': completeness.has_description,
                'has_args_section': completeness.has_args_section,
                'has_returns_section': completeness.has_returns_section,
                'has_raises_section': completeness.has_raises_section,
                'has_examples': completeness.has_examples,
                'missing_args': completeness.missing_args,
                'missing_sections': completeness.missing_sections
            },
            'issues': issues
        }
    
    def _calculate_completeness(self, parsed: Dict[str, Any], node: ast.AST, element_type: str) -> Completeness:
        """Calculate docstring completeness score."""
        score = 0.0
        max_score = 0.0
        
        has_description = bool(parsed.get('description', '').strip())
        has_args_section = bool(parsed.get('args', {}))
        has_returns_section = bool(parsed.get('returns'))
        has_raises_section = bool(parsed.get('raises', {}))
        has_examples = bool(parsed.get('examples', []))
        
        missing_args = []
        missing_sections = []
        
        # Description (always required)
        max_score += 1.0
        if has_description:
            score += 1.0
        else:
            missing_sections.append('description')
        
        # Arguments section (for functions/methods with parameters)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Get function arguments (excluding self/cls)
            args = []
            if node.args.args:
                args = [arg.arg for arg in node.args.args]
                if element_type == 'method' and args and args[0] in ['self', 'cls']:
                    args = args[1:]  # Remove self/cls
            
            if args:
                max_score += 1.0
                if has_args_section:
                    score += 1.0
                    # Check if all arguments are documented
                    documented_args = set(parsed.get('args', {}).keys())
                    missing_args = [arg for arg in args if arg not in documented_args]
                    if missing_args:
                        score -= 0.2 * len(missing_args) / len(args)  # Partial credit
                else:
                    missing_sections.append('arguments')
                    missing_args = args
        
        # Returns section (for functions that aren't generators and don't just return None)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Simple heuristic: if function has return statements, it should have returns documentation
            has_return_statements = any(isinstance(n, ast.Return) and n.value is not None 
                                      for n in ast.walk(node))
            
            if has_return_statements:
                max_score += 1.0
                if has_returns_section:
                    score += 1.0
                else:
                    missing_sections.append('returns')
        
        # Examples (optional but adds to completeness)
        max_score += 0.5  # Lower weight for examples
        if has_examples:
            score += 0.5
        
        # Raises section (optional, based on raise statements)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            has_raise_statements = any(isinstance(n, ast.Raise) for n in ast.walk(node))
            
            if has_raise_statements:
                max_score += 0.5
                if has_raises_section:
                    score += 0.5
        
        final_score = score / max_score if max_score > 0 else 0.0
        
        return Completeness(
            score=final_score,
            has_description=has_description,
            has_args_section=has_args_section,
            has_returns_section=has_returns_section,
            has_raises_section=has_raises_section,
            has_examples=has_examples,
            missing_args=missing_args,
            missing_sections=missing_sections
        )
    
    def _is_method(self, node: ast.FunctionDef, tree: ast.AST) -> bool:
        """Check if a function is a method (defined inside a class)."""
        for parent in ast.walk(tree):
            if isinstance(parent, ast.ClassDef):
                if node in parent.body:
                    return True
        return False
    
    def _issue_to_dict(self, issue: DocstringIssue) -> Dict[str, Any]:
        """Convert DocstringIssue to dictionary."""
        return {
            'type': issue.type,
            'severity': issue.severity,
            'message': issue.message,
            'line_number': issue.line_number,
            'element_name': issue.element_name,
            'suggestion': issue.suggestion
        }