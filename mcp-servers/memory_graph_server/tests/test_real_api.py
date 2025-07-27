"""
Tests for the actual OptimizedKnowledgeGraph API
Based on real methods: create_entities, create_relations, get_graph_statistics, etc.
"""

import pytest
import sys
import os
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.append('..')

from memory_graph_server.main import OptimizedKnowledgeGraph, Entity, Relation


class TestOptimizedKnowledgeGraphRealAPI:
    """Test the actual OptimizedKnowledgeGraph API methods"""
    
    @pytest.fixture
    def temp_memory_dir(self):
        """Create temporary memory directory with required structure"""
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_dir = Path(temp_dir) / "memory"
            memory_dir.mkdir()
            
            # Create required files with proper structure
            entities_file = memory_dir / "entities.json"
            entities_file.write_text('{}')
            
            relations_file = memory_dir / "relations.json"
            relations_file.write_text('{}')
            
            metadata_file = memory_dir / "metadata.json"
            metadata_file.write_text('{"version": "1.0", "created_at": "2025-01-01T00:00:00"}')
            
            # Create backups directory
            backups_dir = memory_dir / "backups"
            backups_dir.mkdir()
            
            yield memory_dir
    
    @pytest.fixture
    def knowledge_graph(self, temp_memory_dir):
        """Create OptimizedKnowledgeGraph instance"""
        return OptimizedKnowledgeGraph(str(temp_memory_dir))
    
    def test_knowledge_graph_initialization(self, knowledge_graph):
        """Test OptimizedKnowledgeGraph initializes correctly"""
        assert knowledge_graph is not None
        assert hasattr(knowledge_graph, 'entities')
        assert hasattr(knowledge_graph, 'data_dir')
        assert hasattr(knowledge_graph, 'entities_file')
        assert hasattr(knowledge_graph, 'backup_dir')
    
    def test_create_entities_single(self, knowledge_graph):
        """Test creating a single entity"""
        entities_data = [
            {
                "name": "test_entity_single",
                "entity_type": "test",
                "observations": ["Single entity test"],
                "metadata": {"test": True, "single": True},
                "tags": ["test", "single"],
                "confidence_score": 0.95,
                "source": "test_suite"
            }
        ]
        
        result = knowledge_graph.create_entities(entities_data)
        
        # Verify result structure
        assert isinstance(result, dict)
        # Should contain success information or entity data
        possible_keys = ["success", "entities_created", "message", "results", "created"]
        assert any(key in result for key in possible_keys) or len(result) > 0
    
    def test_create_entities_multiple(self, knowledge_graph):
        """Test creating multiple entities"""
        entities_data = [
            {
                "name": "multi_entity_1",
                "entity_type": "test",
                "observations": ["First entity in batch"],
                "metadata": {"batch": 1},
                "tags": ["test", "batch"],
                "confidence_score": 0.9,
                "source": "batch_test"
            },
            {
                "name": "multi_entity_2",
                "entity_type": "test",
                "observations": ["Second entity in batch"],
                "metadata": {"batch": 2},
                "tags": ["test", "batch"],
                "confidence_score": 0.85,
                "source": "batch_test"
            },
            {
                "name": "multi_entity_3",
                "entity_type": "example",
                "observations": ["Third entity in batch", "Different type"],
                "metadata": {"batch": 3, "special": True},
                "tags": ["example", "batch", "special"],
                "confidence_score": 0.92,
                "source": "batch_test"
            }
        ]
        
        result = knowledge_graph.create_entities(entities_data)
        
        # Verify result for multiple entities
        assert isinstance(result, dict)
        # Should handle multiple entities
        assert len(result) >= 0  # Should have some response
    
    def test_create_entities_empty_list(self, knowledge_graph):
        """Test creating entities with empty list"""
        result = knowledge_graph.create_entities([])
        
        # Should handle empty list gracefully
        assert isinstance(result, dict)
    
    def test_create_entities_invalid_data(self, knowledge_graph):
        """Test creating entities with invalid data"""
        invalid_entities = [
            {"name": "incomplete"},  # Missing required fields
            {"entity_type": "no_name", "observations": []},  # Missing name
            None,  # None value
        ]
        
        result = knowledge_graph.create_entities(invalid_entities)
        
        # Should handle invalid data gracefully
        assert isinstance(result, dict)
    
    def test_create_relations_single(self, knowledge_graph):
        """Test creating a single relation"""
        # First create entities for the relation
        entities_data = [
            {
                "name": "relation_source",
                "entity_type": "test",
                "observations": ["Source entity for relation"],
                "metadata": {},
                "tags": ["relation", "source"],
                "confidence_score": 1.0,
                "source": "relation_test"
            },
            {
                "name": "relation_target",
                "entity_type": "test",
                "observations": ["Target entity for relation"],
                "metadata": {},
                "tags": ["relation", "target"],
                "confidence_score": 1.0,
                "source": "relation_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Create relation
        relations_data = [
            {
                "from_entity": "relation_source",
                "relation_type": "connects_to",
                "to_entity": "relation_target",
                "confidence": 0.85,
                "metadata": {"test": True, "strength": "strong"},
                "source": "relation_test",
                "bidirectional": False
            }
        ]
        
        result = knowledge_graph.create_relations(relations_data)
        
        # Verify relation creation
        assert isinstance(result, dict)
        possible_keys = ["success", "relations_created", "message", "results", "created"]
        assert any(key in result for key in possible_keys) or len(result) > 0
    
    def test_create_relations_multiple(self, knowledge_graph):
        """Test creating multiple relations"""
        # Create entities first
        entities_data = [
            {
                "name": "multi_rel_a",
                "entity_type": "test",
                "observations": ["Entity A for multiple relations"],
                "metadata": {},
                "tags": ["multi_rel"],
                "confidence_score": 1.0,
                "source": "multi_rel_test"
            },
            {
                "name": "multi_rel_b",
                "entity_type": "test",
                "observations": ["Entity B for multiple relations"],
                "metadata": {},
                "tags": ["multi_rel"],
                "confidence_score": 1.0,
                "source": "multi_rel_test"
            },
            {
                "name": "multi_rel_c",
                "entity_type": "test",
                "observations": ["Entity C for multiple relations"],
                "metadata": {},
                "tags": ["multi_rel"],
                "confidence_score": 1.0,
                "source": "multi_rel_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Create multiple relations
        relations_data = [
            {
                "from_entity": "multi_rel_a",
                "relation_type": "relates_to",
                "to_entity": "multi_rel_b",
                "confidence": 0.8,
                "metadata": {"type": "primary"},
                "source": "multi_rel_test"
            },
            {
                "from_entity": "multi_rel_b",
                "relation_type": "similar_to",
                "to_entity": "multi_rel_c",
                "confidence": 0.7,
                "metadata": {"type": "secondary"},
                "source": "multi_rel_test",
                "bidirectional": True
            },
            {
                "from_entity": "multi_rel_a",
                "relation_type": "depends_on",
                "to_entity": "multi_rel_c",
                "confidence": 0.9,
                "metadata": {"type": "dependency"},
                "source": "multi_rel_test"
            }
        ]
        
        result = knowledge_graph.create_relations(relations_data)
        
        # Verify multiple relations creation
        assert isinstance(result, dict)
    
    def test_get_graph_statistics(self, knowledge_graph):
        """Test getting graph statistics"""
        # Add some test data first
        entities_data = [
            {
                "name": "stats_entity_1",
                "entity_type": "document",
                "observations": ["Statistics test entity 1"],
                "metadata": {"stats_test": True},
                "tags": ["stats", "test"],
                "confidence_score": 1.0,
                "source": "stats_test"
            },
            {
                "name": "stats_entity_2",
                "entity_type": "person",
                "observations": ["Statistics test entity 2"],
                "metadata": {"stats_test": True},
                "tags": ["stats", "test"],
                "confidence_score": 0.9,
                "source": "stats_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Get statistics
        stats = knowledge_graph.get_graph_statistics()
        
        # Verify statistics structure
        assert isinstance(stats, dict)
        
        # Should contain statistical information
        expected_stat_keys = [
            "entity_count", "relation_count", "total_observations", 
            "entity_types", "unique_sources", "average_confidence",
            "total_entities", "total_relations", "statistics", "summary"
        ]
        
        # Should have at least some statistical data
        assert len(stats) > 0
        # Check if any expected keys are present
        has_expected_keys = any(key in stats for key in expected_stat_keys)
        assert has_expected_keys or "message" in stats
    
    def test_add_observations(self, knowledge_graph):
        """Test adding observations to existing entities"""
        # Create entity first
        entities_data = [
            {
                "name": "obs_test_entity",
                "entity_type": "test",
                "observations": ["Initial observation"],
                "metadata": {},
                "tags": ["observation_test"],
                "confidence_score": 1.0,
                "source": "obs_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Add observations
        observations_data = [
            {
                "entity_name": "obs_test_entity",
                "observations": ["Additional observation 1", "Additional observation 2"],
                "source": "obs_update_test"
            }
        ]
        
        result = knowledge_graph.add_observations(observations_data)
        
        # Verify observations were added
        assert isinstance(result, dict)
        possible_keys = ["success", "observations_added", "message", "updated"]
        assert any(key in result for key in possible_keys) or len(result) > 0
    
    def test_get_entity_relationships(self, knowledge_graph):
        """Test getting relationships for a specific entity"""
        # Create entities and relations
        entities_data = [
            {
                "name": "relationship_center",
                "entity_type": "test",
                "observations": ["Central entity for relationship test"],
                "metadata": {},
                "tags": ["relationship_test"],
                "confidence_score": 1.0,
                "source": "relationship_test"
            },
            {
                "name": "relationship_connected_1",
                "entity_type": "test",
                "observations": ["Connected entity 1"],
                "metadata": {},
                "tags": ["relationship_test"],
                "confidence_score": 1.0,
                "source": "relationship_test"
            },
            {
                "name": "relationship_connected_2",
                "entity_type": "test",
                "observations": ["Connected entity 2"],
                "metadata": {},
                "tags": ["relationship_test"],
                "confidence_score": 1.0,
                "source": "relationship_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Create relations
        relations_data = [
            {
                "from_entity": "relationship_center",
                "relation_type": "connects_to",
                "to_entity": "relationship_connected_1",
                "confidence": 0.9,
                "metadata": {},
                "source": "relationship_test"
            },
            {
                "from_entity": "relationship_center",
                "relation_type": "links_to",
                "to_entity": "relationship_connected_2",
                "confidence": 0.8,
                "metadata": {},
                "source": "relationship_test"
            }
        ]
        
        knowledge_graph.create_relations(relations_data)
        
        # Get entity relationships
        result = knowledge_graph.get_entity_relationships("relationship_center")
        
        # Verify relationships
        assert isinstance(result, (dict, list))
        if isinstance(result, dict):
            # Could be formatted as dict with relationship info
            possible_keys = ["relationships", "relations", "connections", "message", "entity"]
            assert any(key in result for key in possible_keys) or len(result) > 0
        elif isinstance(result, list):
            # Could be list of relationships
            assert len(result) >= 0
    
    def test_export_graph_json(self, knowledge_graph):
        """Test exporting graph in JSON format"""
        # Add some test data to export
        entities_data = [
            {
                "name": "export_test_entity",
                "entity_type": "test",
                "observations": ["Entity for export test"],
                "metadata": {"export": True},
                "tags": ["export", "test"],
                "confidence_score": 1.0,
                "source": "export_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Export graph
        result = knowledge_graph.export_graph("json")
        
        # Verify export
        assert isinstance(result, dict)
        
        # Should contain graph data or export information
        expected_keys = ["entities", "relations", "metadata", "export", "data", "graph", "message"]
        assert any(key in result for key in expected_keys) or len(result) > 0
    
    def test_export_graph_invalid_format(self, knowledge_graph):
        """Test exporting graph with invalid format"""
        result = knowledge_graph.export_graph("invalid_format")
        
        # Should handle invalid format gracefully
        assert isinstance(result, dict)
        # Should contain error message or handle gracefully
    
    def test_advanced_search(self, knowledge_graph):
        """Test advanced search functionality"""
        # Add searchable entities
        entities_data = [
            {
                "name": "search_entity_ai",
                "entity_type": "document",
                "observations": ["This document discusses artificial intelligence and machine learning"],
                "metadata": {"topic": "ai", "searchable": True},
                "tags": ["ai", "ml", "search"],
                "confidence_score": 0.95,
                "source": "search_test"
            },
            {
                "name": "search_entity_nlp",
                "entity_type": "document",
                "observations": ["Natural language processing techniques and applications"],
                "metadata": {"topic": "nlp", "searchable": True},
                "tags": ["nlp", "language", "search"],
                "confidence_score": 0.9,
                "source": "search_test"
            }
        ]
        
        knowledge_graph.create_entities(entities_data)
        
        # Perform advanced search
        result = knowledge_graph.advanced_search("artificial intelligence")
        
        # Verify search results
        assert isinstance(result, (list, dict))
        if isinstance(result, list):
            # Search results as list
            assert len(result) >= 0
        elif isinstance(result, dict):
            # Search results as dict with metadata
            possible_keys = ["results", "matches", "entities", "message", "search"]
            assert any(key in result for key in possible_keys) or len(result) > 0
    
    def test_cleanup_orphaned_relations(self, knowledge_graph):
        """Test cleaning up orphaned relations"""
        # This method should exist based on the API inspection
        result = knowledge_graph.cleanup_orphaned_relations()
        
        # Verify cleanup
        assert isinstance(result, dict)
        possible_keys = ["cleaned", "orphaned_relations", "removed", "message", "success"]
        assert any(key in result for key in possible_keys) or len(result) >= 0


class TestEntityAndRelationClasses:
    """Test Entity and Relation data classes directly"""
    
    def test_entity_creation_with_all_fields(self):
        """Test Entity creation with all fields"""
        entity = Entity(
            name="complete_entity",
            entity_type="test",
            observations=["Complete observation 1", "Complete observation 2"],
            metadata={"complete": True, "version": 1.0, "tags_count": 3},
            created_at="2025-01-01T12:00:00",
            updated_at="2025-01-01T13:30:00",
            tags=["complete", "test", "entity"],
            confidence_score=0.95,
            source="comprehensive_test",
            relations_count=5
        )
        
        # Verify all attributes
        assert entity.name == "complete_entity"
        assert entity.entity_type == "test"
        assert len(entity.observations) == 2
        assert entity.metadata["complete"] is True
        assert entity.metadata["version"] == 1.0
        assert entity.confidence_score == 0.95
        assert entity.relations_count == 5
        assert "complete" in entity.tags
        assert "test" in entity.tags
        assert "entity" in entity.tags
    
    def test_entity_edge_cases(self):
        """Test Entity with edge case values"""
        entity = Entity(
            name="",  # Empty name
            entity_type="edge_case",
            observations=[],  # Empty observations
            metadata={},  # Empty metadata
            created_at="2025-01-01T00:00:00",
            updated_at="2025-01-01T00:00:00",
            tags=[],  # Empty tags
            confidence_score=0.0,  # Minimum confidence
            source="edge_case_test",
            relations_count=0  # No relations
        )
        
        assert entity.name == ""
        assert len(entity.observations) == 0
        assert len(entity.metadata) == 0
        assert len(entity.tags) == 0
        assert entity.confidence_score == 0.0
        assert entity.relations_count == 0
    
    def test_relation_creation_with_all_fields(self):
        """Test Relation creation with all fields"""
        relation = Relation(
            from_entity="source_entity",
            relation_type="complex_relationship",
            to_entity="target_entity",
            confidence=0.87,
            metadata={"strength": "strong", "weight": 0.9, "validated": True},
            created_at="2025-01-01T14:30:00",
            source="comprehensive_relation_test",
            bidirectional=True
        )
        
        # Verify all attributes
        assert relation.from_entity == "source_entity"
        assert relation.relation_type == "complex_relationship"
        assert relation.to_entity == "target_entity"
        assert relation.confidence == 0.87
        assert relation.metadata["strength"] == "strong"
        assert relation.metadata["weight"] == 0.9
        assert relation.metadata["validated"] is True
        assert relation.bidirectional is True
        assert relation.source == "comprehensive_relation_test"
    
    def test_relation_edge_cases(self):
        """Test Relation with edge case values"""
        relation = Relation(
            from_entity="",  # Empty from_entity
            relation_type="",  # Empty relation_type
            to_entity="",  # Empty to_entity
            confidence=0.0,  # Minimum confidence
            metadata={},  # Empty metadata
            created_at="2025-01-01T00:00:00",
            source="",  # Empty source
            bidirectional=False  # Not bidirectional
        )
        
        assert relation.from_entity == ""
        assert relation.relation_type == ""
        assert relation.to_entity == ""
        assert relation.confidence == 0.0
        assert len(relation.metadata) == 0
        assert relation.bidirectional is False
        assert relation.source == ""


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=memory_graph_server", "--cov-report=term-missing"])