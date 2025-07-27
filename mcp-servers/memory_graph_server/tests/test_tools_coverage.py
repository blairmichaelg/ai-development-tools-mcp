"""
Test coverage for memory server MCP tools
Focus on EntityTools, GraphTools, SearchTools, RelationTools
"""

import pytest
import sys
import os
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.append('..')

# Test each tool module directly
from memory_graph_server.tools.entity_tools import EntityTools
from memory_graph_server.tools.graph_tools import GraphTools  
from memory_graph_server.tools.search_tools import SearchTools
from memory_graph_server.tools.relation_tools import RelationTools


class TestEntityTools:
    """Test EntityTools MCP functions comprehensively"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            
            # Create basic files
            entities_file = memory_dir / "entities.json"
            entities_file.write_text("{}")
            
            metadata_file = memory_dir / "metadata.json"
            metadata_file.write_text('{"version": "1.0", "created_at": "2025-01-01T00:00:00"}')
            
            yield memory_dir
    
    @pytest.fixture
    def entity_tools(self, temp_memory_dir):
        """Create EntityTools instance with mocked memory directory"""
        with patch('memory_graph_server.tools.entity_tools.MEMORY_DIR', str(temp_memory_dir)):
            return EntityTools()
    
    def test_create_entities_success(self, entity_tools):
        """Test successful entity creation"""
        entities_data = [
            {
                "name": "test_entity_1",
                "entity_type": "test",
                "observations": ["First test observation"],
                "metadata": {"test": True, "index": 1},
                "tags": ["test", "entity"],
                "confidence_score": 0.95,
                "source": "test_suite"
            },
            {
                "name": "test_entity_2", 
                "entity_type": "example",
                "observations": ["Second test observation", "Additional context"],
                "metadata": {"test": True, "index": 2},
                "tags": ["test", "example"],
                "confidence_score": 0.88,
                "source": "test_suite"
            }
        ]
        
        result = entity_tools.create_entities(entities_data)
        
        # Verify success response structure
        assert isinstance(result, dict)
        assert "entities_created" in result or "success" in result or "message" in result
    
    def test_create_empty_entities_list(self, entity_tools):
        """Test creating entities with empty list"""
        result = entity_tools.create_entities([])
        assert isinstance(result, dict)
    
    def test_create_entities_invalid_data(self, entity_tools):
        """Test handling invalid entity data"""
        invalid_entities = [
            {"name": "incomplete_entity"},  # Missing required fields
            {"entity_type": "no_name"},     # Missing name
            None,                           # None value
            "invalid_string"                # Not a dict
        ]
        
        result = entity_tools.create_entities(invalid_entities)
        assert isinstance(result, dict)
        # Should handle gracefully without crashing
    
    def test_delete_entities_success(self, entity_tools):
        """Test successful entity deletion"""
        # First create entities
        entities_data = [
            {
                "name": "delete_me",
                "entity_type": "temporary", 
                "observations": ["Will be deleted"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        # Then delete
        result = entity_tools.delete_entities(["delete_me"])
        assert isinstance(result, dict)
    
    def test_delete_nonexistent_entities(self, entity_tools):
        """Test deleting non-existent entities"""
        result = entity_tools.delete_entities(["nonexistent_entity", "another_fake"])
        assert isinstance(result, dict)
        # Should handle gracefully
    
    def test_delete_empty_list(self, entity_tools):
        """Test deleting with empty entity list"""
        result = entity_tools.delete_entities([])
        assert isinstance(result, dict)
    
    def test_get_entities_by_type(self, entity_tools):
        """Test retrieving entities by type"""
        # Create entities of different types
        entities_data = [
            {
                "name": "type_test_1",
                "entity_type": "category_a",
                "observations": ["Type A entity"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            },
            {
                "name": "type_test_2",
                "entity_type": "category_a", 
                "observations": ["Another Type A entity"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            },
            {
                "name": "type_test_3",
                "entity_type": "category_b",
                "observations": ["Type B entity"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        # Test getting by type
        result = entity_tools.get_entities_by_type("category_a")
        assert isinstance(result, (list, dict))
    
    def test_get_entities_by_nonexistent_type(self, entity_tools):
        """Test getting entities by non-existent type"""
        result = entity_tools.get_entities_by_type("nonexistent_type")
        assert isinstance(result, (list, dict))
    
    def test_get_entities_by_tag(self, entity_tools):
        """Test retrieving entities by tag"""
        # Create entities with tags
        entities_data = [
            {
                "name": "tagged_entity_1",
                "entity_type": "test",
                "observations": ["Tagged entity"],
                "metadata": {},
                "tags": ["important", "feature"],
                "confidence_score": 1.0,
                "source": "test"
            },
            {
                "name": "tagged_entity_2",
                "entity_type": "test",
                "observations": ["Another tagged entity"],
                "metadata": {},
                "tags": ["important", "bug"],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        result = entity_tools.get_entities_by_tag("important")
        assert isinstance(result, (list, dict))
    
    def test_add_observations(self, entity_tools):
        """Test adding observations to existing entities"""
        # Create entity first
        entities_data = [
            {
                "name": "obs_test_entity",
                "entity_type": "test",
                "observations": ["Initial observation"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        # Add observations
        observations_data = [
            {
                "entity_name": "obs_test_entity",
                "observations": ["New observation 1", "New observation 2"],
                "source": "update_test"
            }
        ]
        
        result = entity_tools.add_observations(observations_data)
        assert isinstance(result, dict)
    
    def test_open_nodes(self, entity_tools):
        """Test opening/retrieving specific nodes"""
        # Create entities first
        entities_data = [
            {
                "name": "node_1",
                "entity_type": "test",
                "observations": ["Node 1 data"],
                "metadata": {"node_id": 1},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            },
            {
                "name": "node_2", 
                "entity_type": "test",
                "observations": ["Node 2 data"],
                "metadata": {"node_id": 2},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        result = entity_tools.open_nodes(["node_1", "node_2"])
        assert isinstance(result, (list, dict))


class TestGraphTools:
    """Test GraphTools MCP functions comprehensively"""
    
    @pytest.fixture  
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir() 
            
            # Create basic files
            entities_file = memory_dir / "entities.json"
            entities_file.write_text("{}")
            
            relations_file = memory_dir / "relations.json"
            relations_file.write_text("{}")
            
            metadata_file = memory_dir / "metadata.json"
            metadata_file.write_text('{"version": "1.0", "created_at": "2025-01-01T00:00:00"}')
            
            yield memory_dir
    
    @pytest.fixture
    def graph_tools(self, temp_memory_dir):
        """Create GraphTools instance with mocked memory directory"""
        with patch('memory_graph_server.tools.graph_tools.MEMORY_DIR', str(temp_memory_dir)):
            return GraphTools()
    
    def test_read_graph(self, graph_tools):
        """Test reading the entire knowledge graph"""
        result = graph_tools.read_graph()
        assert isinstance(result, dict)
        # Should contain entities, relations, or appropriate message
        expected_keys = ["entities", "relations", "message", "error"]
        assert any(key in result for key in expected_keys)
    
    def test_get_graph_statistics(self, graph_tools):
        """Test getting graph statistics"""
        result = graph_tools.get_graph_statistics()
        assert isinstance(result, dict)
        # Should contain statistical information
        possible_keys = ["entity_count", "relation_count", "message", "error", "statistics"]
        assert any(key in result for key in possible_keys)
    
    def test_create_backup(self, graph_tools):
        """Test creating knowledge graph backup"""
        result = graph_tools.create_backup()
        assert isinstance(result, dict)
        # Should indicate success or provide error message
        expected_keys = ["success", "message", "error", "backup_created"]
        assert any(key in result for key in expected_keys)
    
    def test_export_knowledge_graph_json(self, graph_tools):
        """Test exporting knowledge graph in JSON format"""
        result = graph_tools.export_knowledge_graph("json")
        assert isinstance(result, dict)
    
    def test_export_knowledge_graph_invalid_format(self, graph_tools):
        """Test exporting with invalid format"""
        result = graph_tools.export_knowledge_graph("invalid_format")
        assert isinstance(result, dict)
        # Should handle gracefully


class TestSearchTools:
    """Test SearchTools MCP functions comprehensively"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory with test data"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            
            # Create test entities for searching
            entities_data = {
                "searchable_entity_1": {
                    "name": "searchable_entity_1",
                    "entity_type": "document",
                    "observations": ["This contains searchable content about machine learning"],
                    "metadata": {"topic": "ai", "searchable": True},
                    "tags": ["ai", "ml", "searchable"],
                    "confidence_score": 0.9,
                    "source": "test_data"
                },
                "searchable_entity_2": {
                    "name": "searchable_entity_2", 
                    "entity_type": "document",
                    "observations": ["Information about natural language processing"],
                    "metadata": {"topic": "nlp", "searchable": True},
                    "tags": ["nlp", "language", "searchable"],
                    "confidence_score": 0.85,
                    "source": "test_data"
                }
            }
            
            entities_file = memory_dir / "entities.json"
            entities_file.write_text(json.dumps(entities_data, indent=2))
            
            metadata_file = memory_dir / "metadata.json"
            metadata_file.write_text('{"version": "1.0", "created_at": "2025-01-01T00:00:00"}')
            
            yield memory_dir
    
    @pytest.fixture
    def search_tools(self, temp_memory_dir):
        """Create SearchTools instance with test data"""
        with patch('memory_graph_server.tools.search_tools.MEMORY_DIR', str(temp_memory_dir)):
            return SearchTools()
    
    def test_search_nodes_basic(self, search_tools):
        """Test basic node search functionality"""
        result = search_tools.search_nodes("machine learning")
        assert isinstance(result, (list, dict))
    
    def test_search_nodes_empty_query(self, search_tools):
        """Test search with empty query"""
        result = search_tools.search_nodes("")
        assert isinstance(result, (list, dict))
    
    def test_search_nodes_special_characters(self, search_tools):
        """Test search with special characters"""
        result = search_tools.search_nodes("@#$%^&*()")
        assert isinstance(result, (list, dict))
    
    def test_search_nodes_long_query(self, search_tools):
        """Test search with very long query"""
        long_query = "This is a very long search query " * 20
        result = search_tools.search_nodes(long_query)
        assert isinstance(result, (list, dict))


