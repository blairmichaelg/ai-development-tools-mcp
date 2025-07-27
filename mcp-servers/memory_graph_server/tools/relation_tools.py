"""Relation management tools for the memory graph server."""

import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import asdict


class RelationTools:
    """Tools for managing relations in the knowledge graph."""
    
    def __init__(self, knowledge_graph):
        """Initialize with knowledge graph reference."""
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)
    
    def create_relations(self, relations: List[Dict[str, Any]]) -> str:
        """Create multiple new relations between entities with validation and confidence scoring."""
        try:
            # Normalize parameter names for backward compatibility
            normalized_relations = []
            for relation in relations:
                normalized = relation.copy()
                # Handle both from/to and from_entity/to_entity
                if "from" in normalized and "from_entity" not in normalized:
                    normalized["from_entity"] = normalized.pop("from")
                if "to" in normalized and "to_entity" not in normalized:
                    normalized["to_entity"] = normalized.pop("to")
                normalized_relations.append(normalized)
            
            result = self.kg.create_relations(normalized_relations)
            self.logger.info(f"Created {len(normalized_relations)} relations successfully")
            return result
        except Exception as e:
            self.logger.error(f"Failed to create relations: {e}")
            return f"Error creating relations: {str(e)}"
    
    def delete_relations(self, relations: List[Dict[str, Any]]) -> str:
        """Delete multiple relations from the knowledge graph with index updates."""
        try:
            with self.kg.lock:
                original_count = len(self.kg.relations)
                
                for relation_to_delete in relations:
                    self.kg.relations = [
                        r for r in self.kg.relations
                        if not (
                            r.from_entity == relation_to_delete.get("from_entity") and
                            r.relation_type == relation_to_delete.get("relation_type") and
                            r.to_entity == relation_to_delete.get("to_entity")
                        )
                    ]
                
                # Rebuild relation index
                self.kg.relation_index.clear()
                for relation in self.kg.relations:
                    self.kg._update_indexes_for_relation(relation)
                
                deleted_count = original_count - len(self.kg.relations)
                self.kg._save_data()
                
                result = f"Successfully deleted {deleted_count} relations"
                self.logger.info(result)
                return result
        except Exception as e:
            self.logger.error(f"Failed to delete relations: {e}")
            return f"Error deleting relations: {str(e)}"
    
    def get_entity_relationships(self, entity_name: str, max_depth: int = 2) -> str:
        """Get comprehensive relationship map for an entity with configurable depth."""
        try:
            relationships = self.kg.get_entity_relationships(entity_name, max_depth)
            self.logger.debug(f"Retrieved relationships for entity '{entity_name}' with depth {max_depth}")
            return json.dumps(relationships, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to get entity relationships: {e}")
            return f"Error retrieving relationships: {str(e)}"
    
    def cleanup_orphaned_relations(self) -> str:
        """Remove relations that reference non-existent entities."""
        try:
            result = self.kg.cleanup_orphaned_relations()
            self.logger.info("Cleaned up orphaned relations")
            return result
        except Exception as e:
            self.logger.error(f"Failed to cleanup orphaned relations: {e}")
            return f"Error cleaning up relations: {str(e)}"