#!/usr/bin/env python3
"""Test the comprehensive knowledge base."""

import json
from typing import List, Dict, Any

KNOWLEDGE_GRAPH_FILE = "comprehensive_mcp_knowledge_graph.json"

def load_knowledge_graph():
    with open(KNOWLEDGE_GRAPH_FILE, "r") as f:
        return json.load(f)

def search_nodes(query: str, knowledge_graph):
    results = []
    for name, data in knowledge_graph["entities"].items():
        if query.lower() in name.lower() or \
           query.lower() in data["entityType"].lower() or \
           any(query.lower() in obs.lower() for obs in data["observations"]):
            results.append({"name": name, "entityType": data["entityType"]})
    return results

def test_knowledge_base():
    print("TESTING COMPREHENSIVE KNOWLEDGE BASE")
    print("=" * 50)
    
    knowledge_graph = load_knowledge_graph()
    
    print(f"Total entities: {len(knowledge_graph['entities'])}")
    print(f"Total relations: {len(knowledge_graph['relations'])}")
    
    # Test searches
    test_queries = ["tested", "server", "github", "flake8", "pending", "claude"]
    
    for query in test_queries:
        results = search_nodes(query, knowledge_graph)
        print(f"\nSearch '{query}': {len(results)} results")
        for result in results[:3]:  # Show first 3
            print(f"  - {result['name']} ({result['entityType']})")
        if len(results) > 3:
            print(f"  ... and {len(results)-3} more")
    
    # Show entity types
    entity_types = {}
    for name, data in knowledge_graph["entities"].items():
        entity_type = data["entityType"]
        entity_types[entity_type] = entity_types.get(entity_type, 0) + 1
    
    print(f"\nEntity types:")
    for entity_type, count in entity_types.items():
        print(f"  - {entity_type}: {count}")

if __name__ == "__main__":
    test_knowledge_base()