#!/usr/bin/env python3
"""
Extended test suite for code-graph server tools.py
Tests for advanced analysis features and quality metrics
"""

import pytest
import tempfile
import os
import ast
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_graph_server import tools
from code_graph_server.models import SymbolHit


class TestCodeIndexerEmbeddingModel:
    """Test embedding model loading and semantic search."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @patch('code_graph_server.tools._check_sentrans', return_value=False)
    def test_load_embedding_model_not_available(self, mock_check):
        """Test loading embedding model when SentenceTransformers is not available."""
        result = self.indexer._load_embedding_model()
        
        assert result == False
        assert self.indexer.embedding_model is None
        mock_check.assert_called_once()
    
    @patch('code_graph_server.tools._check_sentrans', return_value=True)
    def test_load_embedding_model_already_loading(self, mock_check):
        """Test loading embedding model when already in progress."""
        self.indexer._embedding_loading = True
        
        result = self.indexer._load_embedding_model()
        
        assert result == False
        mock_check.assert_not_called()
    
    @patch('code_graph_server.tools._check_sentrans', return_value=True)
    def test_load_embedding_model_already_loaded(self, mock_check):
        """Test loading embedding model when already loaded."""
        self.indexer.embedding_model = Mock()
        
        result = self.indexer._load_embedding_model()
        
        assert result == True
        mock_check.assert_not_called()
    
    @patch('code_graph_server.tools._check_sentrans', return_value=True)
    @patch('sentence_transformers.SentenceTransformer')
    def test_load_embedding_model_successful(self, mock_transformer, mock_check):
        """Test successful embedding model loading."""
        mock_model = Mock()
        mock_transformer.return_value = mock_model
        
        result = self.indexer._load_embedding_model()
        
        assert result == True
        assert self.indexer.embedding_model == mock_model
        mock_transformer.assert_called_once_with("all-MiniLM-L6-v2")
    
    @patch('code_graph_server.tools._check_sentrans', return_value=True)
    @patch('sentence_transformers.SentenceTransformer', side_effect=Exception("Load failed"))
    def test_load_embedding_model_failed(self, mock_transformer, mock_check):
        """Test failed embedding model loading."""
        result = self.indexer._load_embedding_model()
        
        assert result == False
        assert self.indexer.embedding_model is None
    
    def test_search_semantic_no_model(self):
        """Test semantic search without loaded embedding model."""
        with patch.object(self.indexer, '_load_embedding_model', return_value=False):
            results = self.indexer.search_semantic("test query")
            
            assert results == []
    
    def test_search_semantic_empty_index(self):
        """Test semantic search with empty semantic index."""
        with patch.object(self.indexer, '_load_embedding_model', return_value=True):
            self.indexer.embedding_model = Mock()
            self.indexer.semantic_index = []
            
            results = self.indexer.search_semantic("test query")
            
            assert results == []


class TestCodeIndexerDependencyAnalysis:
    """Test dependency analysis functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
        # Create test files with imports
        self.file1 = os.path.join(self.temp_dir.name, "module1.py")
        with open(self.file1, 'w') as f:
            f.write("""
import os
import sys
from pathlib import Path
from module2 import helper_function
""")
        
        self.file2 = os.path.join(self.temp_dir.name, "module2.py")
        with open(self.file2, 'w') as f:
            f.write("""
import json
from module1 import some_function

def helper_function():
    pass
""")
        
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        # Mock the indexed_files method to return our test files
        self.indexer.indexed_files = Mock(return_value=[self.file1, self.file2])
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_get_dependency_analysis_successful(self):
        """Test successful dependency analysis."""
        result = self.indexer.get_dependency_analysis()
        
        assert isinstance(result, str)
        # Parse the string result to check contents
        assert "total_files" in result
        assert "dependencies_by_file" in result
        assert "circular_dependencies" in result
        assert "most_imported_modules" in result
    
    def test_get_most_imported_modules(self):
        """Test getting most imported modules."""
        imports_by_file = {
            "/file1.py": {"os", "sys", "json"},
            "/file2.py": {"os", "pathlib", "json"},
            "/file3.py": {"os", "typing"}
        }
        
        result = self.indexer._get_most_imported_modules(imports_by_file)
        
        assert isinstance(result, list)
        assert len(result) <= 10  # Top 10 limit
        # Check that os is highly ranked (appears 3 times)
        module_names = [item[0] for item in result]
        assert "os" in module_names


