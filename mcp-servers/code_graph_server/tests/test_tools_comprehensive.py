#!/usr/bin/env python3
"""
Comprehensive test suite for code-graph server tools.py
Target: 70%+ coverage for Phase 3
"""

import pytest
import tempfile
import os
import asyncio
import ast
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_graph_server import tools
from code_graph_server.models import IndexStatus, MermaidGraph, Reference, SymbolDefinition, SymbolHit


class TestCodeIndexerInitialization:
    """Test CodeIndexer initialization and basic setup."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = self.temp_dir.name
        self.cache_dir = os.path.join(self.temp_dir.name, "cache")
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_indexer_initialization_basic(self):
        """Test basic CodeIndexer initialization."""
        indexer = tools.CodeIndexer(self.project_root)
        
        assert indexer.project_root == self.project_root
        assert isinstance(indexer.symbol_index, dict)  # May load from cache
        assert isinstance(indexer.semantic_index, list)  # May load from cache
        assert indexer.status == "idle"
        assert indexer.last_updated == "Never"
        assert indexer.embedding_model is None
        assert indexer.index_task is None
    
    def test_indexer_initialization_with_cache_dir(self):
        """Test CodeIndexer initialization with custom cache directory."""
        indexer = tools.CodeIndexer(self.project_root, cache_dir=self.cache_dir)
        
        assert indexer.project_root == self.project_root
        assert indexer.cache_dir == self.cache_dir
        assert os.path.exists(self.cache_dir)
    
    def test_indexer_initialization_default_cache_dir(self):
        """Test CodeIndexer initialization with default cache directory."""
        indexer = tools.CodeIndexer(self.project_root)
        
        expected_cache = os.path.join(
            os.path.expanduser("~"), ".cline", "cache", "code_graph_server"
        )
        assert indexer.cache_dir == expected_cache


class TestSentenceTransformersCheck:
    """Test SentenceTransformers availability checking."""
    
    @patch('code_graph_server.tools.SENTRANS_AVAILABLE', None)
    def test_check_sentrans_available(self):
        """Test _check_sentrans when dependencies are available."""
        with patch('builtins.__import__', side_effect=lambda name, *args, **kwargs: Mock()):
            result = tools._check_sentrans()
            assert result == True
            assert tools.SENTRANS_AVAILABLE == True
    
    @patch('code_graph_server.tools.SENTRANS_AVAILABLE', None)
    def test_check_sentrans_unavailable(self):
        """Test _check_sentrans when dependencies are unavailable."""
        with patch('builtins.__import__', side_effect=ImportError("Module not found")):
            result = tools._check_sentrans()
            assert result == False
            assert tools.SENTRANS_AVAILABLE == False
    
    @patch('code_graph_server.tools.SENTRANS_AVAILABLE', True)
    def test_check_sentrans_cached_true(self):
        """Test _check_sentrans with cached True value."""
        result = tools._check_sentrans()
        assert result == True
    
    @patch('code_graph_server.tools.SENTRANS_AVAILABLE', False)
    def test_check_sentrans_cached_false(self):
        """Test _check_sentrans with cached False value."""
        result = tools._check_sentrans()
        assert result == False


class TestCallGraphAnalyzer:
    """Test CallGraphAnalyzer functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        
        # Create mock symbol index
        self.symbol_index = {
            "test_function": [{
                "node": Mock(spec=ast.FunctionDef),
                "file_path": "/test/file.py",
                "type": "function"
            }],
            "test_class": [{
                "node": Mock(spec=ast.ClassDef),
                "file_path": "/test/file.py", 
                "type": "class"
            }]
        }
        
        self.analyzer = tools.CallGraphAnalyzer(self.symbol_index)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_generate_call_graph_symbol_not_found(self):
        """Test call graph generation for non-existent symbol."""
        result = self.analyzer.generate_call_graph("nonexistent", "downstream")
        
        assert isinstance(result, MermaidGraph)
        assert "Symbol 'nonexistent' not found in index" in result.graph_string
        assert "graph TD" in result.graph_string
    
    def test_generate_call_graph_non_function_symbol(self):
        """Test call graph generation for non-function symbol."""
        result = self.analyzer.generate_call_graph("test_class", "downstream")
        
        assert isinstance(result, MermaidGraph)
        assert "Call graph for 'test_class' not supported for non-function types" in result.graph_string
    
    @patch.object(tools.CallGraphAnalyzer, '_analyze_downstream_calls')
    def test_generate_call_graph_downstream(self, mock_downstream):
        """Test downstream call graph generation."""
        mock_downstream.return_value = {"called_func1", "called_func2"}
        
        result = self.analyzer.generate_call_graph("test_function", "downstream")
        
        assert isinstance(result, MermaidGraph)
        assert "test_function --> called_func1" in result.graph_string
        assert "test_function --> called_func2" in result.graph_string
        mock_downstream.assert_called_once()
    
    @patch.object(tools.CallGraphAnalyzer, '_analyze_upstream_calls')
    def test_generate_call_graph_upstream(self, mock_upstream):
        """Test upstream call graph generation."""
        mock_upstream.return_value = {"caller_func1", "caller_func2"}
        
        result = self.analyzer.generate_call_graph("test_function", "upstream")
        
        assert isinstance(result, MermaidGraph)
        assert "caller_func1 --> test_function" in result.graph_string
        assert "caller_func2 --> test_function" in result.graph_string
        mock_upstream.assert_called_once()


