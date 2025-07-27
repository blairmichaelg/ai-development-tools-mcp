#!/usr/bin/env python3
"""
Extended test suite for doc-validation server tools.py
Tests for the 7 remaining uncovered public functions
"""

import pytest
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from doc_validation_server import tools


class TestGenerateApiDocs:
    """Test API documentation generation function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_generate_api_docs_with_registry(self, mock_registry):
        """Test generate_api_docs using registry."""
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"modules": 5, "functions": 25}
        mock_registry.return_value.get_validator.return_value = mock_analyzer
        
        with patch('doc_validation_server.tools._generate_api_docs_from_coverage') as mock_generate:
            mock_generate.return_value = {"api_docs": "generated"}
            
            result = tools.generate_api_docs(self.temp_dir.name)
            
            mock_registry.assert_called_once()
            mock_registry.return_value.get_validator.assert_called_with('coverage_analyzer')
            mock_analyzer.validate.assert_called_once_with(self.temp_dir.name)
            mock_generate.assert_called_once()
            
            assert isinstance(result, dict)
            assert 'directory_path' in result
            assert 'output_format' in result
            assert 'generated_docs' in result
            assert result['generated_docs'] == {"api_docs": "generated"}
    
    @patch('doc_validation_server.tools.get_registry')
    def test_generate_api_docs_with_format(self, mock_registry):
        """Test generate_api_docs with custom format."""
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"format": "rst"}
        mock_registry.return_value.get_validator.return_value = mock_analyzer
        
        with patch('doc_validation_server.tools._generate_api_docs_from_coverage') as mock_generate:
            mock_generate.return_value = {"format": "rst"}
            
            result = tools.generate_api_docs(self.temp_dir.name, output_format="rst")
            
            mock_generate.assert_called_once()
            assert isinstance(result, dict)
            assert result['output_format'] == "rst"
            assert result['generated_docs'] == {"format": "rst"}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.CoverageAnalyzer')
    def test_generate_api_docs_fallback(self, mock_coverage_class, mock_registry):
        """Test generate_api_docs fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"status": "fallback"}
        mock_coverage_class.return_value = mock_analyzer
        
        with patch('doc_validation_server.tools._generate_api_docs_from_coverage') as mock_generate:
            mock_generate.return_value = {"status": "fallback"}
            
            result = tools.generate_api_docs(self.temp_dir.name)
            
            mock_coverage_class.assert_called_once()
            mock_analyzer.validate.assert_called_once_with(self.temp_dir.name)
            
            assert isinstance(result, dict)
            assert 'directory_path' in result
            assert result['generated_docs'] == {"status": "fallback"}


class TestGenerateReadmeTemplate:
    """Test README template generation function."""
    
    def test_generate_readme_template_python(self):
        """Test generate_readme_template for Python project."""
        result = tools.generate_readme_template("my-project", "python")
        
        assert isinstance(result, dict)
        assert 'project_name' in result
        assert 'template' in result
        assert 'sections' in result
        assert result['project_name'] == 'my-project'
        assert result['project_type'] == 'python'
        assert 'my-project' in result['template']
        assert 'pip install' in result['template']
    
    def test_generate_readme_template_javascript(self):
        """Test generate_readme_template for JavaScript project."""
        result = tools.generate_readme_template("my-app", "javascript")
        
        assert isinstance(result, dict)
        assert 'project_name' in result
        assert 'template' in result
        assert result['project_name'] == 'my-app'
        assert result['project_type'] == 'javascript'
        assert 'my-app' in result['template']
        assert 'npm install' in result['template']
    
    def test_generate_readme_template_generic(self):
        """Test generate_readme_template for generic project."""
        result = tools.generate_readme_template("my-tool", "generic")
        
        assert isinstance(result, dict)
        assert 'project_name' in result
        assert 'template' in result
        assert result['project_name'] == 'my-tool'
        assert result['project_type'] == 'generic'
        assert 'my-tool' in result['template']
        # Should not contain language-specific instructions
        assert 'pip install' not in result['template']
        assert 'npm install' not in result['template']
    
    def test_generate_readme_template_unknown_type(self):
        """Test generate_readme_template for unknown project type."""
        result = tools.generate_readme_template("unknown-project", "unknown")
        
        assert isinstance(result, dict)
        assert 'project_name' in result
        assert 'template' in result
        assert result['project_name'] == 'unknown-project'
        assert result['project_type'] == 'unknown'
        assert 'unknown-project' in result['template']


