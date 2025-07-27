"""Graph management and utility tools for the memory graph server."""

import json
import logging
from datetime import datetime  
from typing import Dict, Any
from dataclasses import asdict


class GraphTools:
    """Tools for graph-level operations and utilities."""
    
    def __init__(self, knowledge_graph):
        """Initialize with knowledge graph reference."""
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)
    
    def read_graph(self) -> str:
        """Read the entire knowledge graph with enhanced formatting."""
        try:
            stats = self.kg.get_graph_statistics()
            
            graph_data = {
                "statistics": asdict(stats),
                "entities": {name: asdict(entity) for name, entity in self.kg.entities.items()},
                "relations": [asdict(relation) for relation in self.kg.relations],
                "last_accessed": datetime.now().isoformat()
            }
            
            self.logger.info(f"Read complete graph with {len(self.kg.entities)} entities and {len(self.kg.relations)} relations")
            return json.dumps(graph_data, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to read graph: {e}")
            return f"Error reading graph: {str(e)}"
    
    def get_graph_statistics(self) -> str:
        """Get comprehensive knowledge graph statistics and metrics."""
        try:
            stats = self.kg.get_graph_statistics()
            result = asdict(stats)
            
            # Add additional runtime statistics
            result["runtime_info"] = {
                "memory_usage_entities": len(self.kg.entities),
                "memory_usage_relations": len(self.kg.relations),
                "index_sizes": {
                    "entity_type_index": sum(len(s) for s in self.kg.entity_type_index.values()),
                    "relation_index": sum(len(relations) for relations in self.kg.relation_index.values()),
                    "tag_index": sum(len(s) for s in self.kg.tag_index.values()),
                    "observation_index": sum(len(s) for s in self.kg.observation_index.values())
                }
            }
            
            self.logger.debug("Generated comprehensive graph statistics")
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to get graph statistics: {e}")
            return f"Error retrieving statistics: {str(e)}"
    
    def export_knowledge_graph(self, format_type: str = "json") -> str:
        """Export the entire knowledge graph in various formats (json, cypher)."""
        try:
            if format_type not in ["json", "cypher"]:
                return f"Unsupported format type: {format_type}. Supported: json, cypher"
            
            result = self.kg.export_graph(format_type)
            self.logger.info(f"Exported knowledge graph in {format_type} format")
            return result
        except Exception as e:
            self.logger.error(f"Failed to export graph: {e}")
            return f"Error exporting graph: {str(e)}"
    
    def create_backup(self) -> str:
        """Manually create a backup of the knowledge graph."""
        try:
            self.kg._create_backup()
            result = "Backup created successfully"
            self.logger.info(result)
            return result
        except Exception as e:
            self.logger.error(f"Failed to create backup: {e}")
            return f"Error creating backup: {str(e)}"
    
    def get_backup_info(self) -> str:
        """Get information about available backups."""
        try:
            import os
            from pathlib import Path
            
            backup_files = list(self.kg.backup_dir.glob("knowledge_graph_backup_*.json"))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            backup_info = []
            for backup_file in backup_files:
                stat = backup_file.stat()
                backup_info.append({
                    "filename": backup_file.name,
                    "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    "size_bytes": stat.st_size,
                    "size_mb": round(stat.st_size / (1024 * 1024), 2)
                })
            
            result = {
                "backup_directory": str(self.kg.backup_dir),
                "total_backups": len(backup_info),
                "max_backups": self.kg.max_backups,
                "auto_backup_interval": self.kg.auto_backup_interval,
                "backups": backup_info
            }
            
            self.logger.debug(f"Retrieved info for {len(backup_info)} backups")
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to get backup info: {e}")
            return f"Error retrieving backup info: {str(e)}"
    
    def validate_graph_integrity(self) -> str:
        """Validate the integrity of the knowledge graph."""
        try:
            issues = []
            
            # Check for orphaned relations
            orphaned_relations = 0
            for relation in self.kg.relations:
                if (relation.from_entity not in self.kg.entities or 
                    relation.to_entity not in self.kg.entities):
                    orphaned_relations += 1
            
            if orphaned_relations > 0:
                issues.append(f"Found {orphaned_relations} orphaned relations")
            
            # Check index consistency
            indexed_entities = set()
            for entity_set in self.kg.entity_type_index.values():
                indexed_entities.update(entity_set)
            
            missing_from_index = set(self.kg.entities.keys()) - indexed_entities
            if missing_from_index:
                issues.append(f"Found {len(missing_from_index)} entities missing from type index")
            
            extra_in_index = indexed_entities - set(self.kg.entities.keys())
            if extra_in_index:
                issues.append(f"Found {len(extra_in_index)} extra entities in type index")
            
            # Check relation counts
            calculated_relation_counts = {}
            for entity_name in self.kg.entities:
                calculated_relation_counts[entity_name] = len(self.kg.relation_index.get(entity_name, []))
            
            count_mismatches = 0
            for entity_name, entity in self.kg.entities.items():
                if entity.relations_count != calculated_relation_counts.get(entity_name, 0):
                    count_mismatches += 1
            
            if count_mismatches > 0:
                issues.append(f"Found {count_mismatches} entities with incorrect relation counts")
            
            # Generate report
            result = {
                "validation_timestamp": datetime.now().isoformat(),
                "total_entities": len(self.kg.entities),
                "total_relations": len(self.kg.relations),
                "issues_found": len(issues),
                "issues": issues,
                "status": "PASS" if not issues else "ISSUES_FOUND"
            }
            
            if issues:
                self.logger.warning(f"Graph validation found {len(issues)} issues")
            else:
                self.logger.info("Graph validation passed - no issues found")
            
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to validate graph integrity: {e}")
            return f"Error validating graph: {str(e)}"