class TestClassHierarchyAnalyzer:
    """Test ClassHierarchyAnalyzer functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        # Create mock AST nodes
        self.mock_class_node = Mock(spec=ast.ClassDef)
        self.mock_class_node.bases = [Mock(spec=ast.Name)]
        self.mock_class_node.bases[0].id = "BaseClass"
        
        self.symbol_index = {
            "TestClass": [{
                "node": self.mock_class_node,
                "file_path": "/test/file.py",
                "type": "class"
            }],
            "NonClass": [{
                "node": Mock(spec=ast.FunctionDef),
                "file_path": "/test/file.py",
                "type": "function"
            }]
        }
        
        self.analyzer = tools.ClassHierarchyAnalyzer(self.symbol_index)
    
    def test_generate_hierarchy_graph_class_not_found(self):
        """Test hierarchy generation for non-existent class."""
        result = self.analyzer.generate_hierarchy_graph("NonexistentClass")
        
        assert isinstance(result, MermaidGraph)
        assert "Class 'NonexistentClass' not found in index" in result.graph_string
    
    def test_generate_hierarchy_graph_not_a_class(self):
        """Test hierarchy generation for non-class symbol."""
        result = self.analyzer.generate_hierarchy_graph("NonClass")
        
        assert isinstance(result, MermaidGraph)
        assert "'NonClass' is not a class or not found as a class definition" in result.graph_string
    
    @patch.object(tools.ClassHierarchyAnalyzer, '_find_subclasses')
    def test_generate_hierarchy_graph_with_relationships(self, mock_subclasses):
        """Test hierarchy generation with parent/child relationships."""
        mock_subclasses.return_value = {"ChildClass1", "ChildClass2"}
        
        result = self.analyzer.generate_hierarchy_graph("TestClass")
        
        assert isinstance(result, MermaidGraph)
        assert "BaseClass --> TestClass" in result.graph_string
        assert "TestClass --> ChildClass1" in result.graph_string
        assert "TestClass --> ChildClass2" in result.graph_string
        mock_subclasses.assert_called_once_with("TestClass")
    
    def test_find_class_definition_found(self):
        """Test finding existing class definition."""
        result = self.analyzer._find_class_definition("TestClass")
        
        assert result is not None
        assert result["type"] == "class"
        assert result["file_path"] == "/test/file.py"
    
    def test_find_class_definition_not_found(self):
        """Test finding non-existent class definition."""
        # Expect KeyError for non-existent class
        with pytest.raises(KeyError):
            result = self.analyzer._find_class_definition("NonexistentClass")
    
    def test_get_parent_classes(self):
        """Test extracting parent classes from AST node."""
        result = self.analyzer._get_parent_classes(self.mock_class_node)
        
        assert result == ["BaseClass"]


class TestCodeIndexerCaching:
    """Test CodeIndexer caching functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cache_dir = os.path.join(self.temp_dir.name, "cache")
        self.indexer = tools.CodeIndexer(self.temp_dir.name, cache_dir=self.cache_dir)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_save_and_load_cache(self):
        """Test cache save and load functionality."""
        test_data = {"test": "data", "number": 42}
        cache_path = os.path.join(self.cache_dir, "test_cache.pkl")
        
        # Save data
        self.indexer._save_cache(test_data, cache_path)
        assert os.path.exists(cache_path)
        
        # Load data
        loaded_data = self.indexer._load_cache(cache_path)
        assert loaded_data == test_data
    
    def test_load_cache_nonexistent_file(self):
        """Test loading cache from non-existent file."""
        nonexistent_path = os.path.join(self.cache_dir, "nonexistent.pkl")
        
        result = self.indexer._load_cache(nonexistent_path)
        assert result is None
    
    def test_load_cache_corrupted_file(self):
        """Test loading corrupted cache file."""
        cache_path = os.path.join(self.cache_dir, "corrupted.pkl")
        
        # Create a corrupted pickle file
        with open(cache_path, 'w') as f:
            f.write("corrupted data")
        
        result = self.indexer._load_cache(cache_path)
        assert result is None  # Should return None on pickle error


