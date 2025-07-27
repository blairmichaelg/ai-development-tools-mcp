#!/usr/bin/env python3
"""
Comprehensive test suite for doc-validation server tools.py
Target: 70%+ coverage for Phase 3
"""

import pytest
import json
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from doc_validation_server import tools


class TestToolsInitialization:
    """Test module initialization and imports."""
    
    def test_imports_successful(self):
        """Test that all required imports work."""
        assert hasattr(tools, 'validate_markdown')
        assert hasattr(tools, 'validate_rst')
        assert hasattr(tools, 'validate_docstrings')
        assert hasattr(tools, 'generate_docstrings')
        assert hasattr(tools, 'analyze_doc_coverage')


class TestValidateMarkdown:
    """Test markdown validation function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.md_file = os.path.join(self.temp_dir.name, "test.md")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_validate_markdown_with_registry(self, mock_registry):
        """Test validate_markdown using registry."""
        # Mock registry with validator
        mock_validator = Mock()
        mock_validator.validate.return_value = {"status": "success", "issues": []}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.md_file, 'w') as f:
            f.write("# Test\n\nContent here.\n")
            
        result = tools.validate_markdown(self.md_file)
        
        # Verify registry was called
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('markdown')
        mock_validator.validate.assert_called_once_with(self.md_file)
        
        assert result == {"status": "success", "issues": []}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.MarkdownValidator')
    def test_validate_markdown_fallback(self, mock_markdown_class, mock_registry):
        """Test validate_markdown fallback when registry fails."""
        # Mock registry returning None
        mock_registry.return_value.get_validator.return_value = None
        
        # Mock fallback validator
        mock_validator = Mock()
        mock_validator.validate.return_value = {"status": "fallback", "issues": []}
        mock_markdown_class.return_value = mock_validator
        
        with open(self.md_file, 'w') as f:
            f.write("# Test\n")
            
        result = tools.validate_markdown(self.md_file)
        
        # Verify fallback was used
        mock_markdown_class.assert_called_once()
        mock_validator.validate.assert_called_once_with(self.md_file)
        
        assert result == {"status": "fallback", "issues": []}


class TestValidateRST:
    """Test RST validation function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.rst_file = os.path.join(self.temp_dir.name, "test.rst")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_validate_rst_with_registry(self, mock_registry):
        """Test validate_rst using registry."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {"status": "success", "sections": 1}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.rst_file, 'w') as f:
            f.write("Title\n=====\n\nContent.\n")
            
        result = tools.validate_rst(self.rst_file)
        
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('rst')
        mock_validator.validate.assert_called_once_with(self.rst_file)
        
        assert result == {"status": "success", "sections": 1}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.RSTValidator')
    def test_validate_rst_fallback(self, mock_rst_class, mock_registry):
        """Test validate_rst fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_validator = Mock()
        mock_validator.validate.return_value = {"status": "fallback"}
        mock_rst_class.return_value = mock_validator
        
        with open(self.rst_file, 'w') as f:
            f.write("Title\n=====\n")
            
        result = tools.validate_rst(self.rst_file)
        
        mock_rst_class.assert_called_once()
        mock_validator.validate.assert_called_once_with(self.rst_file)
        
        assert result == {"status": "fallback"}


class TestValidateDocstrings:
    """Test docstring validation function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.py_file = os.path.join(self.temp_dir.name, "test.py")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_validate_docstrings_with_registry(self, mock_registry):
        """Test validate_docstrings using registry."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {"functions_found": 1, "documented": 1}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    """Test function."""\n    pass\n')
            
        result = tools.validate_docstrings(self.py_file)
        
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('docstring')
        mock_validator.validate.assert_called_once_with(self.py_file, style="google")
        
        assert result == {"functions_found": 1, "documented": 1}
    
    @patch('doc_validation_server.tools.get_registry')
    def test_validate_docstrings_with_style(self, mock_registry):
        """Test validate_docstrings with specific style."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {"style": "numpy"}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.validate_docstrings(self.py_file, style="numpy")
        
        mock_validator.validate.assert_called_once_with(self.py_file, style="numpy")
        assert result == {"style": "numpy"}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.DocstringValidator')
    def test_validate_docstrings_fallback(self, mock_docstring_class, mock_registry):
        """Test validate_docstrings fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_validator = Mock()
        mock_validator.validate.return_value = {"status": "fallback"}
        mock_docstring_class.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.validate_docstrings(self.py_file)
        
        mock_docstring_class.assert_called_once()
        mock_validator.validate.assert_called_once_with(self.py_file, style="google")
        
        assert result == {"status": "fallback"}


class TestGenerateDocstrings:
    """Test docstring generation function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.py_file = os.path.join(self.temp_dir.name, "test.py")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_generate_docstrings_with_registry(self, mock_registry):
        """Test generate_docstrings using registry."""
        mock_validator = Mock()
        # Mock validation results to trigger the generation logic
        mock_validator.validate.return_value = {
            'elements': [
                {'name': 'test', 'type': 'function', 'has_docstring': False, 'line_number': 1}
            ]
        }
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.generate_docstrings(self.py_file)
        
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('docstring')
        mock_validator.validate.assert_called_once_with(self.py_file, style="google")
        
        # Check result structure
        assert isinstance(result, dict)
        assert 'file_path' in result
        assert 'style' in result
    
    @patch('doc_validation_server.tools.get_registry')
    def test_generate_docstrings_with_options(self, mock_registry):
        """Test generate_docstrings with custom options."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {
            'elements': [
                {'name': 'test', 'type': 'function', 'has_docstring': False, 'line_number': 1}
            ]
        }
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.generate_docstrings(self.py_file, style="numpy", overwrite=True)
        
        mock_validator.validate.assert_called_once_with(self.py_file, style="numpy")
        assert isinstance(result, dict)
        assert result['style'] == "numpy"
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.DocstringValidator')
    def test_generate_docstrings_fallback(self, mock_docstring_class, mock_registry):
        """Test generate_docstrings fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_validator = Mock()
        mock_validator.validate.return_value = {'elements': []}
        mock_docstring_class.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.generate_docstrings(self.py_file)
        
        mock_docstring_class.assert_called_once()
        mock_validator.validate.assert_called_once_with(self.py_file, style="google")
        
        assert isinstance(result, dict)
        assert 'file_path' in result


