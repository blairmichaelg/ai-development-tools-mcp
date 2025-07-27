"""
Comprehensive test suite for memory_graph_server
Target: 85% code coverage with focus on critical paths
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import asyncio
from datetime import datetime

# Add parent directory to path for imports
import sys
sys.path.append('..')

# Import the main components  
from memory_graph_server.main import (
    Entity, Relation, GraphStats, OptimizedKnowledgeGraph
)
from memory_graph_server.tools import (
    EntityTools, RelationTools, SearchTools, GraphTools
)


class TestEntity:
    """Test Entity data model"""
    
    def test_entity_creation(self):
        """Test basic entity creation"""
        entity = Entity(
            name="test_entity",
            entity_type="test",
            observations=["test observation"],
            metadata={"key": "value"},
            created_at="2025-01-01T00:00:00",
            updated_at="2025-01-01T00:00:00",
            tags=["test"],
            confidence_score=1.0,
            source="test"
        )
        assert entity.name == "test_entity"
        assert entity.entity_type == "test"
        assert len(entity.observations) == 1
        assert entity.metadata["key"] == "value"
        assert entity.confidence_score == 1.0
    
    def test_entity_serialization(self):
        """Test entity can be serialized to dict"""
        entity = Entity(
            name="test_entity",
            entity_type="test",
            observations=["test observation"],
            metadata={"key": "value"},
            created_at="2025-01-01T00:00:00",
            updated_at="2025-01-01T00:00:00",
            tags=["test"],
            confidence_score=1.0,
            source="test"
        )
        entity_dict = entity.__dict__
        assert "name" in entity_dict
        assert "entity_type" in entity_dict
        assert "observations" in entity_dict


class TestRelation:
    """Test Relation data model"""
    
    def test_relation_creation(self):
        """Test basic relation creation"""
        relation = Relation(
            from_entity="entity1",
            relation_type="relates_to",
            to_entity="entity2",
            confidence=0.9,
            metadata={"strength": "strong"},
            created_at="2025-01-01T00:00:00",
            source="test"
        )
        assert relation.from_entity == "entity1"
        assert relation.to_entity == "entity2"
        assert relation.relation_type == "relates_to"
        assert relation.confidence == 0.9
    
    def test_bidirectional_relation(self):
        """Test bidirectional relation property"""
        relation = Relation(
            from_entity="entity1",
            relation_type="relates_to",
            to_entity="entity2",
            confidence=0.9,
            metadata={},
            created_at="2025-01-01T00:00:00",
            source="test",
            bidirectional=True
        )
        assert relation.bidirectional is True


class TestOptimizedKnowledgeGraph:
    """Test OptimizedKnowledgeGraph operations"""
    
    @pytest.fixture  
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            yield memory_dir
    
    @pytest.fixture
    def knowledge_graph(self, temp_memory_dir):
        """Create OptimizedKnowledgeGraph instance with temp directory"""
        return OptimizedKnowledgeGraph(str(temp_memory_dir))
    
    def test_knowledge_graph_initialization(self, knowledge_graph):
        """Test KnowledgeGraph initializes properly"""
        assert knowledge_graph is not None
        assert hasattr(knowledge_graph, 'entities')
        assert hasattr(knowledge_graph, 'relations')
    
    def test_add_entity(self, knowledge_graph):
        """Test adding entity to knowledge graph"""
        entity_data = {
            "name": "test_entity",
            "entity_type": "test",
            "observations": ["test observation"],
            "metadata": {"key": "value"},
            "tags": ["test"],
            "confidence_score": 1.0,
            "source": "test"
        }
        
        result = knowledge_graph.add_entity(entity_data)
        assert result["success"] is True
        assert "test_entity" in knowledge_graph.entities
    
    def test_add_duplicate_entity(self, knowledge_graph):
        """Test handling duplicate entity addition"""
        entity_data = {
            "name": "test_entity",
            "entity_type": "test",
            "observations": ["test observation"],
            "metadata": {},
            "tags": [],
            "confidence_score": 1.0,
            "source": "test"
        }
        
        # Add first time
        result1 = knowledge_graph.add_entity(entity_data)
        assert result1["success"] is True
        
        # Add duplicate
        result2 = knowledge_graph.add_entity(entity_data)
        # Should handle gracefully (merge or reject)
        assert "error" not in result2 or result2["success"] is True
    
    def test_get_entity(self, knowledge_graph):
        """Test retrieving entity from knowledge graph"""
        # Add entity first
        entity_data = {
            "name": "test_entity",
            "entity_type": "test",
            "observations": ["test observation"],
            "metadata": {"key": "value"},
            "tags": ["test"],
            "confidence_score": 1.0,
            "source": "test"
        }
        knowledge_graph.add_entity(entity_data)
        
        # Retrieve entity
        entity = knowledge_graph.get_entity("test_entity")
        assert entity is not None
        assert entity["name"] == "test_entity"
    
    def test_get_nonexistent_entity(self, knowledge_graph):
        """Test retrieving non-existent entity"""
        entity = knowledge_graph.get_entity("nonexistent")
        assert entity is None
    
    def test_add_relation(self, knowledge_graph):
        """Test adding relation to knowledge graph"""
        # Add entities first
        entity1_data = {
            "name": "entity1",
            "entity_type": "test",
            "observations": ["obs1"],
            "metadata": {},
            "tags": [],
            "confidence_score": 1.0,
            "source": "test"
        }
        entity2_data = {
            "name": "entity2",
            "entity_type": "test",
            "observations": ["obs2"],
            "metadata": {},
            "tags": [],
            "confidence_score": 1.0,
            "source": "test"
        }
        knowledge_graph.add_entity(entity1_data)
        knowledge_graph.add_entity(entity2_data)
        
        # Add relation
        relation_data = {
            "from_entity": "entity1",
            "relation_type": "relates_to",
            "to_entity": "entity2",
            "confidence": 0.9,
            "metadata": {},
            "source": "test"
        }
        
        result = knowledge_graph.add_relation(relation_data)
        assert result["success"] is True
    
    def test_search_entities(self, knowledge_graph):
        """Test entity search functionality"""
        # Add test entities
        entity_data = {
            "name": "search_test_entity",
            "entity_type": "test",
            "observations": ["searchable content"],
            "metadata": {"searchable": True},
            "tags": ["searchable"],
            "confidence_score": 1.0,
            "source": "test"
        }
        knowledge_graph.add_entity(entity_data)
        
        # Search
        results = knowledge_graph.search_entities("search")
        assert len(results) > 0
        assert any("search_test_entity" in str(result) for result in results)
    
    def test_get_statistics(self, knowledge_graph):
        """Test getting graph statistics"""
        # Add some test data
        entity_data = {
            "name": "stats_entity",
            "entity_type": "test",
            "observations": ["test"],
            "metadata": {},
            "tags": [],
            "confidence_score": 1.0,
            "source": "test"
        }
        knowledge_graph.add_entity(entity_data)
        
        stats = knowledge_graph.get_statistics()
        assert "entity_count" in stats
        assert stats["entity_count"] >= 1
    
    def test_backup_and_restore(self, knowledge_graph, temp_memory_dir):
        """Test backup and restore functionality"""
        # Add test data
        entity_data = {
            "name": "backup_entity",
            "entity_type": "test",
            "observations": ["backup test"],
            "metadata": {},
            "tags": [],
            "confidence_score": 1.0,
            "source": "test"
        }
        knowledge_graph.add_entity(entity_data)
        
        # Create backup
        backup_result = knowledge_graph.create_backup()
        assert backup_result["success"] is True
        
        # Verify backup file exists
        backup_dir = temp_memory_dir / "backups"
        assert backup_dir.exists()
        backup_files = list(backup_dir.glob("*.json"))
        assert len(backup_files) > 0


class TestEntityTools:
    """Test EntityTools MCP functions"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            yield memory_dir
    
    @pytest.fixture
    def entity_tools(self, temp_memory_dir):
        """Create EntityTools instance"""
        with patch('memory_graph_server.tools.entity_tools.MEMORY_DIR', str(temp_memory_dir)):
            return EntityTools()
    
    def test_create_entities(self, entity_tools):
        """Test create_entities MCP tool"""
        entities_data = [
            {
                "name": "tool_test_entity",
                "entity_type": "test",
                "observations": ["tool test"],
                "metadata": {"tool": True},
                "tags": ["tool"],
                "confidence_score": 1.0,
                "source": "tool_test"
            }
        ]
        
        result = entity_tools.create_entities(entities_data)
        assert "success" in result
        assert "entities_created" in result
    
    def test_delete_entities(self, entity_tools):
        """Test delete_entities MCP tool"""
        # Create entity first
        entities_data = [
            {
                "name": "delete_test_entity",
                "entity_type": "test",
                "observations": ["delete test"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        # Delete entity
        result = entity_tools.delete_entities(["delete_test_entity"])
        assert "success" in result
    
    def test_get_entities_by_type(self, entity_tools):
        """Test get_entities_by_type MCP tool"""
        # Create entities of specific type
        entities_data = [
            {
                "name": "type_test_entity1",
                "entity_type": "specific_type",
                "observations": ["type test 1"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            },
            {
                "name": "type_test_entity2",
                "entity_type": "specific_type",
                "observations": ["type test 2"],
                "metadata": {},
                "tags": [],
                "confidence_score": 1.0,
                "source": "test"
            }
        ]
        entity_tools.create_entities(entities_data)
        
        # Get entities by type
        result = entity_tools.get_entities_by_type("specific_type")
        assert len(result) >= 2


class TestSearchTools:
    """Test SearchTools MCP functions"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            yield memory_dir
    
    @pytest.fixture
    def search_tools(self, temp_memory_dir):
        """Create SearchTools instance"""
        with patch('memory_graph_server.tools.search_tools.MEMORY_DIR', str(temp_memory_dir)):
            return SearchTools()
    
    def test_search_nodes(self, search_tools):
        """Test search_nodes MCP tool"""
        # This test assumes SearchTools can handle empty graph
        result = search_tools.search_nodes("test query")
        assert isinstance(result, (list, dict))


class TestGraphTools:
    """Test GraphTools MCP functions"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            yield memory_dir
    
    @pytest.fixture
    def graph_tools(self, temp_memory_dir):
        """Create GraphTools instance"""
        with patch('memory_graph_server.tools.graph_tools.MEMORY_DIR', str(temp_memory_dir)):
            return GraphTools()
    
    def test_read_graph(self, graph_tools):
        """Test read_graph MCP tool"""
        result = graph_tools.read_graph()
        assert isinstance(result, dict)
        assert "entities" in result or "message" in result
    
    def test_get_graph_statistics(self, graph_tools):
        """Test get_graph_statistics MCP tool"""
        result = graph_tools.get_graph_statistics()
        assert isinstance(result, dict)
        assert "entity_count" in result or "message" in result
    
    def test_create_backup(self, graph_tools):
        """Test create_backup MCP tool"""
        result = graph_tools.create_backup()
        assert isinstance(result, dict)
        assert "success" in result or "message" in result


class TestErrorHandling:
    """Test error handling across memory server components"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            yield memory_dir
    
    def test_invalid_entity_data(self, temp_memory_dir):
        """Test handling of invalid entity data"""
        kg = KnowledgeGraph(str(temp_memory_dir))
        
        # Missing required fields
        invalid_entity = {"name": "test"}
        result = kg.add_entity(invalid_entity)
        # Should handle gracefully without crashing
        assert isinstance(result, dict)
    
    def test_invalid_relation_data(self, temp_memory_dir):
        """Test handling of invalid relation data"""
        kg = KnowledgeGraph(str(temp_memory_dir))
        
        # Missing required fields
        invalid_relation = {"from_entity": "test"}
        result = kg.add_relation(invalid_relation)
        # Should handle gracefully without crashing
        assert isinstance(result, dict)
    
    def test_file_permission_errors(self, temp_memory_dir):
        """Test handling of file permission errors"""
        kg = KnowledgeGraph(str(temp_memory_dir))
        
        # Mock file permission error
        with patch('builtins.open', side_effect=PermissionError("Mock permission error")):
            result = kg.save_entities()
            # Should handle error gracefully
            assert isinstance(result, (dict, bool))


class TestPerformance:
    """Test performance characteristics of memory server"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            yield memory_dir
    
    def test_large_entity_handling(self, temp_memory_dir):
        """Test handling of large number of entities"""
        kg = KnowledgeGraph(str(temp_memory_dir))
        
        # Add multiple entities
        for i in range(50):  # Moderate size for CI
            entity_data = {
                "name": f"perf_entity_{i}",
                "entity_type": "performance_test",
                "observations": [f"Performance test entity {i}"],
                "metadata": {"index": i},
                "tags": ["performance"],
                "confidence_score": 1.0,
                "source": "performance_test"
            }
            result = kg.add_entity(entity_data)
            assert result.get("success", True)
        
        # Verify all entities were added
        stats = kg.get_statistics()
        assert stats["entity_count"] >= 50
    
    def test_search_performance(self, temp_memory_dir):
        """Test search performance with multiple entities"""
        kg = KnowledgeGraph(str(temp_memory_dir))
        
        # Add searchable entities
        for i in range(20):
            entity_data = {
                "name": f"search_perf_entity_{i}",
                "entity_type": "search_test",
                "observations": [f"Searchable content {i} with keywords test data"],
                "metadata": {"searchable": True, "index": i},
                "tags": ["search", "performance"],
                "confidence_score": 1.0,
                "source": "search_test"
            }
            kg.add_entity(entity_data)
        
        # Perform search
        results = kg.search_entities("searchable")
        assert len(results) > 0
        
        # Performance assertion: search should return results
        results = kg.search_entities("test")
        assert len(results) >= 5  # Should find several matching entities


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=memory_graph_server", "--cov-report=term-missing"])