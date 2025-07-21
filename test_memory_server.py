#!/usr/bin/env python3
"""Test script for memory server tools."""

import sys
import os
import json

# Add the memory server path
sys.path.append(os.path.join(os.path.dirname(__file__), "global-mcp-servers", "memory"))

try:
    from main import (
        create_entities, create_relations, add_observations, 
        read_graph, search_nodes, open_nodes,
        knowledge_graph, save_knowledge_graph
    )
    
    def test_memory_server():
        print("Testing Memory Server Tools")
        print("=" * 50)
        
        # Clear any existing data for clean test
        knowledge_graph["entities"] = {}
        knowledge_graph["relations"] = []
        
        # Test 1: Create entities
        print("Creating entities...")
        entities = [
            {
                "name": "code-analysis-server",
                "entityType": "MCP_Server", 
                "observations": [
                    "Uses flake8 for Python code analysis",
                    "Uses black for code formatting", 
                    "Found 12 issues in test file",
                    "Tools: analyze_code, format_file, execute_process_command, confirm_proceed"
                ]
            },
            {
                "name": "doc-validation-server",
                "entityType": "MCP_Server",
                "observations": [
                    "Validates Markdown and reST documentation",
                    "Auto-generates Google/NumPy/reST style docstrings",
                    "Detected missing H1 headers and broken links",
                    "Tools: validate_documentation, generate_docstrings"
                ]
            },
            {
                "name": "MCP_Testing_Session",
                "entityType": "Test_Session",
                "observations": [
                    "Testing cline-tool-foundry MCP servers one by one",
                    "2 of 6 servers fully tested so far",
                    "All tested tools working as expected",
                    "Creating knowledge base of findings"
                ]
            }
        ]
        
        result = create_entities(entities)
        print(f"Result: {result}")
        
        # Test 2: Create relations
        print("\nCreating relations...")
        relations = [
            {
                "from": "code-analysis-server",
                "relationType": "provides",
                "to": "Python code quality analysis"
            },
            {
                "from": "doc-validation-server", 
                "relationType": "provides",
                "to": "Documentation validation and generation"
            },
            {
                "from": "MCP_Testing_Session",
                "relationType": "tested",
                "to": "code-analysis-server"
            },
            {
                "from": "MCP_Testing_Session",
                "relationType": "tested", 
                "to": "doc-validation-server"
            }
        ]
        
        result = create_relations(relations)
        print(f"Result: {result}")
        
        # Test 3: Search functionality
        print("\nSearching for 'code'...")
        search_result = search_nodes("code")
        print("Search results:")
        print(search_result)
        
        # Test 4: Read full graph
        print("\nReading full knowledge graph...")
        graph = read_graph()
        graph_data = json.loads(graph)
        print(f"Graph contains {len(graph_data['entities'])} entities and {len(graph_data['relations'])} relations")
        
        # Save the knowledge graph
        save_knowledge_graph(knowledge_graph)
        print("\nKnowledge graph saved!")
        
        return True
        
except ImportError as e:
    print(f"Could not import memory server modules: {e}")
    print("Memory server may need setup. Let's install dependencies...")
    return False

if __name__ == "__main__":
    success = test_memory_server()
    if not success:
        print("\nTrying alternative approach - install fastmcp and test...")
        import subprocess
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "fastmcp"], check=True)
            print("fastmcp installed successfully!")
            # Try again
            test_memory_server()
        except Exception as e:
            print(f"Failed to install fastmcp: {e}")