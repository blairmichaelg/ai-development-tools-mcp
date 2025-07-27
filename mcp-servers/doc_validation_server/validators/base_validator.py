"""
Base Validator - Common functionality for all document validators.

Extracts common patterns from tools.py to eliminate duplication and provide
consistent error handling and file operations.
"""

import os
import ast
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod


@dataclass
class DocIssue:
    """Structured documentation issue."""
    type: str
    severity: str  
    message: str
    line: Optional[int] = None
    column: Optional[int] = None
    suggestion: Optional[str] = None


class BaseValidator(ABC):
    """Base class for all document validators with common functionality."""
    
    # Constants to eliminate magic numbers
    MAX_LINE_LENGTH = 100
    MIN_COMPLETENESS_SCORE = 50
    EXPECTED_COVERAGE_THRESHOLD = 80
    
    def __init__(self, config=None):
        self.config = config or {}
        self.allowed_extensions = {'.py', '.md', '.rst', '.txt'}
    
    @abstractmethod
    def validate(self, file_path: str, **kwargs) -> str:
        """Validate a file and return results."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return validator name."""
        pass
    
    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """Return list of supported file extensions."""
        pass
    
    def validate_file_path(self, file_path: str) -> None:
        """Validate file path exists and is accessible."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        path_obj = Path(file_path)
        if path_obj.suffix not in self.allowed_extensions:
            raise ValueError(f"Unsupported file type: {path_obj.suffix}")
    
    def read_file_safely(self, file_path: str) -> str:
        """Safely read file content with encoding detection."""
        encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except (UnicodeDecodeError, UnicodeError):
                continue
        raise ValueError(f"Could not decode file {file_path} with any encoding")
    
    def parse_python_ast(self, content: str) -> ast.AST:
        """Parse Python content into AST with error handling."""
        try:
            return ast.parse(content)
        except SyntaxError as e:
            raise ValueError(f"Python syntax error: {e}")
    
    def create_issue(self, issue_type: str, severity: str, message: str, 
                    line: Optional[int] = None, column: Optional[int] = None,
                    suggestion: Optional[str] = None) -> DocIssue:
        """Create a structured documentation issue."""
        return DocIssue(
            type=issue_type,
            severity=severity, 
            message=message,
            line=line,
            column=column,
            suggestion=suggestion
        )
    
    def format_results(self, issues: List[DocIssue], metrics: Dict[str, Any], 
                      file_path: str) -> Dict[str, Any]:
        """Format validation results as dictionary."""
        return {
            "file": file_path,
            "issues": [asdict(issue) for issue in issues],
            "metrics": metrics,
            "summary": {
                "total_issues": len(issues),
                "by_severity": self._count_by_severity(issues),
                "by_type": self._count_by_type(issues)
            }
        }
    
    def _count_by_severity(self, issues: List[DocIssue]) -> Dict[str, int]:
        """Count issues by severity level."""
        severity_counts = {}
        for issue in issues:
            severity_counts[issue.severity] = severity_counts.get(issue.severity, 0) + 1
        return severity_counts
    
    def _count_by_type(self, issues: List[DocIssue]) -> Dict[str, int]:
        """Count issues by type."""
        type_counts = {}
        for issue in issues:
            type_counts[issue.type] = type_counts.get(issue.type, 0) + 1
        return type_counts
    
    def calculate_quality_score(self, issues: List[DocIssue], 
                               total_elements: int) -> float:
        """Calculate overall quality score based on issues."""
        if total_elements == 0:
            return 100.0
        
        severity_weights = {'error': 10, 'warning': 5, 'info': 1}
        total_penalty = sum(
            severity_weights.get(issue.severity, 1) for issue in issues
        )
        
        # Score decreases as penalty increases relative to total elements
        score = max(0.0, 100.0 - (total_penalty / total_elements * 10))
        return round(score, 2)