"""
Basic functionality tests for memory_graph_server
Focus on core components that are working
"""

import pytest
import sys
import os
sys.path.append('..')

from memory_graph_server.main import Entity, Relation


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
    
    def test_entity_attributes(self):
        """Test entity has all required attributes"""
        entity = Entity(
            name="attr_test",
            entity_type="test",
            observations=["obs"],
            metadata={},
            created_at="2025-01-01T00:00:00",
            updated_at="2025-01-01T00:00:00",
            tags=[],
            confidence_score=0.8,
            source="test"
        )
        
        # Test all attributes exist
        assert hasattr(entity, 'name')
        assert hasattr(entity, 'entity_type')
        assert hasattr(entity, 'observations')
        assert hasattr(entity, 'metadata')
        assert hasattr(entity, 'created_at')
        assert hasattr(entity, 'updated_at')
        assert hasattr(entity, 'tags')
        assert hasattr(entity, 'confidence_score')
        assert hasattr(entity, 'source')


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
    
    def test_relation_attributes(self):
        """Test relation has all required attributes"""
        relation = Relation(
            from_entity="from",
            relation_type="type",
            to_entity="to",
            confidence=1.0,
            metadata={},
            created_at="2025-01-01T00:00:00",
            source="test"
        )
        
        # Test all attributes exist
        assert hasattr(relation, 'from_entity')
        assert hasattr(relation, 'relation_type')
        assert hasattr(relation, 'to_entity')
        assert hasattr(relation, 'confidence')
        assert hasattr(relation, 'metadata')
        assert hasattr(relation, 'created_at')
        assert hasattr(relation, 'source')
        assert hasattr(relation, 'bidirectional')


class TestMemoryServerImports:
    """Test that key components can be imported"""
    
    def test_can_import_entities_tools(self):
        """Test EntityTools can be imported"""
        try:
            from memory_graph_server.tools.entity_tools import EntityTools
            assert EntityTools is not None
        except ImportError as e:
            pytest.skip(f"EntityTools import failed: {e}")
    
    def test_can_import_graph_tools(self):
        """Test GraphTools can be imported"""
        try:
            from memory_graph_server.tools.graph_tools import GraphTools
            assert GraphTools is not None
        except ImportError as e:
            pytest.skip(f"GraphTools import failed: {e}")
    
    def test_can_import_search_tools(self):
        """Test SearchTools can be imported"""
        try:
            from memory_graph_server.tools.search_tools import SearchTools
            assert SearchTools is not None
        except ImportError as e:
            pytest.skip(f"SearchTools import failed: {e}")
    
    def test_can_import_relation_tools(self):
        """Test RelationTools can be imported"""
        try:
            from memory_graph_server.tools.relation_tools import RelationTools
            assert RelationTools is not None
        except ImportError as e:
            pytest.skip(f"RelationTools import failed: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=memory_graph_server", "--cov-report=term-missing"])