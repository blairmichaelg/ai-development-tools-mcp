#!/usr/bin/env python3

import sys
import logging
from fastmcp import FastMCP
from typing import List, Dict, Any
import json
import os

# Knowledge graph data
KNOWLEDGE_GRAPH_FILE = "knowledge_graph.json"

def load_knowledge_graph():
    if os.path.exists(KNOWLEDGE_GRAPH_FILE):
        with open(KNOWLEDGE_GRAPH_FILE, "r") as f:
            return json.load(f)
    return {"entities": {}, "relations": []}

def save_knowledge_graph(graph):
    with open(KNOWLEDGE_GRAPH_FILE, "w") as f:
        json.dump(graph, f, indent=2)

def main():
    """Initialize and run the memory server with strict stdio compliance."""
    # CRITICAL: Redirect all logging to stderr to prevent stdout pollution
    logging.basicConfig(
        level=logging.ERROR,
        stream=sys.stderr,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    knowledge_graph = load_knowledge_graph()
    
    # Create server with minimal configuration
    mcp = FastMCP(name="Memory Server")

    @mcp.tool
    def create_entities(entities: List[Dict[str, Any]]):
        """Create multiple new entities in the knowledge graph"""
        for entity in entities:
            knowledge_graph["entities"][entity["name"]] = {
                "entityType": entity["entityType"],
                "observations": entity["observations"]
            }
        return f"Successfully created {len(entities)} entities."

    @mcp.tool
    def create_relations(relations: List[Dict[str, Any]]):
        """Create multiple new relations between entities in the knowledge graph. Relations should be in active voice"""
        for relation in relations:
            knowledge_graph["relations"].append(relation)
        return f"Successfully created {len(relations)} relations."

    @mcp.tool
    def add_observations(observations: List[Dict[str, Any]]):
        """Add new observations to existing entities in the knowledge graph"""
        for obs in observations:
            entity_name = obs["entityName"]
            if entity_name in knowledge_graph["entities"]:
                knowledge_graph["entities"][entity_name]["observations"].extend(obs["contents"])
        return f"Successfully added observations to {len(observations)} entities."

    @mcp.tool
    def delete_entities(entityNames: List[str]):
        """Delete multiple entities and their associated relations from the knowledge graph"""
        for name in entityNames:
            if name in knowledge_graph["entities"]:
                del knowledge_graph["entities"][name]
                # Remove relations involving the deleted entity
                knowledge_graph["relations"] = [
                    r for r in knowledge_graph["relations"]
                    if r["from"] != name and r["to"] != name
                ]
        return f"Successfully deleted {len(entityNames)} entities."

    @mcp.tool
    def delete_observations(deletions: List[Dict[str, Any]]):
        """Delete specific observations from entities in the knowledge graph"""
        for deletion in deletions:
            entity_name = deletion["entityName"]
            if entity_name in knowledge_graph["entities"]:
                current_observations = knowledge_graph["entities"][entity_name]["observations"]
                knowledge_graph["entities"][entity_name]["observations"] = [
                    obs for obs in current_observations if obs not in deletion["contents"]
                ]
        return f"Successfully processed {len(deletions)} observation deletions."

    @mcp.tool
    def delete_relations(relations: List[Dict[str, Any]]):
        """Delete multiple relations from the knowledge graph"""
        for relation_to_delete in relations:
            knowledge_graph["relations"] = [
                r for r in knowledge_graph["relations"]
                if not (
                    r["from"] == relation_to_delete["from"] and
                    r["relationType"] == relation_to_delete["relationType"] and
                    r["to"] == relation_to_delete["to"]
                )
            ]
        return f"Successfully deleted {len(relations)} relations."

    @mcp.tool
    def read_graph():
        """Read the entire knowledge graph"""
        return json.dumps(knowledge_graph, indent=2)

    @mcp.tool
    def search_nodes(query: str):
        """Search for nodes in the knowledge graph based on a query"""
        results = []
        for name, data in knowledge_graph["entities"].items():
            if query.lower() in name.lower() or \
               query.lower() in data["entityType"].lower() or \
               any(query.lower() in obs.lower() for obs in data["observations"]):
                results.append({"name": name, "entityType": data["entityType"], "observations": data["observations"]})
        return json.dumps(results, indent=2)

    @mcp.tool
    def open_nodes(names: List[str]):
        """Open specific nodes in the knowledge graph by their names"""
        nodes = {}
        for name in names:
            if name in knowledge_graph["entities"]:
                nodes[name] = knowledge_graph["entities"][name]
        return json.dumps(nodes, indent=2)

    save_knowledge_graph(knowledge_graph)
    # Run with stdio transport and banner disabled
    mcp.run(show_banner=False)

if __name__ == "__main__":
    main()