class TestCodeIndexerQualityAnalysis:
    """Test code quality analysis functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
        # Create test file with various code patterns
        self.py_file = os.path.join(self.temp_dir.name, "quality_test.py")
        with open(self.py_file, 'w') as f:
            f.write("""
def simple_function():
    '''Simple function with docstring.'''
    return 42

def complex_function(a, b, c, d, e, f, g):  # Too many parameters
    # Missing docstring
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    if e > 0:  # Deep nesting
                        return a + b + c + d + e + f + g
    return 0

class DocumentedClass:
    '''This class has documentation.'''
    pass

class UndocumentedClass:
    pass
""")
        
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @pytest.mark.asyncio
    async def test_get_quality_report(self):
        """Test comprehensive quality report generation."""
        await self.indexer.build_index()
        
        result = self.indexer.get_quality_report()
        
        assert isinstance(result, str)
        assert "total_symbols" in result
        assert "total_files" in result
        assert "complexity_metrics" in result
        assert "code_smells" in result
        assert "documentation_coverage" in result
        assert "function_metrics" in result
    
    @pytest.mark.asyncio
    async def test_analyze_complexity(self):
        """Test complexity analysis."""
        await self.indexer.build_index()
        
        complexity_data = self.indexer._analyze_complexity()
        
        assert isinstance(complexity_data, dict)
        assert "low" in complexity_data
        assert "medium" in complexity_data
        assert "high" in complexity_data
        assert "functions" in complexity_data
        assert isinstance(complexity_data["functions"], list)
    
    def test_calculate_cyclomatic_complexity_simple(self):
        """Test cyclomatic complexity calculation for simple function."""
        # Create a simple function AST node
        source = "def simple():\n    return 42"
        tree = ast.parse(source)
        func_node = tree.body[0]
        
        complexity = self.indexer._calculate_cyclomatic_complexity(func_node)
        
        assert complexity == 1  # Base complexity
    
    def test_calculate_cyclomatic_complexity_with_conditions(self):
        """Test cyclomatic complexity calculation with conditions."""
        source = """
def complex_func():
    if True:
        for i in range(10):
            while i > 0:
                try:
                    break
                except:
                    continue
    return 42
"""
        tree = ast.parse(source)
        func_node = tree.body[0]
        
        complexity = self.indexer._calculate_cyclomatic_complexity(func_node)
        
        assert complexity > 1  # Should have increased complexity
    
    @pytest.mark.asyncio
    async def test_detect_code_smells(self):
        """Test code smell detection."""
        await self.indexer.build_index()
        
        smells = self.indexer._detect_code_smells()
        
        assert isinstance(smells, dict)
        assert "long_functions" in smells
        assert "too_many_parameters" in smells
        assert "missing_docstrings" in smells
        assert "deep_nesting" in smells
        
        # Check that our test case triggers some smells
        assert len(smells["too_many_parameters"]) > 0  # complex_function has 7 params
        assert len(smells["missing_docstrings"]) > 0   # complex_function has no docstring
    
    def test_calculate_nesting_depth_simple(self):
        """Test nesting depth calculation for simple code."""
        source = "def simple():\n    return 42"
        tree = ast.parse(source)
        func_node = tree.body[0]
        
        depth = self.indexer._calculate_nesting_depth(func_node)
        
        assert depth == 0  # No nesting
    
    def test_calculate_nesting_depth_nested(self):
        """Test nesting depth calculation for nested code."""
        source = """
def nested():
    if True:
        for i in range(10):
            if i > 5:
                return i
