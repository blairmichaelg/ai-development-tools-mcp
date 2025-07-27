#!/usr/bin/env python3

import sys
import logging
import json
import os
import time
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict, Counter
from pathlib import Path
import asyncio
import threading
from contextlib import asynccontextmanager

from fastmcp import FastMCP

# Import the modular tools
try:
    from .tools import EntityTools, RelationTools, SearchTools, GraphTools
except ImportError:
    # Fallback for direct execution
    from tools import EntityTools, RelationTools, SearchTools, GraphTools

# Enhanced data models (keep existing models)
@dataclass
class Entity:
    """Enhanced entity model with metadata."""
    name: str
    entity_type: str
    observations: List[str]
    metadata: Dict[str, Any]
    created_at: str
    updated_at: str
    tags: List[str]
    confidence_score: float
    source: str
    relations_count: int = 0

@dataclass
class Relation:
    """Enhanced relation model with metadata."""
    from_entity: str
    relation_type: str
    to_entity: str
    confidence: float
    metadata: Dict[str, Any]
    created_at: str
    source: str
    bidirectional: bool = False

@dataclass
class GraphStats:
    """Knowledge graph statistics."""
    total_entities: int
    total_relations: int
    entity_types: Dict[str, int]
    relation_types: Dict[str, int]
    avg_observations_per_entity: float
    most_connected_entities: List[Tuple[str, int]]
    graph_density: float
    created_at: str

@dataclass
class SearchResult:
    """Enhanced search result."""
    entity_name: str
    entity_type: str
    match_score: float
    match_reason: str
    observations: List[str]
    related_entities: List[str]


class KnowledgeGraphError(Exception):
    """Base exception for knowledge graph operations."""
    pass


class DataPersistenceError(KnowledgeGraphError):
    """Exception for data persistence issues."""
    pass