class TestAnalyzeDocCoverage:
    """Test documentation coverage analysis function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_analyze_doc_coverage_with_registry(self, mock_registry):
        """Test analyze_doc_coverage using registry."""
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"coverage": 75, "total_files": 10}
        mock_registry.return_value.get_validator.return_value = mock_analyzer
        
        result = tools.analyze_doc_coverage(self.temp_dir.name)
        
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('coverage_analyzer')
        mock_analyzer.validate.assert_called_once_with(self.temp_dir.name, file_patterns=None)
        
        assert result == {"coverage": 75, "total_files": 10}
    
    @patch('doc_validation_server.tools.get_registry')
    def test_analyze_doc_coverage_with_patterns(self, mock_registry):
        """Test analyze_doc_coverage with file patterns."""
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"patterns": ["*.py", "*.md"]}
        mock_registry.return_value.get_validator.return_value = mock_analyzer
        
        result = tools.analyze_doc_coverage(self.temp_dir.name, file_patterns=["*.py", "*.md"])
        
        mock_analyzer.validate.assert_called_once_with(self.temp_dir.name, file_patterns=["*.py", "*.md"])
        assert result == {"patterns": ["*.py", "*.md"]}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.CoverageAnalyzer')
    def test_analyze_doc_coverage_fallback(self, mock_coverage_class, mock_registry):
        """Test analyze_doc_coverage fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"status": "fallback"}
        mock_coverage_class.return_value = mock_analyzer
        
        result = tools.analyze_doc_coverage(self.temp_dir.name)
        
        mock_coverage_class.assert_called_once()
        mock_analyzer.validate.assert_called_once_with(self.temp_dir.name, file_patterns=None)
        
        assert result == {"status": "fallback"}


class TestCheckDocLinks:
    """Test link checking function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.md_file = os.path.join(self.temp_dir.name, "test.md")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_check_doc_links_with_registry(self, mock_registry):
        """Test check_doc_links using registry."""
        mock_checker = Mock()
        mock_checker.validate.return_value = {"valid_links": 5, "broken_links": 0}
        mock_registry.return_value.get_validator.return_value = mock_checker
        
        with open(self.md_file, 'w') as f:
            f.write("# Test\n\n[Link](http://example.com)\n")
            
        result = tools.check_doc_links(self.md_file)
        
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('link_checker')
        mock_checker.validate.assert_called_once_with(self.md_file, base_url=None)
        
        assert result == {"valid_links": 5, "broken_links": 0}
    
    @patch('doc_validation_server.tools.get_registry')
    def test_check_doc_links_with_base_url(self, mock_registry):
        """Test check_doc_links with base URL."""
        mock_checker = Mock()
        mock_checker.validate.return_value = {"base_url": "https://example.com"}
        mock_registry.return_value.get_validator.return_value = mock_checker
        
        with open(self.md_file, 'w') as f:
            f.write("# Test\n\n[Link](./relative)\n")
            
        result = tools.check_doc_links(self.md_file, base_url="https://example.com")
        
        mock_checker.validate.assert_called_once_with(self.md_file, base_url="https://example.com")
        assert result == {"base_url": "https://example.com"}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.LinkChecker')
    def test_check_doc_links_fallback(self, mock_link_class, mock_registry):
        """Test check_doc_links fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_checker = Mock()
        mock_checker.validate.return_value = {"status": "fallback"}
        mock_link_class.return_value = mock_checker
        
        with open(self.md_file, 'w') as f:
            f.write("# Test\n")
            
        result = tools.check_doc_links(self.md_file)
        
        mock_link_class.assert_called_once()
        mock_checker.validate.assert_called_once_with(self.md_file, base_url=None)
        
        assert result == {"status": "fallback"}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])