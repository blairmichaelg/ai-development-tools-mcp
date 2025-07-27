"""
RST Validator - Comprehensive reStructuredText validation.

Extracted from validate_rst function in tools.py to reduce complexity.
"""

import re
from typing import List, Dict, Any
from .base_validator import BaseValidator, DocIssue

try:
    from docutils.core import publish_doctree
    from docutils.utils import Reporter
    HAS_DOCUTILS = True
except ImportError:
    HAS_DOCUTILS = False


class RSTValidator(BaseValidator):
    """Comprehensive reStructuredText validation."""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.allowed_extensions = {'.rst', '.txt'}
    
    @property
    def name(self) -> str:
        return "rst"
    
    @property
    def supported_extensions(self) -> list:
        return ['.rst', '.txt']
    
    def validate(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Comprehensive reStructuredText validation.
        
        Args:
            file_path: Path to the RST file
        
        Returns:
            Validation result with issues and suggestions
        """
        self.validate_file_path(file_path)
        
        try:
            content = self.read_file_safely(file_path)
            lines = content.split('\n')
            
            issues = []
            metrics = self._calculate_metrics(content, lines)
            
            # Perform various validation checks
            issues.extend(self._check_rst_syntax(content))
            issues.extend(self._check_section_structure(lines))
            issues.extend(self._check_directive_syntax(lines))
            issues.extend(self._check_reference_links(content))
            
            # Parse with docutils if available
            if HAS_DOCUTILS:
                issues.extend(self._parse_with_docutils(content))
            
            return self.format_results(issues, metrics, file_path)
            
        except Exception as e:
            return self._format_error(f"RST validation failed: {str(e)}", file_path)
    
    def _calculate_metrics(self, content: str, lines: List[str]) -> Dict[str, Any]:
        """Calculate comprehensive RST metrics."""
        return {
            "total_lines": len(lines),
            "blank_lines": sum(1 for line in lines if line.strip() == ''),
            "section_count": len(re.findall(r'^[=\-`:\'"~^_*+#<>]{3,}$', content, re.MULTILINE)),
            "directive_count": len(re.findall(r'^\s*\.\.\s+\w+::', content, re.MULTILINE)),
            "reference_count": len(re.findall(r'`[^`]+`_', content)),
            "word_count": len(content.split())
        }
    
    def _check_rst_syntax(self, content: str) -> List[DocIssue]:
        """Check basic RST syntax rules."""
        issues = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for malformed directives
            if line.strip().startswith('..') and '::' not in line:
                if not line.strip() == '..':  # Allow comment blocks
                    issues.append(self.create_issue(
                        "syntax_error", "error",
                        "Directive missing '::' syntax",
                        line=i,
                        suggestion="Add '::' after directive name"
                    ))
            
            # Check for proper indentation in directive content
            if i > 1 and lines[i-2].strip().endswith('::'):
                if line.strip() and not line.startswith(' ') and not line.startswith('\t'):
                    issues.append(self.create_issue(
                        "indentation_error", "warning",
                        "Directive content should be indented",
                        line=i,
                        suggestion="Indent content after directive"
                    ))
        
        return issues
    
    def _check_section_structure(self, lines: List[str]) -> List[DocIssue]:
        """Check section heading structure and consistency."""
        issues = []
        section_chars = ['=', '-', '`', ':', "'", '"', '~', '^', '_', '*', '+', '#', '<', '>']
        prev_char = None
        
        for i in range(len(lines) - 1):
            line = lines[i].strip()
            next_line = lines[i + 1].strip()
            
            # Check if next line is a section underline
            if (next_line and 
                len(set(next_line)) == 1 and 
                next_line[0] in section_chars and
                len(next_line) >= 3):
                
                underline_char = next_line[0]
                
                # Check underline length matches title length
                if len(next_line) != len(line):
                    issues.append(self.create_issue(
                        "section_underline", "warning",
                        f"Section underline length ({len(next_line)}) doesn't match title length ({len(line)})",
                        line=i+2,
                        suggestion=f"Make underline exactly {len(line)} characters long"
                    ))
                
                # Track section hierarchy
                if prev_char and prev_char != underline_char:
                    # This could indicate hierarchy issues, but RST allows flexible hierarchy
                    pass
                
                prev_char = underline_char
        
        return issues
    
    def _check_directive_syntax(self, lines: List[str]) -> List[DocIssue]:
        """Check directive syntax and common mistakes."""
        issues = []
        
        in_directive = False
        directive_line = 0
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            # Check for directive start
            directive_match = re.match(r'^\.\.\s+(\w+)::\s*(.*)', stripped)
            if directive_match:
                directive_name = directive_match.group(1)
                directive_args = directive_match.group(2)
                
                in_directive = True
                directive_line = i
                
                # Check for common directive mistakes
                if directive_name in ['code', 'code-block'] and not directive_args:
                    issues.append(self.create_issue(
                        "directive_missing_lang", "info",
                        f"Code directive without language specification",
                        line=i,
                        suggestion="Specify programming language after '::'"
                    ))
            
            elif in_directive:
                # Check if we're still in directive content
                if stripped == '' or line.startswith(' ') or line.startswith('\t'):
                    continue  # Still in directive
                else:
                    in_directive = False  # End of directive
        
        return issues
    
    def _check_reference_links(self, content: str) -> List[DocIssue]:
        """Check for broken or malformed reference links."""
        issues = []
        
        # Find all reference definitions
        ref_definitions = set()
        ref_def_pattern = r'^\.\.\s+_([^:]+):\s*(.+)'
        for match in re.finditer(ref_def_pattern, content, re.MULTILINE):
            ref_definitions.add(match.group(1).strip())
        
        # Find all reference uses
        ref_uses = re.findall(r'`([^`]+)`_', content)
        
        # Check for undefined references
        for ref in ref_uses:
            if ref not in ref_definitions:
                issues.append(self.create_issue(
                    "undefined_reference", "error",
                    f"Undefined reference: {ref}",
                    suggestion=f"Define reference with '.. _{ref}: URL'"
                ))
        
        return issues
    
    def _parse_with_docutils(self, content: str) -> List[DocIssue]:
        """Parse content with docutils for additional validation."""
        issues = []
        
        try:
            # Capture docutils warnings/errors
            from io import StringIO
            import sys
            
            # Redirect stderr to capture docutils messages
            old_stderr = sys.stderr
            sys.stderr = captured_output = StringIO()
            
            try:
                doctree = publish_doctree(content)
            finally:
                sys.stderr = old_stderr
            
            # Parse captured warnings/errors
            docutils_output = captured_output.getvalue()
            if docutils_output:
                for line in docutils_output.strip().split('\n'):
                    if 'WARNING' in line or 'ERROR' in line:
                        severity = 'error' if 'ERROR' in line else 'warning'
                        issues.append(self.create_issue(
                            "docutils_issue", severity,
                            f"Docutils: {line.strip()}"
                        ))
                        
        except Exception as e:
            issues.append(self.create_issue(
                "parse_error", "warning",
                f"RST parsing error: {str(e)}"
            ))
        
        return issues
    
    def _format_error(self, error_message: str, file_path: str) -> str:
        """Format error response."""
        return self.format_results(
            [self.create_issue("validation_error", "error", error_message)],
            {},
            file_path
        )