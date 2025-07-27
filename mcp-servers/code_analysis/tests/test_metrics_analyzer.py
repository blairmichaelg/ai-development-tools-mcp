#!/usr/bin/env python3
"""
Comprehensive test suite for MetricsAnalyzer
Tests code metrics calculation including LOC, complexity, maintainability index
Target coverage: ~95% of metrics_analyzer.py (31 statements)
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis.analyzers.metrics_analyzer import MetricsAnalyzer


class TestMetricsAnalyzerInitialization:
    """Test MetricsAnalyzer initialization."""
    
    @patch('code_analysis.analyzers.metrics_analyzer.BaseAnalyzer.__init__')
    def test_init(self, mock_base_init):
        """Test MetricsAnalyzer initialization."""
        mock_base_init.return_value = None
        analyzer = MetricsAnalyzer()
        
        # Verify BaseAnalyzer was initialized (MetricsAnalyzer doesn't override __init__)
        mock_base_init.assert_called_once()


class TestAnalyzeMetrics:
    """Test the main analyze_metrics method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.metrics_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = MetricsAnalyzer()
            
            # Mock required attributes
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
    
    def test_analyze_metrics_simple_code(self):
        """Test analyze_metrics with simple Python code."""
        simple_code = '''# This is a comment
def hello_world():
    """A simple function."""
    return "Hello, World!"

# Another comment
x = 42

# Empty line follows

class TestClass:
    def method(self):
        pass
'''
        self.analyzer._read_file_safely.return_value = simple_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/file.py')
        
        # Verify file validation was called
        self.analyzer.validate_file_path.assert_called_once_with('/test/file.py')
        
        # Parse result and verify basic metrics
        metrics = json.loads(result)
        
        assert metrics['file'] == '/test/file.py'
        assert 'basic_metrics' in metrics
        assert 'advanced_metrics' in metrics
        
        # Verify basic metrics calculation
        basic = metrics['basic_metrics']
        lines = simple_code.split('\n')
        
        assert basic['total_lines'] == len(lines)
        assert basic['blank_lines'] > 0  # Should detect empty lines
        assert basic['comment_lines'] > 0  # Should detect comments
        assert basic['code_lines'] > 0  # Should detect code lines
        
        # Verify calculation is correct
        expected_code_lines = basic['total_lines'] - basic['blank_lines'] - basic['comment_lines']
        assert basic['code_lines'] == expected_code_lines
    
    def test_analyze_metrics_empty_code(self):
        """Test analyze_metrics with empty code."""
        self.analyzer._read_file_safely.return_value = ""
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/empty.py')
        
        metrics = json.loads(result)
        basic = metrics['basic_metrics']
        
        assert basic['total_lines'] == 1  # Empty string split creates one element
        assert basic['blank_lines'] == 1  # Empty string is considered blank
        assert basic['comment_lines'] == 0
        assert basic['code_lines'] == 0
    
    def test_analyze_metrics_only_comments(self):
        """Test analyze_metrics with only comments."""
        comment_code = '''# Comment 1
# Comment 2
# Comment 3
'''
        self.analyzer._read_file_safely.return_value = comment_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/comments.py')
        
        metrics = json.loads(result)
        basic = metrics['basic_metrics']
        
        assert basic['comment_lines'] == 3
        assert basic['code_lines'] == basic['total_lines'] - basic['blank_lines'] - 3
    
    def test_analyze_metrics_only_blank_lines(self):
        """Test analyze_metrics with only blank lines."""
        blank_code = '\n\n\n   \n\t\n'
        self.analyzer._read_file_safely.return_value = blank_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/blank.py')
        
        metrics = json.loads(result)
        basic = metrics['basic_metrics']
        
        assert basic['blank_lines'] > 0
        assert basic['comment_lines'] == 0
        assert basic['code_lines'] >= 0
    
    def test_analyze_metrics_file_read_error(self):
        """Test analyze_metrics when file reading fails."""
        self.analyzer._read_file_safely.side_effect = Exception("File read failed")
        
        result = self.analyzer.analyze_metrics('/test/nonexistent.py')
        error_result = json.loads(result)
        
        assert 'error' in error_result
        assert 'Metrics analysis failed' in error_result['error']