class TestCodeIndexerBuildIndex:
    """Test CodeIndexer build_index functionality."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.py_file = os.path.join(self.temp_dir.name, "test.py")
        
        # Create a test Python file
        with open(self.py_file, 'w') as f:
            f.write("""
def test_function():
    '''Test function docstring.'''
    pass

class TestClass:
    '''Test class docstring.'''
    def method(self):
        pass
""")
        
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @pytest.mark.asyncio
    async def test_build_index_in_progress(self):
        """Test build_index when indexing is already in progress."""
        self.indexer.status = "indexing"
        
        result = await self.indexer.build_index()
        
        assert result == "Code indexing is already in progress."
    
    @pytest.mark.asyncio
    async def test_build_index_successful(self):
        """Test successful index building."""
        result = await self.indexer.build_index()
        
        assert "Code indexing completed" in result
        assert self.indexer.status == "idle"
        assert self.indexer.last_updated != "Never"
        assert len(self.indexer.symbol_index) > 0
        
        # Check that symbols were indexed
        assert "test_function" in self.indexer.symbol_index
        assert "TestClass" in self.indexer.symbol_index
    
    @pytest.mark.asyncio
    async def test_index_file_successful(self):
        """Test successful file indexing."""
        await self.indexer._index_file(self.py_file)
        
        assert len(self.indexer.symbol_index) > 0
        assert "test_function" in self.indexer.symbol_index
        assert "TestClass" in self.indexer.symbol_index
    
    @pytest.mark.asyncio
    async def test_index_file_with_syntax_error(self):
        """Test indexing file with syntax errors."""
        bad_file = os.path.join(self.temp_dir.name, "bad.py")
        with open(bad_file, 'w') as f:
            f.write("def invalid syntax:")
        
        # Should not raise exception, just ignore the file
        await self.indexer._index_file(bad_file)
        
        # Symbol index should remain empty or not include bad file symbols
        assert "invalid" not in self.indexer.symbol_index


class TestCodeIndexerUtilityMethods:
    """Test CodeIndexer utility methods."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
        # Set up mock symbol index
        self.indexer.symbol_index = {
            "test_func": [{
                "node": Mock(spec=ast.FunctionDef),
                "file_path": "/test/file1.py",
                "type": "function"
            }],
            "test_class": [{
                "node": Mock(spec=ast.ClassDef),
                "file_path": "/test/file2.py",
                "type": "class"
            }]
        }
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    def test_indexed_files(self):
        """Test getting list of indexed files."""
        files = self.indexer.indexed_files()
        
        assert isinstance(files, list)
        assert "/test/file1.py" in files
        assert "/test/file2.py" in files
        assert len(files) == 2
    
    def test_get_index_status(self):
        """Test getting index status."""
        status = self.indexer.get_index_status()
        
        assert isinstance(status, IndexStatus)
        assert status.status == "idle"
        assert status.files_indexed == 2  # Based on mock symbol_index
        assert status.last_updated == "Never"


class TestSymbolDefinitionAndReferences:
    """Test symbol definition and reference finding."""
    
    def setup_method(self):
        """Setup for each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.py_file = os.path.join(self.temp_dir.name, "test.py")
        
        # Create test file with function and docstring
        with open(self.py_file, 'w') as f:
            f.write("""
def test_function(param1, param2):
    '''Test function docstring.'''
    return param1 + param2

def caller_function():
    result = test_function(1, 2)
    return result
""")
        
        self.indexer = tools.CodeIndexer(self.temp_dir.name)
        
    def teardown_method(self):
        """Cleanup after each test."""
        self.temp_dir.cleanup()
    
    @pytest.mark.asyncio 
    async def test_get_symbol_definition_found(self):
        """Test getting symbol definition for existing symbol."""
        await self.indexer.build_index()
        
        definition = self.indexer.get_symbol_definition("test_function")
        
        assert isinstance(definition, SymbolDefinition)
        assert definition.file_path.endswith("test.py")  # Check file name ends correctly
        assert "def test_function" in definition.signature
        assert "test function" in definition.docstring.lower()
        assert "def test_function" in definition.code_block
    
    def test_get_symbol_definition_not_found(self):
        """Test getting symbol definition for non-existent symbol."""
        definition = self.indexer.get_symbol_definition("nonexistent")
        
        assert definition is None
    
    @pytest.mark.asyncio
    async def test_find_references(self):
        """Test finding references to a symbol."""
        await self.indexer.build_index()
        
        references = self.indexer.find_references("test_function")
        
        assert isinstance(references, list)
        assert len(references) >= 1  # Should find at least the call in caller_function
        
        # Check that we found a reference
        ref_types = [ref.reference_type for ref in references]
        assert "call" in ref_types


if __name__ == "__main__":
    pytest.main([__file__, "-v"])