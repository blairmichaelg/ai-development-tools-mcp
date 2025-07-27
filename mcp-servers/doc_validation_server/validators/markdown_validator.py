"""
Markdown Validator - Comprehensive Markdown validation with structure, syntax, and style checks.

Extracted from validate_markdown function in tools.py to reduce complexity.
"""

import re
from typing import List, Dict, Any
from .base_validator import BaseValidator, DocIssue

try:
    from markdown_it import MarkdownIt
    HAS_MARKDOWN_IT = True
except ImportError:
    HAS_MARKDOWN_IT = False


class MarkdownValidator(BaseValidator):
    """Comprehensive Markdown validation with structure, syntax, and style checks."""
    
    def __init__(self, config=None):
        super().__init__(config)
        self.allowed_extensions = {'.md', '.markdown', '.txt'}
    
    @property
    def name(self) -> str:
        return "markdown"
    
    @property 
    def supported_extensions(self) -> list:
        return ['.md', '.markdown', '.txt']
    
    def validate(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Comprehensive Markdown validation with structure, syntax, and style checks.
        
        Args:
            file_path: Path to the Markdown file
        
        Returns:
            Validation result with issues, metrics, and suggestions
        """
        self.validate_file_path(file_path)
        
        try:
            content = self.read_file_safely(file_path)
            lines = content.split('\n')
            
            issues = []
            metrics = self._calculate_metrics(lines)
            
            # Perform various validation checks
            issues.extend(self._check_heading_structure(lines))
            issues.extend(self._check_list_consistency(lines))
            issues.extend(self._check_empty_links(lines))
            issues.extend(self._check_line_length(lines))
            
            # Parse with markdown-it if available
            if HAS_MARKDOWN_IT:
                issues.extend(self._parse_with_markdown_it(content))
            
            return self.format_results(issues, metrics, file_path)
            
        except Exception as e:
            return self._format_error(f"Markdown validation failed: {str(e)}", file_path)
    
    def _calculate_metrics(self, lines: List[str]) -> Dict[str, Any]:
        """Calculate comprehensive Markdown metrics."""
        total_lines = len(lines)
        blank_lines = sum(1 for line in lines if line.strip() == '')
        
        h1_count = sum(1 for line in lines if line.strip().startswith('# '))
        heading_count = sum(1 for line in lines if re.match(r'^#{1,6}\s', line.strip()))
        
        return {
            "total_lines": total_lines,
            "blank_lines": blank_lines,
            "content_lines": total_lines - blank_lines,
            "heading_count": heading_count,
            "h1_count": h1_count,
            "has_title": h1_count > 0,
            "word_count": self._estimate_word_count(lines)
        }
    
    def _check_heading_structure(self, lines: List[str]) -> List[DocIssue]:
        """Check for proper heading hierarchy and structure."""
        issues = []
        prev_level = 0
        
        for i, line in enumerate(lines, 1):
            if re.match(r'^#{1,6}\s', line.strip()):
                level = len(line.strip().split()[0])  # Count # characters
                
                # Check for skipped heading levels
                if level > prev_level + 1:
                    issues.append(self.create_issue(
                        "heading_structure", "warning",
                        f"Heading level {level} follows level {prev_level}, consider using level {prev_level + 1}",
                        line=i,
                        suggestion=f"Use {'#' * (prev_level + 1)} instead of {'#' * level}"
                    ))
                
                prev_level = level
        
        return issues
    
    def _check_list_consistency(self, lines: List[str]) -> List[DocIssue]:
        """Check for consistent list formatting."""
        issues = []
        list_patterns = [r'^\s*[-*+]\s', r'^\s*\d+\.\s']  # Bullet and numbered lists
        
        current_list_style = None
        in_list = False
        
        for i, line in enumerate(lines, 1):
            line_stripped = line.strip()
            
            # Check if this line is a list item
            is_list_item = any(re.match(pattern, line) for pattern in list_patterns)
            
            if is_list_item:
                # Determine the style of this list item
                if re.match(r'^\s*[-*+]\s', line):
                    list_style = 'bullet'
                elif re.match(r'^\s*\d+\.\s', line):
                    list_style = 'numbered'
                else:
                    continue
                
                if not in_list:
                    # Starting a new list
                    current_list_style = list_style
                    in_list = True
                elif current_list_style != list_style:
                    # Inconsistent list style within the same list
                    issues.append(self.create_issue(
                        "list_consistency", "warning",
                        f"Inconsistent list style: mixing {current_list_style} and {list_style}",
                        line=i,
                        suggestion=f"Use consistent {current_list_style} list formatting"
                    ))
            else:
                # Not a list item - reset if we were in a list
                if in_list and line_stripped == '':
                    in_list = False
                    current_list_style = None
        
        return issues
    
    def _check_empty_links(self, lines: List[str]) -> List[DocIssue]:
        """Check for empty or malformed links."""
        issues = []
        empty_link_pattern = r'\[([^\]]*)\]\(\s*\)'
        
        for i, line in enumerate(lines, 1):
            empty_matches = re.findall(empty_link_pattern, line)
            for match in empty_matches:
                issues.append(self.create_issue(
                    "empty_link", "error",
                    f"Empty link found: [{match}]()",
                    line=i,
                    suggestion="Provide a valid URL or remove the link"
                ))
        
        return issues
    
    def _check_line_length(self, lines: List[str]) -> List[DocIssue]:
        """Check for overly long lines."""
        issues = []
        
        for i, line in enumerate(lines, 1):
            if len(line) > self.MAX_LINE_LENGTH:
                issues.append(self.create_issue(
                    "line_length", "info",
                    f"Line exceeds {self.MAX_LINE_LENGTH} characters ({len(line)} chars)",
                    line=i,
                    suggestion=f"Consider breaking long lines for better readability"
                ))
        
        return issues
    
    def _parse_with_markdown_it(self, content: str) -> List[DocIssue]:
        """Parse content with markdown-it for additional validation."""
        issues = []
        
        try:
            md = MarkdownIt()
            tokens = md.parse(content)
            
            # Check for common markdown issues in tokens
            for token in tokens:
                if token.type == 'heading_open' and not token.markup:
                    issues.append(self.create_issue(
                        "malformed_heading", "warning",
                        "Heading without proper markup detected",
                        line=token.map[0] + 1 if token.map else None
                    ))
                    
        except Exception as e:
            issues.append(self.create_issue(
                "parse_error", "warning",
                f"Markdown parsing error: {str(e)}"
            ))
        
        return issues
    
    def _estimate_word_count(self, lines: List[str]) -> int:
        """Estimate word count excluding headers and code blocks."""
        word_count = 0
        in_code_block = False
        
        for line in lines:
            stripped = line.strip()
            
            # Skip code blocks
            if stripped.startswith('```'):
                in_code_block = not in_code_block
                continue
            
            if in_code_block:
                continue
            
            # Skip headers and empty lines
            if stripped.startswith('#') or not stripped:
                continue
            
            # Count words
            word_count += len(stripped.split())
        
        return word_count
    
    def _format_error(self, error_message: str, file_path: str) -> Dict[str, Any]:
        """Format error response."""
        return self.format_results(
            [self.create_issue("validation_error", "error", error_message)],
            {},
            file_path
        )