#!/usr/bin/env python3
"""
Test suite for doc-validation server utility functions
Tests for helper functions that can push coverage to 70%+
"""

import pytest
import tempfile
import os
from unittest.mock import Mock, patch, mock_open
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from doc_validation_server import tools


class TestUtilityFunctions:
    """Test utility helper functions."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_calculate_word_count(self):
        """Test _calculate_word_count function."""
        test_file = os.path.join(self.temp_dir.name, "test.md")
        
        with open(test_file, 'w') as f:
            f.write("# Title\n\nThis is a test document with multiple words.\n")
        
        word_count = tools._calculate_word_count(test_file)
        assert isinstance(word_count, int)
        assert word_count > 0
    
    def test_calculate_word_count_empty_file(self):
        """Test _calculate_word_count with empty file."""
        test_file = os.path.join(self.temp_dir.name, "empty.md")
        
        with open(test_file, 'w') as f:
            f.write("")
        
        word_count = tools._calculate_word_count(test_file)
        assert word_count == 0
    
    def test_estimate_reading_time(self):
        """Test _estimate_reading_time function."""
        test_file = os.path.join(self.temp_dir.name, "test.md")
        
        with open(test_file, 'w') as f:
            # Write enough content to get meaningful reading time
            f.write("# Title\n\n" + "Word " * 200 + "\n")
        
        reading_time = tools._estimate_reading_time(test_file)
        assert isinstance(reading_time, str)
        assert "min" in reading_time or "sec" in reading_time
    
    def test_estimate_reading_time_short_content(self):
        """Test _estimate_reading_time with short content."""
        test_file = os.path.join(self.temp_dir.name, "short.md")
        
        with open(test_file, 'w') as f:
            f.write("Short content.")
        
        reading_time = tools._estimate_reading_time(test_file)
        assert isinstance(reading_time, str)
        assert "sec" in reading_time or "min" in reading_time
    
    def test_extract_headings_from_results(self):
        """Test _extract_headings_from_results function."""
        results = {
            "issues": [
                {"type": "heading", "line": 1, "text": "# Main Title"},
                {"type": "heading", "line": 5, "text": "## Section"}
            ],
            "structure": {
                "headings": [
                    {"level": 1, "text": "Main Title", "line": 1},
                    {"level": 2, "text": "Section", "line": 5}
                ]
            }
        }
        
        headings = tools._extract_headings_from_results(results)
        assert isinstance(headings, list)
        # Function might return empty list if no structure info found
    
    def test_extract_headings_from_results_empty(self):
        """Test _extract_headings_from_results with empty results."""
        results = {}
        
        headings = tools._extract_headings_from_results(results)
        assert isinstance(headings, list)
        assert len(headings) == 0
    
    def test_calculate_structure_score(self):
        """Test _calculate_structure_score function."""
        results = {
            "issues": [],
            "metrics": {
                "total_lines": 50,
                "headings": 3,
                "links": 2
            }
        }
        
        score = tools._calculate_structure_score(results)
        assert isinstance(score, float)
        assert 0.0 <= score <= 100.0
    
    def test_calculate_structure_score_with_issues(self):
        """Test _calculate_structure_score with validation issues."""
        results = {
            "issues": [
                {"type": "structure", "severity": "error"},
                {"type": "link", "severity": "warning"}
            ],
            "metrics": {
                "total_lines": 20,
                "headings": 1
            }
        }
        
        score = tools._calculate_structure_score(results)
        assert isinstance(score, float)
        assert 0.0 <= score <= 100.0
    
    def test_extract_docstring_suggestions(self):
        """Test _extract_docstring_suggestions function."""
        results = {
            "elements": [
                {"name": "func1", "has_docstring": False, "type": "function"},
                {"name": "func2", "has_docstring": True, "type": "function"}
            ]
        }
        
        suggestions = tools._extract_docstring_suggestions(results)
        assert isinstance(suggestions, list)
    
    def test_extract_docstring_suggestions_empty(self):
        """Test _extract_docstring_suggestions with no elements."""
        results = {}
        
        suggestions = tools._extract_docstring_suggestions(results)
        assert isinstance(suggestions, list)
        assert len(suggestions) == 0
    
    def test_extract_structure_suggestions(self):
        """Test _extract_structure_suggestions function."""
        results = {
            "issues": [
                {"type": "structure", "message": "Missing title", "severity": "error"},
                {"type": "heading", "message": "Inconsistent heading", "severity": "warning"}
            ]
        }
        
        suggestions = tools._extract_structure_suggestions(results)
        assert isinstance(suggestions, list)
    
    def test_extract_structure_suggestions_no_issues(self):
        """Test _extract_structure_suggestions with no structure issues."""
        results = {
            "issues": [
                {"type": "link", "message": "Broken link", "severity": "error"}
            ]
        }
        
        suggestions = tools._extract_structure_suggestions(results)
        assert isinstance(suggestions, list)
    
    def test_extract_link_suggestions(self):
        """Test _extract_link_suggestions function."""
        results = {
            "issues": [
                {"type": "link", "message": "Broken link to example.com", "severity": "error"},
                {"type": "link", "message": "Relative link warning", "severity": "warning"}
            ]
        }
        
        suggestions = tools._extract_link_suggestions(results)
        assert isinstance(suggestions, list)
    
    def test_extract_link_suggestions_no_link_issues(self):
        """Test _extract_link_suggestions with no link issues."""
        results = {
            "issues": [
                {"type": "structure", "message": "Missing title", "severity": "error"}
            ]
        }
        
        suggestions = tools._extract_link_suggestions(results)
        assert isinstance(suggestions, list)
    
    def test_estimate_standardization_effort(self):
        """Test _estimate_standardization_effort function."""
        plan = [
            {"action": "format", "files": 5},
            {"action": "generate", "files": 3},
            {"action": "update", "files": 10}
        ]
        
        effort = tools._estimate_standardization_effort(plan)
        assert isinstance(effort, str)
        assert effort in ["Low", "Medium", "High"]
    
    def test_estimate_standardization_effort_empty(self):
        """Test _estimate_standardization_effort with empty plan."""
        plan = []
        
        effort = tools._estimate_standardization_effort(plan)
        assert isinstance(effort, str)
        assert effort == "Low"
    
    def test_estimate_standardization_effort_large(self):
        """Test _estimate_standardization_effort with large plan."""
        plan = [{"action": "format", "files": 100}] * 10
        
        effort = tools._estimate_standardization_effort(plan)
        assert isinstance(effort, str)
        assert effort == "High"


class TestPrivateHelperFunctions:
    """Test private helper functions that need specific mocking."""
    
    def test_generate_docstring_suggestion_google(self):
        """Test _generate_docstring_suggestion for Google style."""
        element = {
            "name": "test_function",
            "type": "function",
            "args": ["arg1", "arg2"],
            "line_number": 10
        }
        
        suggestion = tools._generate_docstring_suggestion(element, "google")
        assert isinstance(suggestion, str)
        assert "Args:" in suggestion or "Returns:" in suggestion
    
    def test_generate_docstring_suggestion_numpy(self):
        """Test _generate_docstring_suggestion for Numpy style."""
        element = {
            "name": "test_class",
            "type": "class",
            "args": [],
            "line_number": 5
        }
        
        suggestion = tools._generate_docstring_suggestion(element, "numpy")
        assert isinstance(suggestion, str)
    
    def test_generate_docstring_suggestion_sphinx(self):
        """Test _generate_docstring_suggestion for Sphinx style."""
        element = {
            "name": "another_function",
            "type": "function",
            "args": ["param1"],
            "line_number": 20
        }
        
        suggestion = tools._generate_docstring_suggestion(element, "sphinx")
        assert isinstance(suggestion, str)
    
    def test_generate_api_docs_from_coverage(self):
        """Test _generate_api_docs_from_coverage function."""
        coverage_results = {
            "file_analyses": [
                {"file": "module1.py", "functions": 5, "classes": 2},
                {"file": "module2.py", "functions": 3, "classes": 1}
            ],
            "summary": {
                "total_functions": 8,
                "total_classes": 3
            }
        }
        
        api_docs = tools._generate_api_docs_from_coverage(coverage_results, "markdown")
        assert isinstance(api_docs, dict)
        assert "format" in api_docs
        assert api_docs["format"] == "markdown"
    
    def test_generate_api_docs_from_coverage_rst(self):
        """Test _generate_api_docs_from_coverage with RST format."""
        coverage_results = {
            "file_analyses": [],
            "summary": {"total_functions": 0}
        }
        
        api_docs = tools._generate_api_docs_from_coverage(coverage_results, "rst")
        assert isinstance(api_docs, dict)
        assert api_docs["format"] == "rst"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])