class OptimizedKnowledgeGraph:
    """Optimized knowledge graph with improved performance and error handling."""
    
    def __init__(self, data_dir: str = "memory"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # File paths
        self.entities_file = self.data_dir / "entities.json"
        self.relations_file = self.data_dir / "relations.json"
        self.metadata_file = self.data_dir / "metadata.json"
        self.backup_dir = self.data_dir / "backups"
        self.backup_dir.mkdir(exist_ok=True)
        
        # In-memory structures
        self.entities: Dict[str, Entity] = {}
        self.relations: List[Relation] = []
        self.metadata: Dict[str, Any] = {}
        
        # Optimized indexes for fast lookups
        self.entity_type_index: Dict[str, Set[str]] = defaultdict(set)
        self.relation_index: Dict[str, List[Relation]] = defaultdict(list)
        self.tag_index: Dict[str, Set[str]] = defaultdict(set)
        self.observation_index: Dict[str, Set[str]] = defaultdict(set)
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Auto-backup settings
        self.auto_backup_interval = 300  # 5 minutes
        self.max_backups = 10
        self.last_backup_time = 0
        
        # Performance monitoring
        self.operation_count = 0
        self.last_optimization_time = 0
        
        # Load existing data
        self._load_data()
        
        # Start background tasks
        self._start_background_tasks()
    
    def _load_data(self):
        """Load knowledge graph data from files with enhanced error handling."""
        logging.info("Loading knowledge graph data...")
        
        try:
            # Load entities
            if self.entities_file.exists():
                try:
                    with open(self.entities_file, 'r', encoding='utf-8') as f:
                        entities_data = json.load(f)
                        for name, data in entities_data.items():
                            try:
                                entity = Entity(**data)
                                self.entities[name] = entity
                                self._update_indexes_for_entity(entity)
                            except (TypeError, ValueError) as e:
                                logging.warning(f"Skipping invalid entity {name}: {e}")
                                continue
                except (json.JSONDecodeError, IOError) as e:
                    logging.error(f"Failed to load entities file: {e}")
                    raise DataPersistenceError(f"Entities file corrupted: {e}") from e
            
            # Load relations
            if self.relations_file.exists():
                try:
                    with open(self.relations_file, 'r', encoding='utf-8') as f:
                        relations_data = json.load(f)
                        for rel_data in relations_data:
                            try:
                                relation = Relation(**rel_data)
                                self.relations.append(relation)
                                self._update_indexes_for_relation(relation)
                            except (TypeError, ValueError) as e:
                                logging.warning(f"Skipping invalid relation: {e}")
                                continue
                except (json.JSONDecodeError, IOError) as e:
                    logging.error(f"Failed to load relations file: {e}")
                    raise DataPersistenceError(f"Relations file corrupted: {e}") from e
            
            # Load metadata
            if self.metadata_file.exists():
                try:
                    with open(self.metadata_file, 'r', encoding='utf-8') as f:
                        self.metadata = json.load(f)
                except (json.JSONDecodeError, IOError) as e:
                    logging.warning(f"Failed to load metadata: {e}")
                    self.metadata = {}
            
            logging.info(f"Loaded {len(self.entities)} entities and {len(self.relations)} relations")
            
        except Exception as e:
            logging.error(f"Critical error during data loading: {e}")
            raise KnowledgeGraphError(f"Failed to initialize knowledge graph: {e}") from e
    
    def _save_data(self):
        """Save knowledge graph data to files with atomic operations."""
        with self.lock:
            try:
                # Create temporary files for atomic updates
                temp_entities_file = self.entities_file.with_suffix('.json.tmp')
                temp_relations_file = self.relations_file.with_suffix('.json.tmp')
                temp_metadata_file = self.metadata_file.with_suffix('.json.tmp')
                
                # Save entities atomically
                entities_data = {name: asdict(entity) for name, entity in self.entities.items()}
                with open(temp_entities_file, 'w', encoding='utf-8') as f:
                    json.dump(entities_data, f, indent=2, ensure_ascii=False)
                temp_entities_file.replace(self.entities_file)
                
                # Save relations atomically
                relations_data = [asdict(relation) for relation in self.relations]
                with open(temp_relations_file, 'w', encoding='utf-8') as f:
                    json.dump(relations_data, f, indent=2, ensure_ascii=False)
                temp_relations_file.replace(self.relations_file)
                
                # Save metadata atomically
                self.metadata['last_saved'] = datetime.now().isoformat()
                self.metadata['operation_count'] = self.operation_count
                with open(temp_metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(self.metadata, f, indent=2, ensure_ascii=False)
                temp_metadata_file.replace(self.metadata_file)
                
                logging.debug("Knowledge graph data saved successfully")
                
            except IOError as e:
                logging.error(f"Failed to save data: {e}")
                raise DataPersistenceError(f"Data save failed: {e}") from e
            except Exception as e:
                logging.error(f"Unexpected error during save: {e}")
                raise KnowledgeGraphError(f"Save operation failed: {e}") from e
    
    def _update_indexes_for_entity(self, entity: Entity):
        """Update indexes when entity is added/modified."""
        self.entity_type_index[entity.entity_type].add(entity.name)
        for tag in entity.tags:
            self.tag_index[tag].add(entity.name)
        for obs in entity.observations:
            words = obs.lower().split()
            for word in words:
                if len(word) > 2:  # Skip very short words
                    self.observation_index[word].add(entity.name)
    
    def _update_indexes_for_relation(self, relation: Relation):
        """Update indexes when relation is added."""
        self.relation_index[relation.from_entity].append(relation)
        if relation.bidirectional:
            # Create reverse relation for index
            reverse_rel = Relation(
                from_entity=relation.to_entity,
                relation_type=f"reverse_{relation.relation_type}",
                to_entity=relation.from_entity,
                confidence=relation.confidence,
                metadata=relation.metadata,
                created_at=relation.created_at,
                source=relation.source,
                bidirectional=False
            )
            self.relation_index[relation.to_entity].append(reverse_rel)
    
    def _start_background_tasks(self):
        """Start background maintenance tasks with improved scheduling."""
        def backup_task():
            while True:
                try:
                    time.sleep(self.auto_backup_interval)
                    current_time = time.time()
                    if current_time - self.last_backup_time > self.auto_backup_interval:
                        self._create_backup()
                        self.last_backup_time = current_time
                except Exception as e:
                    logging.error(f"Backup task error: {e}")
        
        backup_thread = threading.Thread(target=backup_task, daemon=True)
        backup_thread.start()
        logging.info("Background backup task started")
    
    def _create_backup(self):
        """Create automatic backup of the knowledge graph."""
        try:
            with self.lock:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_file = self.backup_dir / f"knowledge_graph_backup_{timestamp}.json"
                
                backup_data = {
                    "entities": {name: asdict(entity) for name, entity in self.entities.items()},
                    "relations": [asdict(relation) for relation in self.relations],
                    "metadata": self.metadata,
                    "backup_created_at": datetime.now().isoformat(),
                    "backup_stats": {
                        "entity_count": len(self.entities),
                        "relation_count": len(self.relations),
                        "operation_count": self.operation_count
                    }
                }
                
                with open(backup_file, 'w', encoding='utf-8') as f:
                    json.dump(backup_data, f, indent=2, ensure_ascii=False)
                
                # Clean old backups
                self._cleanup_old_backups()
                
                logging.info(f"Backup created: {backup_file}")
        except Exception as e:
            logging.error(f"Failed to create backup: {e}")
    
    def _cleanup_old_backups(self):
        """Remove old backup files."""
        try:
            backup_files = list(self.backup_dir.glob("knowledge_graph_backup_*.json"))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            for old_backup in backup_files[self.max_backups:]:
                old_backup.unlink()
                logging.debug(f"Removed old backup: {old_backup}")
        except Exception as e:
            logging.error(f"Failed to cleanup old backups: {e}")
    
    # Enhanced API methods with better error handling
    def create_entities(self, entities_data: List[Dict[str, Any]]) -> str:
        """Create multiple entities with enhanced validation and indexing."""
        logging.info(f"create_entities called with {len(entities_data)} entities")
        
        with self.lock:
            created_count = 0
            errors = []
            current_time = datetime.now().isoformat()
            
            for i, entity_data in enumerate(entities_data):
                try:
                    # Validate required fields
                    if "name" not in entity_data or "entity_type" not in entity_data:
                        errors.append(f"Entity {i}: Missing required fields (name, entity_type)")
                        continue
                    
                    name = entity_data["name"]
                    
                    # Check for duplicate names
                    if name in self.entities:
                        logging.warning(f"Entity '{name}' already exists, updating...")
                    
                    # Create enhanced entity
                    entity = Entity(
                        name=name,
                        entity_type=entity_data["entity_type"],
                        observations=entity_data.get("observations", []),
                        metadata=entity_data.get("metadata", {}),
                        created_at=current_time,
                        updated_at=current_time,
                        tags=entity_data.get("tags", []),
                        confidence_score=max(0.0, min(1.0, entity_data.get("confidence", 1.0))),
                        source=entity_data.get("source", "user_input")
                    )
                    
                    self.entities[name] = entity
                    self._update_indexes_for_entity(entity)
                    created_count += 1
                    
                except (TypeError, ValueError, KeyError) as e:
                    errors.append(f"Entity {i}: {str(e)}")
                    continue
                except Exception as e:
                    logging.error(f"Unexpected error creating entity {i}: {e}")
                    errors.append(f"Entity {i}: Unexpected error")
                    continue
            
            self.operation_count += 1
            self._save_data()
            
            result = f"Successfully created {created_count} entities"
            if errors:
                result += f". {len(errors)} errors: {'; '.join(errors[:3])}"
                if len(errors) > 3:
                    result += f" and {len(errors) - 3} more"
            
            return result
    
    def create_relations(self, relations_data: List[Dict[str, Any]]) -> str:
        """Create multiple relations with enhanced validation."""
        with self.lock:
            created_count = 0
            errors = []
            current_time = datetime.now().isoformat()
            
            for i, rel_data in enumerate(relations_data):
                try:
                    # Validate entities exist
                    from_entity = rel_data.get("from_entity")
                    to_entity = rel_data.get("to_entity")
                    
                    if not from_entity or not to_entity:
                        errors.append(f"Relation {i}: Missing from_entity or to_entity")
                        continue
                    
                    if from_entity not in self.entities:
                        errors.append(f"Relation {i}: from_entity '{from_entity}' not found")
                        continue
                    
                    if to_entity not in self.entities:
                        errors.append(f"Relation {i}: to_entity '{to_entity}' not found")
                        continue
                    
                    relation = Relation(
                        from_entity=from_entity,
                        relation_type=rel_data.get("relation_type", "related_to"),
                        to_entity=to_entity,
                        confidence=max(0.0, min(1.0, rel_data.get("confidence", 1.0))),
                        metadata=rel_data.get("metadata", {}),
                        created_at=current_time,
                        source=rel_data.get("source", "user_input"),
                        bidirectional=rel_data.get("bidirectional", False)
                    )
                    
                    self.relations.append(relation)
                    self._update_indexes_for_relation(relation)
                    
                    # Update entity relation counts
                    self.entities[from_entity].relations_count += 1
                    self.entities[to_entity].relations_count += 1
                    
                    created_count += 1
                    
                except (TypeError, ValueError, KeyError) as e:
                    errors.append(f"Relation {i}: {str(e)}")
                    continue
                except Exception as e:
                    logging.error(f"Unexpected error creating relation {i}: {e}")
                    errors.append(f"Relation {i}: Unexpected error")
                    continue
            
            self.operation_count += 1
            self._save_data()
            
            result = f"Successfully created {created_count} relations"
            if errors:
                result += f". {len(errors)} errors: {'; '.join(errors[:3])}"
                if len(errors) > 3:
                    result += f" and {len(errors) - 3} more"
            
            return result
    
    def add_observations(self, observations_data: List[Dict[str, Any]]) -> str:
        """Add observations to existing entities."""
        with self.lock:
            updated_count = 0
            errors = []
            current_time = datetime.now().isoformat()
            
            for i, obs_data in enumerate(observations_data):
                try:
                    entity_name = obs_data.get("entity_name")
                    contents = obs_data.get("observations", [])
                    
                    if not entity_name:
                        errors.append(f"Observation {i}: Missing entity_name")
                        continue
                    
                    if entity_name not in self.entities:
                        errors.append(f"Observation {i}: Entity '{entity_name}' not found")
                        continue
                    
                    entity = self.entities[entity_name]
                    
                    # Add new observations
                    added_count = 0
                    for content in contents:
                        if isinstance(content, str) and content.strip() and content not in entity.observations:
                            entity.observations.append(content)
                            # Update observation index
                            words = content.lower().split()
                            for word in words:
                                if len(word) > 2:  # Skip very short words
                                    self.observation_index[word].add(entity_name)
                            added_count += 1
                    
                    if added_count > 0:
                        entity.updated_at = current_time
                        updated_count += 1
                    
                except (TypeError, ValueError, KeyError) as e:
                    errors.append(f"Observation {i}: {str(e)}")
                    continue
                except Exception as e:
                    logging.error(f"Unexpected error adding observation {i}: {e}")
                    errors.append(f"Observation {i}: Unexpected error")
                    continue
            
            self.operation_count += 1
            self._save_data()
            
            result = f"Successfully updated {updated_count} entities with new observations"
            if errors:
                result += f". {len(errors)} errors: {'; '.join(errors[:3])}"
                if len(errors) > 3:
                    result += f" and {len(errors) - 3} more"
            
            return result
    
    def advanced_search(self, query: str, limit: int = 10, min_score: float = 0.1) -> List[SearchResult]:
        """Advanced search with scoring and ranking - kept for compatibility."""
        # This method is now handled by the SearchTools class
        # but kept here for backward compatibility
        from tools.search_tools import OptimizedSearchEngine
        search_engine = OptimizedSearchEngine(self)
        return search_engine.advanced_search(query, limit, min_score)
    
    def get_entity_relationships(self, entity_name: str, max_depth: int = 2) -> Dict[str, Any]:
        """Get comprehensive relationship map for an entity."""
        if entity_name not in self.entities:
            return {"error": f"Entity '{entity_name}' not found"}
        
        visited = set()
        relationships = {"direct": [], "indirect": []}
        
        def explore_relationships(current_entity: str, depth: int):
            if depth > max_depth or current_entity in visited:
                return
            
            visited.add(current_entity)
            
            for relation in self.relation_index.get(current_entity, []):
                rel_info = {
                    "from": relation.from_entity,
                    "relation_type": relation.relation_type,
                    "to": relation.to_entity,
                    "confidence": relation.confidence,
                    "depth": depth
                }
                
                if depth == 1:
                    relationships["direct"].append(rel_info)
                else:
                    relationships["indirect"].append(rel_info)
                
                # Explore deeper
                if depth < max_depth:
                    explore_relationships(relation.to_entity, depth + 1)
        
        explore_relationships(entity_name, 1)
        
        return {
            "entity": entity_name,
            "total_direct_relations": len(relationships["direct"]),
            "total_indirect_relations": len(relationships["indirect"]),
            "relationships": relationships
        }
    
    def get_graph_statistics(self) -> GraphStats:
        """Generate comprehensive graph statistics."""
        entity_types = Counter(entity.entity_type for entity in self.entities.values())
        relation_types = Counter(rel.relation_type for rel in self.relations)
        
        # Calculate average observations per entity
        total_observations = sum(len(entity.observations) for entity in self.entities.values())
        avg_observations = total_observations / len(self.entities) if self.entities else 0
        
        # Find most connected entities
        connection_counts = Counter()
        for entity_name in self.entities:
            connection_counts[entity_name] = len(self.relation_index.get(entity_name, []))
        
        most_connected = connection_counts.most_common(10)
        
        # Calculate graph density
        n_entities = len(self.entities)
        max_possible_relations = n_entities * (n_entities - 1)
        density = len(self.relations) / max_possible_relations if max_possible_relations > 0 else 0
        
        return GraphStats(
            total_entities=len(self.entities),
            total_relations=len(self.relations),
            entity_types=dict(entity_types),
            relation_types=dict(relation_types),
            avg_observations_per_entity=avg_observations,
            most_connected_entities=most_connected,
            graph_density=density,
            created_at=datetime.now().isoformat()
        )
    
    def export_graph(self, format_type: str = "json") -> str:
        """Export the entire graph in various formats."""
        if format_type == "json":
            export_data = {
                "entities": {name: asdict(entity) for name, entity in self.entities.items()},
                "relations": [asdict(relation) for relation in self.relations],
                "statistics": asdict(self.get_graph_statistics()),
                "exported_at": datetime.now().isoformat()
            }
            return json.dumps(export_data, indent=2, ensure_ascii=False)
        
        elif format_type == "cypher":
            # Export as Cypher queries for Neo4j
            cypher_statements = []
            
            # Create entity statements
            for entity in self.entities.values():
                props = {
                    "name": entity.name,
                    "entityType": entity.entity_type,
                    "observations": entity.observations,
                    "createdAt": entity.created_at,
                    "confidence": entity.confidence_score
                }
                props_str = ", ".join(f"{k}: {json.dumps(v)}" for k, v in props.items())
                cypher_statements.append(f"CREATE (n:Entity {{{props_str}}})")
            
            # Create relation statements
            for relation in self.relations:
                cypher_statements.append(
                    f"MATCH (a:Entity {{name: {json.dumps(relation.from_entity)}}}), "
                    f"(b:Entity {{name: {json.dumps(relation.to_entity)}}}) "
                    f"CREATE (a)-[:{relation.relation_type.upper()} "
                    f"{{confidence: {relation.confidence}}}]->(b)"
                )
            
            return "\n".join(cypher_statements)
        
        else:
            return f"Unsupported export format: {format_type}"
    
    def cleanup_orphaned_relations(self) -> str:
        """Remove relations that reference non-existent entities."""
        with self.lock:
            original_count = len(self.relations)
            
            # Filter out orphaned relations
            self.relations = [
                rel for rel in self.relations 
                if rel.from_entity in self.entities and rel.to_entity in self.entities
            ]
            
            # Rebuild relation index
            self.relation_index.clear()
            for relation in self.relations:
                self._update_indexes_for_relation(relation)
            
            removed_count = original_count - len(self.relations)
            if removed_count > 0:
                self.operation_count += 1
                self._save_data()
            
            return f"Removed {removed_count} orphaned relations"


# Global knowledge graph instance
knowledge_graph = None

def register_tools(mcp):
    """Register all tools with the MCP server."""
    entity_tools = EntityTools(knowledge_graph)
    relation_tools = RelationTools(knowledge_graph)
    search_tools = SearchTools(knowledge_graph)
    graph_tools = GraphTools(knowledge_graph)
    
    # Entity management tools
    mcp.tool(entity_tools.create_entities)
    mcp.tool(entity_tools.delete_entities)
    mcp.tool(entity_tools.add_observations)
    mcp.tool(entity_tools.delete_observations)
    mcp.tool(entity_tools.get_entities_by_type)
    mcp.tool(entity_tools.get_entities_by_tag)
    mcp.tool(entity_tools.open_nodes)
    
    # Relation management tools
    mcp.tool(relation_tools.create_relations)
    mcp.tool(relation_tools.delete_relations)
    mcp.tool(relation_tools.get_entity_relationships)
    mcp.tool(relation_tools.cleanup_orphaned_relations)
    
    # Search tools
    mcp.tool(search_tools.search_nodes)
    
    # Graph tools
    mcp.tool(graph_tools.read_graph)
    mcp.tool(graph_tools.get_graph_statistics)
    mcp.tool(graph_tools.export_knowledge_graph)
    mcp.tool(graph_tools.create_backup)
    
    logging.info("All tools registered successfully")

@asynccontextmanager
async def lifespan(mcp: FastMCP):
    """Manage knowledge graph lifecycle."""
    global knowledge_graph
    try:
        knowledge_graph = OptimizedKnowledgeGraph()
        logging.info("Optimized Memory Server initialized")
        
        # Register tools after knowledge graph is initialized
        register_tools(mcp)
        
        yield
    except Exception as e:
        logging.error(f"Failed to initialize knowledge graph: {e}")
        raise
    finally:
        if knowledge_graph:
            try:
                knowledge_graph._save_data()
                logging.info("Knowledge graph saved on shutdown")
            except Exception as e:
                logging.error(f"Error saving on shutdown: {e}")


def main():
    """Initialize and run the optimized memory server with modular tools."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create server
    mcp = FastMCP(name="Optimized Memory Server", lifespan=lifespan)
    
    # Run server
    try:
        logging.info("Starting Optimized Memory Server...")
        mcp.run(show_banner=False)
    except KeyboardInterrupt:
        logging.info("Server shutdown requested")
    except Exception as e:
        logging.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()