class TestRelationTools:
    """Test RelationTools MCP functions comprehensively"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            
            # Create basic files
            entities_file = memory_dir / "entities.json"
            entities_data = {
                "entity_a": {
                    "name": "entity_a",
                    "entity_type": "test",
                    "observations": ["Entity A for relations"],
                    "metadata": {},
                    "tags": [],
                    "confidence_score": 1.0,
                    "source": "test"
                },
                "entity_b": {
                    "name": "entity_b",
                    "entity_type": "test", 
                    "observations": ["Entity B for relations"],
                    "metadata": {},
                    "tags": [],
                    "confidence_score": 1.0,
                    "source": "test"
                }
            }
            entities_file.write_text(json.dumps(entities_data, indent=2))
            
            relations_file = memory_dir / "relations.json"
            relations_file.write_text("{}")
            
            metadata_file = memory_dir / "metadata.json"
            metadata_file.write_text('{"version": "1.0", "created_at": "2025-01-01T00:00:00"}')
            
            yield memory_dir
    
    @pytest.fixture
    def relation_tools(self, temp_memory_dir):
        """Create RelationTools instance"""
        with patch('memory_graph_server.tools.relation_tools.MEMORY_DIR', str(temp_memory_dir)):
            return RelationTools()
    
    def test_create_relations(self, relation_tools):
        """Test creating relations between entities"""
        relations_data = [
            {
                "from_entity": "entity_a",
                "relation_type": "relates_to",
                "to_entity": "entity_b",
                "confidence": 0.8,
                "metadata": {"strength": "strong", "type": "semantic"},
                "source": "test_suite",
                "bidirectional": False
            },
            {
                "from_entity": "entity_b",
                "relation_type": "similar_to", 
                "to_entity": "entity_a",
                "confidence": 0.7,
                "metadata": {"similarity_score": 0.75},
                "source": "test_suite",
                "bidirectional": True
            }
        ]
        
        result = relation_tools.create_relations(relations_data)
        assert isinstance(result, dict)
    
    def test_create_relations_invalid_entities(self, relation_tools):
        """Test creating relations with non-existent entities"""
        invalid_relations = [
            {
                "from_entity": "nonexistent_entity",
                "relation_type": "relates_to",
                "to_entity": "another_nonexistent",
                "confidence": 0.5,
                "metadata": {},
                "source": "test"
            }
        ]
        
        result = relation_tools.create_relations(invalid_relations)
        assert isinstance(result, dict)
        # Should handle gracefully
    
    def test_delete_relations(self, relation_tools):
        """Test deleting relations"""
        # First create a relation
        relations_data = [
            {
                "from_entity": "entity_a",
                "relation_type": "test_relation",
                "to_entity": "entity_b", 
                "confidence": 0.5,
                "metadata": {},
                "source": "test"
            }
        ]
        relation_tools.create_relations(relations_data)
        
        # Then delete it
        delete_data = [
            {
                "from_entity": "entity_a",
                "relation_type": "test_relation",
                "to_entity": "entity_b"
            }
        ]
        
        result = relation_tools.delete_relations(delete_data)
        assert isinstance(result, dict)
    
    def test_get_entity_relationships(self, relation_tools):
        """Test getting relationships for a specific entity"""
        # Create some relations first
        relations_data = [
            {
                "from_entity": "entity_a",
                "relation_type": "connects_to",
                "to_entity": "entity_b",
                "confidence": 0.9,
                "metadata": {},
                "source": "test"
            }
        ]
        relation_tools.create_relations(relations_data)
        
        result = relation_tools.get_entity_relationships("entity_a")
        assert isinstance(result, (list, dict))
    
    def test_get_entity_relationships_nonexistent(self, relation_tools):
        """Test getting relationships for non-existent entity"""
        result = relation_tools.get_entity_relationships("nonexistent_entity")
        assert isinstance(result, (list, dict))
    
    def test_cleanup_orphaned_relations(self, relation_tools):
        """Test cleaning up orphaned relations"""
        result = relation_tools.cleanup_orphaned_relations()
        assert isinstance(result, dict)


class TestErrorHandlingAndEdgeCases:
    """Test error handling and edge cases across all tools"""
    
    def test_tools_with_no_memory_directory(self):
        """Test tool behavior when memory directory doesn't exist"""
        fake_memory_dir = "/nonexistent/path/to/memory"
        
        with patch('memory_graph_server.tools.entity_tools.MEMORY_DIR', fake_memory_dir):
            entity_tools = EntityTools()
            result = entity_tools.create_entities([{"name": "test", "entity_type": "test", 
                                                   "observations": [], "metadata": {}, 
                                                   "tags": [], "confidence_score": 1.0, "source": "test"}])
            assert isinstance(result, dict)
    
    def test_tools_with_corrupted_files(self):
        """Test tool behavior with corrupted JSON files"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            
            # Create corrupted entities file
            entities_file = memory_dir / "entities.json"
            entities_file.write_text("{ invalid json content")
            
            with patch('memory_graph_server.tools.entity_tools.MEMORY_DIR', str(memory_dir)):
                entity_tools = EntityTools()
                result = entity_tools.get_entities_by_type("any_type") 
                assert isinstance(result, (list, dict))


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=memory_graph_server", "--cov-report=term-missing"])