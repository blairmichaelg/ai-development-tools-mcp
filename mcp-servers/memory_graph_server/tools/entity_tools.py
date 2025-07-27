"""Entity management tools for the memory graph server."""

import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import asdict


class EntityTools:
    """Tools for managing entities in the knowledge graph."""
    
    def __init__(self, knowledge_graph):
        """Initialize with knowledge graph reference."""
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)
    
    def create_entities(self, entities: List[Dict[str, Any]]) -> str:
        """Create multiple new entities in the knowledge graph with enhanced metadata."""
        try:
            # Normalize parameter names for backward compatibility
            normalized_entities = []
            for entity in entities:
                normalized = entity.copy()
                # Handle both entityType and entity_type
                if "entityType" in normalized and "entity_type" not in normalized:
                    normalized["entity_type"] = normalized.pop("entityType")
                normalized_entities.append(normalized)
            
            result = self.kg.create_entities(normalized_entities)
            self.logger.info(f"Created {len(normalized_entities)} entities successfully")
            return result
        except Exception as e:
            self.logger.error(f"Failed to create entities: {e}")
            return f"Error creating entities: {str(e)}"
    
    def delete_entities(self, entity_names: List[str]) -> str:
        """Delete multiple entities and their associated relations from the knowledge graph."""
        try:
            with self.kg.lock:
                deleted_count = 0
                for name in entity_names:
                    if name in self.kg.entities:
                        # Remove from indexes
                        entity = self.kg.entities[name]
                        self.kg.entity_type_index[entity.entity_type].discard(name)
                        for tag in entity.tags:
                            self.kg.tag_index[tag].discard(name)
                        
                        # Delete entity
                        del self.kg.entities[name]
                        deleted_count += 1
                
                # Remove orphaned relations
                self.kg.cleanup_orphaned_relations()
                self.kg._save_data()
                
                result = f"Successfully deleted {deleted_count} entities"
                self.logger.info(result)
                return result
        except Exception as e:
            self.logger.error(f"Failed to delete entities: {e}")
            return f"Error deleting entities: {str(e)}"
    
    def add_observations(self, observations: List[Dict[str, Any]]) -> str:
        """Add new observations to existing entities with indexing."""
        try:
            # Normalize parameter names for backward compatibility
            normalized_observations = []
            for obs in observations:
                normalized = obs.copy()
                # Handle both entityName and entity_name
                if "entityName" in normalized and "entity_name" not in normalized:
                    normalized["entity_name"] = normalized.pop("entityName")
                normalized_observations.append(normalized)
            
            result = self.kg.add_observations(normalized_observations)
            self.logger.info(f"Added observations to {len(normalized_observations)} entities")
            return result
        except Exception as e:
            self.logger.error(f"Failed to add observations: {e}")
            return f"Error adding observations: {str(e)}"
    
    def delete_observations(self, deletions: List[Dict[str, Any]]) -> str:
        """Delete specific observations from entities with index updates."""
        try:
            with self.kg.lock:
                processed_count = 0
                for deletion in deletions:
                    entity_name = deletion["entity_name"]
                    contents_to_remove = deletion["contents"]
                    
                    if entity_name in self.kg.entities:
                        entity = self.kg.entities[entity_name]
                        
                        # Remove observations and update indexes
                        for content in contents_to_remove:
                            if content in entity.observations:
                                entity.observations.remove(content)
                                # Update observation index
                                words = content.lower().split()
                                for word in words:
                                    self.kg.observation_index[word].discard(entity_name)
                        
                        entity.updated_at = datetime.now().isoformat()
                        processed_count += 1
                
                self.kg._save_data()
                result = f"Successfully processed {processed_count} observation deletions"
                self.logger.info(result)
                return result
        except Exception as e:
            self.logger.error(f"Failed to delete observations: {e}")
            return f"Error deleting observations: {str(e)}"
    
    def get_entities_by_type(self, entity_type: str) -> str:
        """Get all entities of a specific type."""
        try:
            entity_names = self.kg.entity_type_index.get(entity_type, set())
            entities = {
                name: asdict(self.kg.entities[name])
                for name in entity_names
                if name in self.kg.entities
            }
            
            result = {
                "entity_type": entity_type,
                "count": len(entities),
                "entities": entities
            }
            
            self.logger.debug(f"Retrieved {len(entities)} entities of type '{entity_type}'")
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to get entities by type: {e}")
            return f"Error retrieving entities by type: {str(e)}"
    
    def get_entities_by_tag(self, tag: str) -> str:
        """Get all entities with a specific tag."""
        try:
            entity_names = self.kg.tag_index.get(tag, set())
            entities = {
                name: asdict(self.kg.entities[name])
                for name in entity_names
                if name in self.kg.entities
            }
            
            result = {
                "tag": tag,
                "count": len(entities),
                "entities": entities
            }
            
            self.logger.debug(f"Retrieved {len(entities)} entities with tag '{tag}'")
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to get entities by tag: {e}")
            return f"Error retrieving entities by tag: {str(e)}"
    
    def open_nodes(self, names: List[str]) -> str:
        """Open specific nodes with enhanced relationship information."""
        try:
            nodes_data = {}
            
            for name in names:
                if name in self.kg.entities:
                    entity = self.kg.entities[name]
                    relationships = self.kg.get_entity_relationships(name, max_depth=1)
                    
                    nodes_data[name] = {
                        **asdict(entity),
                        "relationships": relationships
                    }
            
            result = {
                "requested_nodes": names,
                "found_nodes": len(nodes_data),
                "nodes": nodes_data,
                "accessed_at": datetime.now().isoformat()
            }
            
            self.logger.debug(f"Opened {len(nodes_data)} nodes successfully")
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to open nodes: {e}")
            return f"Error opening nodes: {str(e)}"