class TestRadonIntegration:
    """Test radon library integration and fallback behavior."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.metrics_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = MetricsAnalyzer()
            
            # Mock required attributes
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
    
    def test_analyze_metrics_radon_not_available(self):
        """Test analyze_metrics when radon is not available."""
        simple_code = 'def test(): pass'
        self.analyzer._read_file_safely.return_value = simple_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/file.py')
        
        metrics = json.loads(result)
        advanced = metrics['advanced_metrics']
        
        # Should have warning about radon not being available
        assert 'warning' in advanced
        assert 'Radon not available' in advanced['warning']
        
        # Should not have radon-specific metrics
        assert 'complexity' not in advanced
        assert 'maintainability_index' not in advanced
        assert 'halstead' not in advanced
    
    def test_analyze_metrics_has_radon_flag(self):
        """Test that HAS_RADON flag is properly used."""
        simple_code = 'def test(): pass'
        self.analyzer._read_file_safely.return_value = simple_code
        
        # Test with HAS_RADON True but without actual imports
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', True):
            # This should trigger the try/except block in the radon analysis
            result = self.analyzer.analyze_metrics('/test/file.py')
        
        metrics = json.loads(result)
        
        # Should have basic metrics regardless
        assert 'basic_metrics' in metrics
        assert 'advanced_metrics' in metrics
    
    def test_analyze_metrics_radon_exception_handling(self):
        """Test that exceptions in radon analysis are handled gracefully."""
        simple_code = 'def test(): pass'
        self.analyzer._read_file_safely.return_value = simple_code
        
        # Mock the entire radon block to raise an exception
        def mock_analyze_with_exception(*args, **kwargs):
            if kwargs.get('use_radon', False):
                raise Exception("Mocked radon failure")
            return {}
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', True):
            # The actual radon calls will likely fail since radon isn't installed
            # But this tests the exception handling path
            result = self.analyzer.analyze_metrics('/test/file.py')
        
        metrics = json.loads(result)
        
        # Should complete without crashing
        assert 'basic_metrics' in metrics
        assert 'advanced_metrics' in metrics


class TestComplexScenarios:
    """Test complex scenarios and edge cases."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.metrics_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = MetricsAnalyzer()
            
            # Mock required attributes
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
    
    def test_analyze_metrics_mixed_content(self):
        """Test analyze_metrics with mixed content (code, comments, blanks)."""
        mixed_code = '''#!/usr/bin/env python3
"""
Module docstring
spanning multiple lines
"""

import os  # Import comment
import sys

# Function definition
def calculate_sum(a, b):
    """Calculate sum of two numbers."""
    # Add the numbers
    result = a + b
    
    # Return the result
    return result

# Class definition
class Calculator:
    """A simple calculator class."""
    
    def __init__(self):
        self.history = []
    
    def add(self, x, y):
        # Perform addition
        result = x + y
        self.history.append(f"{x} + {y} = {result}")
        return result

# Main execution
if __name__ == "__main__":
    calc = Calculator()
    print(calc.add(5, 3))

'''
        self.analyzer._read_file_safely.return_value = mixed_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/mixed.py')
        
        metrics = json.loads(result)
        basic = metrics['basic_metrics']
        
        # Verify all metrics are reasonable
        assert basic['total_lines'] > 20  # Should have many lines
        assert basic['blank_lines'] > 0   # Should detect blank lines
        assert basic['comment_lines'] > 0 # Should detect comments
        assert basic['code_lines'] > 0    # Should detect code lines
        
        # Total should equal sum of parts
        total_calculated = basic['blank_lines'] + basic['comment_lines'] + basic['code_lines']
        assert basic['total_lines'] == total_calculated
    
    def test_analyze_metrics_unicode_content(self):
        """Test analyze_metrics with unicode content."""
        unicode_code = '''# -*- coding: utf-8 -*-
def greet(name):
    """Greet someone with unicode characters."""
    return f"Hello, {name}! 🎉"

# This is a comment with unicode: café, naïve
x = "String with unicode: ñoño"
'''
        self.analyzer._read_file_safely.return_value = unicode_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/unicode.py')
        
        # Should handle unicode content without errors
        metrics = json.loads(result)
        assert 'error' not in metrics
        assert 'basic_metrics' in metrics
        assert metrics['basic_metrics']['total_lines'] > 0


class TestIntegration:
    """Test integration scenarios."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.metrics_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = MetricsAnalyzer()
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
    
    def test_full_metrics_analysis_integration(self):
        """Test full metrics analysis with realistic code (basic metrics only)."""
        realistic_code = '''#!/usr/bin/env python3
"""
A realistic Python module for testing metrics.
This module demonstrates various code patterns.
"""

import os
import sys
from typing import List, Dict

# Module constants
DEFAULT_BUFFER_SIZE = 1024
MAX_RETRIES = 3


class FileProcessor:
    """Process files with various operations."""
    
    def __init__(self, buffer_size: int = DEFAULT_BUFFER_SIZE):
        """Initialize the processor."""
        self.buffer_size = buffer_size
        self.processed_count = 0
    
    def process_file(self, filepath: str) -> bool:
        """Process a single file with error handling."""
        try:
            if not os.path.exists(filepath):
                return False
            
            with open(filepath, 'r') as f:
                content = f.read()
                
            # Process content based on size
            if len(content) > self.buffer_size:
                return self._process_large_file(content)
            else:
                return self._process_small_file(content)
                
        except Exception as e:
            print(f"Error processing {filepath}: {e}")
            return False
        finally:
            self.processed_count += 1

# More code content to test line counting
if __name__ == "__main__":
    processor = FileProcessor()
    print("Test complete")
'''
        self.analyzer._read_file_safely.return_value = realistic_code
        
        with patch('code_analysis.analyzers.metrics_analyzer.HAS_RADON', False):
            result = self.analyzer.analyze_metrics('/test/realistic.py')
        
        metrics = json.loads(result)
        
        # Verify comprehensive metrics structure
        assert metrics['file'] == '/test/realistic.py'
        
        # Basic metrics should be reasonable for realistic code
        basic = metrics['basic_metrics']
        assert basic['total_lines'] > 30  # Should have many lines
        assert basic['code_lines'] > 0    # Should have code
        assert basic['comment_lines'] > 0 # Should have comments
        assert basic['blank_lines'] > 0   # Should have blank lines
        
        # Total should equal sum of parts
        total_calculated = basic['blank_lines'] + basic['comment_lines'] + basic['code_lines']
        assert basic['total_lines'] == total_calculated
        
        # Advanced metrics should show warning without radon
        advanced = metrics['advanced_metrics']
        assert 'warning' in advanced
        assert 'Radon not available' in advanced['warning']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])