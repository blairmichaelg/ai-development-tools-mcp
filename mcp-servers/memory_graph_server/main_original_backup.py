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

# Enhanced data models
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

class EnhancedKnowledgeGraph:
    """Enhanced knowledge graph with advanced capabilities."""
    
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
        
        # Indexes for fast lookups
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
        
        # Load existing data
        self._load_data()
        
        # Start background tasks
        self._start_background_tasks()
    
    def _load_data(self):
        """Load knowledge graph data from files."""
        logging.info("Loading knowledge graph data...")
        
        # Load entities
        if self.entities_file.exists():
            try:
                with open(self.entities_file, 'r', encoding='utf-8') as f:
                    entities_data = json.load(f)
                    for name, data in entities_data.items():
                        entity = Entity(**data)
                        self.entities[name] = entity
                        self._update_indexes_for_entity(entity)
            except Exception as e:
                logging.error(f"Failed to load entities: {e}")
        
        # Load relations
        if self.relations_file.exists():
            try:
                with open(self.relations_file, 'r', encoding='utf-8') as f:
                    relations_data = json.load(f)
                    for rel_data in relations_data:
                        relation = Relation(**rel_data)
                        self.relations.append(relation)
                        self._update_indexes_for_relation(relation)
            except Exception as e:
                logging.error(f"Failed to load relations: {e}")
        
        # Load metadata
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    self.metadata = json.load(f)
            except Exception as e:
                logging.error(f"Failed to load metadata: {e}")
        
        logging.info(f"Loaded {len(self.entities)} entities and {len(self.relations)} relations")
    
    def _save_data(self):
        """Save knowledge graph data to files."""
        with self.lock:
            try:
                # Save entities
                entities_data = {name: asdict(entity) for name, entity in self.entities.items()}
                with open(self.entities_file, 'w', encoding='utf-8') as f:
                    json.dump(entities_data, f, indent=2, ensure_ascii=False)
                
                # Save relations
                relations_data = [asdict(relation) for relation in self.relations]
                with open(self.relations_file, 'w', encoding='utf-8') as f:
                    json.dump(relations_data, f, indent=2, ensure_ascii=False)
                
                # Save metadata
                self.metadata['last_saved'] = datetime.now().isoformat()
                with open(self.metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(self.metadata, f, indent=2, ensure_ascii=False)
                
                logging.debug("Knowledge graph data saved successfully")
            except Exception as e:
                logging.error(f"Failed to save data: {e}")
    
    def _update_indexes_for_entity(self, entity: Entity):
        """Update indexes when entity is added/modified."""
        self.entity_type_index[entity.entity_type].add(entity.name)
        for tag in entity.tags:
            self.tag_index[tag].add(entity.name)
        for obs in entity.observations:
            words = obs.lower().split()
            for word in words:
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
        """Start background maintenance tasks."""
        def backup_task():
            while True:
                time.sleep(self.auto_backup_interval)
                current_time = time.time()
                if current_time - self.last_backup_time > self.auto_backup_interval:
                    self._create_backup()
                    self.last_backup_time = current_time
        
        backup_thread = threading.Thread(target=backup_task, daemon=True)
        backup_thread.start()
    
    def _create_backup(self):
        """Create automatic backup of the knowledge graph."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = self.backup_dir / f"knowledge_graph_backup_{timestamp}.json"
            
            backup_data = {
                "entities": {name: asdict(entity) for name, entity in self.entities.items()},
                "relations": [asdict(relation) for relation in self.relations],
                "metadata": self.metadata,
                "backup_created_at": datetime.now().isoformat()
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
    
    # Enhanced API methods
    def create_entities(self, entities_data: List[Dict[str, Any]]) -> str:
        """Create multiple entities with enhanced validation and indexing."""
        logging.info(f"create_entities called with {len(entities_data)} entities")
        with self.lock:
            created_count = 0
            current_time = datetime.now().isoformat()
            
            for entity_data in entities_data:
                try:
                    logging.info(f"Processing entity data: {entity_data}")
                    # Validate required fields
                    if "name" not in entity_data or "entity_type" not in entity_data:
                        logging.warning(f"Missing required fields in entity data: {entity_data}")
                        continue
                    
                    name = entity_data["name"]
                    
                    # Create enhanced entity
                    entity = Entity(
                        name=name,
                        entity_type=entity_data["entity_type"],
                        observations=entity_data.get("observations", []),
                        metadata=entity_data.get("metadata", {}),
                        created_at=current_time,
                        updated_at=current_time,
                        tags=entity_data.get("tags", []),
                        confidence_score=entity_data.get("confidence", 1.0),
                        source=entity_data.get("source", "user_input")
                    )
                    
                    self.entities[name] = entity
                    self._update_indexes_for_entity(entity)
                    created_count += 1
                    
                except Exception as e:
                    logging.error(f"Failed to create entity: {e}")
                    continue
            
            self._save_data()
            return f"Successfully created {created_count} entities"
    
    def create_relations(self, relations_data: List[Dict[str, Any]]) -> str:
        """Create multiple relations with validation."""
        with self.lock:
            created_count = 0
            current_time = datetime.now().isoformat()
            
            for rel_data in relations_data:
                try:
                    # Validate entities exist
                    from_entity = rel_data.get("from_entity")
                    to_entity = rel_data.get("to_entity")
                    
                    if not from_entity or not to_entity:
                        continue
                    
                    if from_entity not in self.entities or to_entity not in self.entities:
                        continue
                    
                    relation = Relation(
                        from_entity=from_entity,
                        relation_type=rel_data.get("relation_type", "related_to"),
                        to_entity=to_entity,
                        confidence=rel_data.get("confidence", 1.0),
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
                    
                except Exception as e:
                    logging.error(f"Failed to create relation: {e}")
                    continue
            
            self._save_data()
            return f"Successfully created {created_count} relations"
    
    def add_observations(self, observations_data: List[Dict[str, Any]]) -> str:
        """Add observations to existing entities."""
        with self.lock:
            updated_count = 0
            current_time = datetime.now().isoformat()
            
            for obs_data in observations_data:
                entity_name = obs_data.get("entity_name")
                contents = obs_data.get("observations", [])
                
                if entity_name in self.entities:
                    entity = self.entities[entity_name]
                    
                    # Add new observations
                    for content in contents:
                        if content not in entity.observations:
                            entity.observations.append(content)
                            # Update observation index
                            words = content.lower().split()
                            for word in words:
                                self.observation_index[word].add(entity_name)
                    
                    entity.updated_at = current_time
                    updated_count += 1
            
            self._save_data()
            return f"Successfully updated {updated_count} entities with new observations"
    
    def advanced_search(self, query: str, limit: int = 10, min_score: float = 0.1) -> List[SearchResult]:
        """Advanced search with scoring and ranking."""
        results = []
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        for entity_name, entity in self.entities.items():
            score = 0.0
            match_reasons = []
            
            # Exact name match (highest score)
            if query_lower == entity_name.lower():
                score += 10.0
                match_reasons.append("exact_name_match")
            elif query_lower in entity_name.lower():
                score += 5.0
                match_reasons.append("partial_name_match")
            
            # Entity type match
            if query_lower in entity.entity_type.lower():
                score += 3.0
                match_reasons.append("entity_type_match")
            
            # Tag matches
            for tag in entity.tags:
                if query_lower in tag.lower():
                    score += 2.0
                    match_reasons.append("tag_match")
            
            # Observation matches
            observation_matches = 0
            for obs in entity.observations:
                obs_lower = obs.lower()
                if query_lower in obs_lower:
                    score += 1.0
                    observation_matches += 1
                
                # Word overlap scoring
                obs_words = set(obs_lower.split())
                word_overlap = len(query_words.intersection(obs_words))
                if word_overlap > 0:
                    score += word_overlap * 0.5
            
            if observation_matches > 0:
                match_reasons.append(f"observation_match_x{observation_matches}")
            
            # Metadata matches
            for key, value in entity.metadata.items():
                if isinstance(value, str) and query_lower in value.lower():
                    score += 0.5
                    match_reasons.append("metadata_match")
            
            # Apply confidence score multiplier
            score *= entity.confidence_score
            
            if score >= min_score:
                # Get related entities
                related_entities = [
                    rel.to_entity for rel in self.relation_index.get(entity_name, [])
                ][:5]  # Top 5 related entities
                
                result = SearchResult(
                    entity_name=entity_name,
                    entity_type=entity.entity_type,
                    match_score=score,
                    match_reason=", ".join(match_reasons),
                    observations=entity.observations[:3],  # First 3 observations
                    related_entities=related_entities
                )
                results.append(result)
        
        # Sort by score and limit results
        results.sort(key=lambda x: x.match_score, reverse=True)
        return results[:limit]
    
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
            self._save_data()
            
            return f"Removed {removed_count} orphaned relations"

# Global knowledge graph instance
knowledge_graph = None

@asynccontextmanager
async def lifespan(mcp: FastMCP):
    """Manage knowledge graph lifecycle."""
    global knowledge_graph
    knowledge_graph = EnhancedKnowledgeGraph()
    logging.info("Enhanced Memory Server initialized")
    yield
    if knowledge_graph:
        knowledge_graph._save_data()
        logging.info("Knowledge graph saved on shutdown")

def main():
    """Initialize and run the enhanced memory server."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create server
    mcp = FastMCP(name="Enhanced Memory Server", lifespan=lifespan)
    
    # Original API tools (enhanced)
    @mcp.tool
    def create_entities(entities: List[Dict[str, Any]]) -> str:
        """Create multiple new entities in the knowledge graph with enhanced metadata."""
        # Normalize parameter names for backward compatibility
        normalized_entities = []
        for entity in entities:
            normalized = entity.copy()
            # Handle both entityType and entity_type
            if "entityType" in normalized and "entity_type" not in normalized:
                normalized["entity_type"] = normalized.pop("entityType")
            normalized_entities.append(normalized)
        return knowledge_graph.create_entities(normalized_entities)
    
    @mcp.tool
    def create_relations(relations: List[Dict[str, Any]]) -> str:
        """Create multiple new relations between entities with validation and confidence scoring."""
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
        return knowledge_graph.create_relations(normalized_relations)
    
    @mcp.tool
    def add_observations(observations: List[Dict[str, Any]]) -> str:
        """Add new observations to existing entities with indexing."""
        # Normalize parameter names for backward compatibility
        normalized_observations = []
        for obs in observations:
            normalized = obs.copy()
            # Handle both entityName and entity_name
            if "entityName" in normalized and "entity_name" not in normalized:
                normalized["entity_name"] = normalized.pop("entityName")
            normalized_observations.append(normalized)
        return knowledge_graph.add_observations(normalized_observations)
    
    @mcp.tool
    def delete_entities(entityNames: List[str]) -> str:
        """Delete multiple entities and their associated relations from the knowledge graph."""
        with knowledge_graph.lock:
            deleted_count = 0
            for name in entityNames:
                if name in knowledge_graph.entities:
                    # Remove from indexes
                    entity = knowledge_graph.entities[name]
                    knowledge_graph.entity_type_index[entity.entity_type].discard(name)
                    for tag in entity.tags:
                        knowledge_graph.tag_index[tag].discard(name)
                    
                    # Delete entity
                    del knowledge_graph.entities[name]
                    deleted_count += 1
            
            # Remove orphaned relations
            knowledge_graph.cleanup_orphaned_relations()
            knowledge_graph._save_data()
            
            return f"Successfully deleted {deleted_count} entities"
    
    @mcp.tool
    def delete_observations(deletions: List[Dict[str, Any]]) -> str:
        """Delete specific observations from entities with index updates."""
        with knowledge_graph.lock:
            processed_count = 0
            for deletion in deletions:
                entity_name = deletion["entity_name"]
                contents_to_remove = deletion["contents"]
                
                if entity_name in knowledge_graph.entities:
                    entity = knowledge_graph.entities[entity_name]
                    
                    # Remove observations and update indexes
                    for content in contents_to_remove:
                        if content in entity.observations:
                            entity.observations.remove(content)
                            # Update observation index
                            words = content.lower().split()
                            for word in words:
                                knowledge_graph.observation_index[word].discard(entity_name)
                    
                    entity.updated_at = datetime.now().isoformat()
                    processed_count += 1
            
            knowledge_graph._save_data()
            return f"Successfully processed {processed_count} observation deletions"
    
    @mcp.tool
    def delete_relations(relations: List[Dict[str, Any]]) -> str:
        """Delete multiple relations from the knowledge graph with index updates."""
        with knowledge_graph.lock:
            original_count = len(knowledge_graph.relations)
            
            for relation_to_delete in relations:
                knowledge_graph.relations = [
                    r for r in knowledge_graph.relations
                    if not (
                        r.from_entity == relation_to_delete.get("from_entity") and
                        r.relation_type == relation_to_delete.get("relation_type") and
                        r.to_entity == relation_to_delete.get("to_entity")
                    )
                ]
            
            # Rebuild relation index
            knowledge_graph.relation_index.clear()
            for relation in knowledge_graph.relations:
                knowledge_graph._update_indexes_for_relation(relation)
            
            deleted_count = original_count - len(knowledge_graph.relations)
            knowledge_graph._save_data()
            
            return f"Successfully deleted {deleted_count} relations"
    
    @mcp.tool
    def read_graph() -> str:
        """Read the entire knowledge graph with enhanced formatting."""
        stats = knowledge_graph.get_graph_statistics()
        
        graph_data = {
            "statistics": asdict(stats),
            "entities": {name: asdict(entity) for name, entity in knowledge_graph.entities.items()},
            "relations": [asdict(relation) for relation in knowledge_graph.relations],
            "last_accessed": datetime.now().isoformat()
        }
        
        return json.dumps(graph_data, indent=2, ensure_ascii=False)
    
    @mcp.tool
    def search_nodes(query: str) -> str:
        """Advanced search for nodes with scoring and ranking."""
        results = knowledge_graph.advanced_search(query)
        search_results = [asdict(result) for result in results]
        
        return json.dumps({
            "query": query,
            "total_results": len(search_results),
            "results": search_results,
            "search_timestamp": datetime.now().isoformat()
        }, indent=2, ensure_ascii=False)
    
    @mcp.tool
    def open_nodes(names: List[str]) -> str:
        """Open specific nodes with enhanced relationship information."""
        nodes_data = {}
        
        for name in names:
            if name in knowledge_graph.entities:
                entity = knowledge_graph.entities[name]
                relationships = knowledge_graph.get_entity_relationships(name, max_depth=1)
                
                nodes_data[name] = {
                    **asdict(entity),
                    "relationships": relationships
                }
        
        return json.dumps({
            "requested_nodes": names,
            "found_nodes": len(nodes_data),
            "nodes": nodes_data,
            "accessed_at": datetime.now().isoformat()
        }, indent=2, ensure_ascii=False)
    
    # New enhanced tools
    @mcp.tool
    def get_graph_statistics() -> str:
        """Get comprehensive knowledge graph statistics and metrics."""
        stats = knowledge_graph.get_graph_statistics()
        return json.dumps(asdict(stats), indent=2, ensure_ascii=False)
    
    @mcp.tool
    def get_entity_relationships(entity_name: str, max_depth: int = 2) -> str:
        """Get comprehensive relationship map for an entity with configurable depth."""
        relationships = knowledge_graph.get_entity_relationships(entity_name, max_depth)
        return json.dumps(relationships, indent=2, ensure_ascii=False)
    
    @mcp.tool
    def export_knowledge_graph(format_type: str = "json") -> str:
        """Export the entire knowledge graph in various formats (json, cypher)."""
        return knowledge_graph.export_graph(format_type)
    
    @mcp.tool
    def cleanup_orphaned_relations() -> str:
        """Remove relations that reference non-existent entities."""
        return knowledge_graph.cleanup_orphaned_relations()
    
    @mcp.tool
    def get_entities_by_type(entity_type: str) -> str:
        """Get all entities of a specific type."""
        entity_names = knowledge_graph.entity_type_index.get(entity_type, set())
        entities = {
            name: asdict(knowledge_graph.entities[name])
            for name in entity_names
            if name in knowledge_graph.entities
        }
        
        return json.dumps({
            "entity_type": entity_type,
            "count": len(entities),
            "entities": entities
        }, indent=2, ensure_ascii=False)
    
    @mcp.tool
    def get_entities_by_tag(tag: str) -> str:
        """Get all entities with a specific tag."""
        entity_names = knowledge_graph.tag_index.get(tag, set())
        entities = {
            name: asdict(knowledge_graph.entities[name])
            for name in entity_names
            if name in knowledge_graph.entities
        }
        
        return json.dumps({
            "tag": tag,
            "count": len(entities),
            "entities": entities
        }, indent=2, ensure_ascii=False)
    
    @mcp.tool
    def create_backup() -> str:
        """Manually create a backup of the knowledge graph."""
        knowledge_graph._create_backup()
        return "Backup created successfully"
    
    # Run server
    try:
        logging.info("Starting Enhanced Memory Server...")
        mcp.run(show_banner=False)
    except KeyboardInterrupt:
        logging.info("Server shutdown requested")
    except Exception as e:
        logging.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()