"""
        tree = ast.parse(source)
        func_node = tree.body[0]
        
        depth = self.indexer._calculate_nesting_depth(func_node)
        
        assert depth >= 3  # Should detect the nesting
    
    @pytest.mark.asyncio
    async def test_calculate_documentation_coverage(self):
        """Test documentation coverage calculation."""
        await self.indexer.build_index()
        
        coverage = self.indexer._calculate_documentation_coverage()
        
        assert isinstance(coverage, dict)
        assert "function_coverage" in coverage
        assert "class_coverage" in coverage
        assert "total_functions" in coverage
        assert "documented_functions" in coverage
        assert "total_classes" in coverage
        assert "documented_classes" in coverage
        
        # Check that our test data shows partial coverage
        assert coverage["total_functions"] >= 2
        assert coverage["total_classes"] >= 2
        assert coverage["function_coverage"] < 100  # Not all functions documented
        assert coverage["class_coverage"] >= 30.0   # Should have reasonable coverage
    
    @pytest.mark.asyncio
    async def test_analyze_function_metrics(self):
        """Test function metrics analysis."""
        await self.indexer.build_index()
        
        metrics = self.indexer._analyze_function_metrics()
        
        assert isinstance(metrics, dict)
        assert "average_parameters" in metrics
        assert "average_lines" in metrics
        assert "total_functions" in metrics
        assert "parameter_distribution" in metrics
        assert "length_distribution" in metrics
        
        # Check parameter distribution includes our test cases
        param_dist = metrics["parameter_distribution"]
        assert param_dist["6+"] > 0  # complex_function has 7 parameters


class TestCodeIndexerComplexityHotspots:
    """Test complexity hotspot identification."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
        # Create file with complexity hotspot
        self.py_file = os.path.join(self.temp_dir.name, "hotspot_test.py")
        with open(self.py_file, 'w') as f:
            f.write("""
def simple_function():
    return 42

def complex_hotspot(a, b, c, d, e, f, g, h):
    # This function will be a hotspot: many params, high complexity, deep nesting
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    if e > 0:
                        if f > 0:
                            while g > 0:
                                for i in range(h):
                                    try:
                                        if i % 2 == 0:
                                            continue
                                        else:
                                            break
                                    except:
                                        pass
                                g -= 1
                            return a + b + c + d + e + f + g + h
    return 0
""")
        
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @pytest.mark.asyncio
    async def test_get_complexity_hotspots(self):
        """Test complexity hotspot identification."""
        await self.indexer.build_index()
        
        result = self.indexer.get_complexity_hotspots()
        
        assert isinstance(result, str)
        assert "total_hotspots" in result
        assert "critical_hotspots" in result
        assert "hotspots" in result
    
    def test_get_refactoring_recommendations(self):
        """Test getting refactoring recommendations."""
        recommendations = self.indexer._get_refactoring_recommendations(
            complexity=15,  # High complexity
            lines=60,       # Long function
            nesting=6,      # Deep nesting
            params=8        # Many parameters
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) == 4  # Should have all 4 recommendations
        assert any("complexity" in rec for rec in recommendations)
        assert any("smaller functions" in rec for rec in recommendations)
        assert any("nesting depth" in rec for rec in recommendations)
        assert any("parameter object" in rec for rec in recommendations)


class TestCodeIndexerStopMethod:
    """Test CodeIndexer stop functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @pytest.mark.asyncio
    async def test_stop_no_index_task(self):
        """Test stop when no indexing task is running."""
        await self.indexer.stop()
        # Should complete without error
        assert True
    
    @pytest.mark.asyncio
    async def test_stop_with_index_task(self):
        """Test stop with running indexing task."""
        import asyncio
        # Start indexing task
        self.indexer.index_task = asyncio.create_task(asyncio.sleep(1))
        
        # Stop should cancel the task
        try:
            await self.indexer.stop()
        except asyncio.CancelledError:
            pass  # This is expected behavior
        
        assert self.indexer.index_task.cancelled()


class TestVisitorClasses:
    """Test AST visitor classes."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_symbol_visitor(self):
        """Test SymbolVisitor functionality."""
        source = """
def test_function():
    pass

class TestClass:
    def method(self):
        pass
"""
        tree = ast.parse(source)
        visitor = tools.SymbolVisitor("/test/file.py")
        visitor.visit(tree)
        
        assert "test_function" in visitor.symbols
        assert "TestClass" in visitor.symbols
        assert visitor.symbols["test_function"]["type"] == "function"
        assert visitor.symbols["TestClass"]["type"] == "class"
        assert visitor.symbols["test_function"]["file_path"] == "/test/file.py"
    
    def test_reference_visitor(self):
        """Test ReferenceVisitor functionality."""
        source = """
import target_symbol
from module import target_symbol as alias

def test():
    target_symbol()
    x = target_symbol
    target_symbol = 42
    obj.target_symbol()
"""
        tree = ast.parse(source)
        source_lines = source.split('\n')
        visitor = tools.ReferenceVisitor("target_symbol", "/test/file.py", source_lines)
        visitor.visit(tree)
        
        assert len(visitor.references) > 0
        
        # Check reference types
        ref_types = [ref.reference_type for ref in visitor.references]
        assert "import" in ref_types
        assert "call" in ref_types
        assert "read" in ref_types
        assert "write" in ref_types


if __name__ == "__main__":
    pytest.main([__file__, "-v"])