class TestAnalyzeDocStructure:
    """Test document structure analysis function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.md_file = os.path.join(self.temp_dir.name, "test.md")
        self.rst_file = os.path.join(self.temp_dir.name, "test.rst")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_analyze_doc_structure_markdown(self, mock_registry):
        """Test analyze_doc_structure for markdown file."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {"headings": 3, "links": 2}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.md_file, 'w') as f:
            f.write("# Title\n\n## Section\n\n[Link](example.com)\n")
        
        with patch('doc_validation_server.tools._extract_headings_from_results') as mock_extract:
            with patch('doc_validation_server.tools._calculate_word_count') as mock_count:
                with patch('doc_validation_server.tools._estimate_reading_time') as mock_time:
                    mock_extract.return_value = [{"level": 1, "text": "Title"}]
                    mock_count.return_value = 50
                    mock_time.return_value = "1 min"
                    
                    result = tools.analyze_doc_structure(self.md_file)
                    
                    assert isinstance(result, dict)
                    assert 'file_path' in result
                    assert 'file_type' in result
                    mock_registry.assert_called_once()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_analyze_doc_structure_rst(self, mock_registry):
        """Test analyze_doc_structure for RST file."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {"sections": 2}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.rst_file, 'w') as f:
            f.write("Title\n=====\n\nSection\n-------\n")
        
        with patch('doc_validation_server.tools._extract_headings_from_results') as mock_extract:
            with patch('doc_validation_server.tools._calculate_word_count') as mock_count:
                with patch('doc_validation_server.tools._estimate_reading_time') as mock_time:
                    mock_extract.return_value = []
                    mock_count.return_value = 30
                    mock_time.return_value = "1 min"
                    
                    result = tools.analyze_doc_structure(self.rst_file)
                    
                    assert isinstance(result, dict)
                    assert result['file_type'] == '.rst'
    
    def test_analyze_doc_structure_unsupported(self):
        """Test analyze_doc_structure for unsupported file type."""
        unsupported_file = os.path.join(self.temp_dir.name, "test.pdf")
        
        with open(unsupported_file, 'w') as f:
            f.write("content")
            
        result = tools.analyze_doc_structure(unsupported_file)
        
        assert isinstance(result, dict)
        assert 'error' in result
        assert 'Unsupported file type' in result['error']


class TestSuggestDocImprovements:
    """Test documentation improvement suggestions function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.md_file = os.path.join(self.temp_dir.name, "test.md")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_suggest_doc_improvements_with_issues(self, mock_registry):
        """Test suggest_doc_improvements with validation issues."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {
            "issues": [{"type": "structure", "message": "Missing title"}]
        }
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.md_file, 'w') as f:
            f.write("Content without title\n")
        
        with patch('doc_validation_server.tools._calculate_structure_score') as mock_score:
            with patch('doc_validation_server.tools._extract_docstring_suggestions') as mock_doc:
                with patch('doc_validation_server.tools._extract_structure_suggestions') as mock_struct:
                    with patch('doc_validation_server.tools._extract_link_suggestions') as mock_link:
                        mock_score.return_value = 60.0
                        mock_doc.return_value = []
                        mock_struct.return_value = [{"suggestion": "Add title"}]
                        mock_link.return_value = []
                        
                        result = tools.suggest_doc_improvements(self.md_file)
                        
                        assert isinstance(result, dict)
                        assert 'file_path' in result
                        assert 'total_suggestions' in result
                        assert 'suggestions' in result
                        assert 'priority_suggestions' in result
                        mock_registry.assert_called_once()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_suggest_doc_improvements_perfect_score(self, mock_registry):
        """Test suggest_doc_improvements with perfect structure."""
        mock_validator = Mock()
        mock_validator.validate.return_value = {"issues": []}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.md_file, 'w') as f:
            f.write("# Perfect Title\n\nGood content.\n")
        
        with patch('doc_validation_server.tools._calculate_structure_score') as mock_score:
            with patch('doc_validation_server.tools._extract_docstring_suggestions') as mock_doc:
                with patch('doc_validation_server.tools._extract_structure_suggestions') as mock_struct:
                    with patch('doc_validation_server.tools._extract_link_suggestions') as mock_link:
                        mock_score.return_value = 95.0
                        mock_doc.return_value = []
                        mock_struct.return_value = []
                        mock_link.return_value = []
                        
                        result = tools.suggest_doc_improvements(self.md_file)
                        
                        assert result['total_suggestions'] == 0
                        assert len(result['suggestions']) == 0


class TestFormatDocstrings:
    """Test docstring formatting function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.py_file = os.path.join(self.temp_dir.name, "test.py")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_format_docstrings_with_registry(self, mock_registry):
        """Test format_docstrings using registry."""
        mock_validator = Mock()
        mock_validator.format.return_value = {"formatted": 5, "updated_content": "formatted code"}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    """test function"""\n    pass\n')
            
        result = tools.format_docstrings(self.py_file)
        
        mock_registry.assert_called_once()
        mock_registry.return_value.get_validator.assert_called_with('docstring')
        mock_validator.format.assert_called_once_with(self.py_file, style="google")
        
        assert result == {"formatted": 5, "updated_content": "formatted code"}
    
    @patch('doc_validation_server.tools.get_registry')
    def test_format_docstrings_with_style(self, mock_registry):
        """Test format_docstrings with custom style."""
        mock_validator = Mock()
        mock_validator.format.return_value = {"style": "numpy"}
        mock_registry.return_value.get_validator.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.format_docstrings(self.py_file, style="numpy")
        
        mock_validator.format.assert_called_once_with(self.py_file, style="numpy")
        assert result == {"style": "numpy"}
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.DocstringValidator')
    def test_format_docstrings_fallback(self, mock_docstring_class, mock_registry):
        """Test format_docstrings fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_validator = Mock()
        mock_validator.format.return_value = {"status": "fallback"}
        mock_docstring_class.return_value = mock_validator
        
        with open(self.py_file, 'w') as f:
            f.write('def test():\n    pass\n')
            
        result = tools.format_docstrings(self.py_file)
        
        mock_docstring_class.assert_called_once()
        mock_validator.format.assert_called_once_with(self.py_file, style="google")
        
        assert result == {"status": "fallback"}


class TestStandardizeDocFormat:
    """Test documentation format standardization function."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('doc_validation_server.tools.get_registry')
    def test_standardize_doc_format_with_registry(self, mock_registry):
        """Test standardize_doc_format using registry."""
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"total_files": 10}
        mock_registry.return_value.get_validator.return_value = mock_analyzer
        
        with patch('doc_validation_server.tools._estimate_standardization_effort') as mock_effort:
            mock_effort.return_value = "Medium"
            
            result = tools.standardize_doc_format(self.temp_dir.name)
            
            mock_registry.assert_called_once()
            mock_registry.return_value.get_validator.assert_called_with('coverage_analyzer')
            mock_analyzer.validate.assert_called_once_with(self.temp_dir.name)
            mock_effort.assert_called_once()
            
            assert isinstance(result, dict)
            assert 'directory_path' in result
            assert 'target_style' in result
    
    @patch('doc_validation_server.tools.get_registry')
    def test_standardize_doc_format_with_style(self, mock_registry):
        """Test standardize_doc_format with custom style."""
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"style": "numpy"}
        mock_registry.return_value.get_validator.return_value = mock_analyzer
        
        with patch('doc_validation_server.tools._estimate_standardization_effort') as mock_effort:
            mock_effort.return_value = "High"
            
            result = tools.standardize_doc_format(self.temp_dir.name, style="numpy")
            
            assert result['target_style'] == "numpy"
    
    @patch('doc_validation_server.tools.get_registry')
    @patch('doc_validation_server.tools.CoverageAnalyzer')
    def test_standardize_doc_format_fallback(self, mock_coverage_class, mock_registry):
        """Test standardize_doc_format fallback when registry fails."""
        mock_registry.return_value.get_validator.return_value = None
        
        mock_analyzer = Mock()
        mock_analyzer.validate.return_value = {"status": "fallback"}
        mock_coverage_class.return_value = mock_analyzer
        
        with patch('doc_validation_server.tools._estimate_standardization_effort') as mock_effort:
            mock_effort.return_value = "Low"
            
            result = tools.standardize_doc_format(self.temp_dir.name)
            
            mock_coverage_class.assert_called_once()
            mock_analyzer.validate.assert_called_once_with(self.temp_dir.name)
            
            assert isinstance(result, dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])