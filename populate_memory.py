#!/usr/bin/env python3
"""Populate memory server with our MCP testing findings."""

import json
import os
import sys

# Add memory server to path
sys.path.append(os.path.join(os.path.dirname(__file__), "global-mcp-servers", "memory"))

from main import (
    create_entities, create_relations, add_observations,
    read_graph, search_nodes, knowledge_graph, save_knowledge_graph
)

def populate_memory_with_findings():
    print("Populating Memory Server with MCP Testing Findings")
    print("=" * 60)
    
    # Clear existing data for clean start
    knowledge_graph["entities"] = {}
    knowledge_graph["relations"] = []
    
    # Create entities for our tested servers
    print("1. Creating MCP server entities...")
    entities = [
        {
            "name": "code-analysis-server",
            "entityType": "MCP_Server",
            "observations": [
                "Status: FULLY TESTED AND WORKING",
                "Uses flake8 for Python code linting",
                "Uses black for automatic code formatting",
                "Found 12 real issues in test file: unused imports, spacing, variables",
                "Successfully reformatted code with proper PEP8 compliance",
                "Tools: analyze_code, format_file, execute_process_command, confirm_proceed",
                "Security: Path validation prevents directory traversal",
                "Performance: Fast analysis with structured error output"
            ]
        },
        {
            "name": "doc-validation-server", 
            "entityType": "MCP_Server",
            "observations": [
                "Status: FULLY TESTED AND WORKING",
                "Validates Markdown and reST documentation files",
                "Auto-generates docstrings in Google/NumPy/reST styles",
                "Detected missing H1 headers and broken links in test markdown",
                "Successfully generated Google-style docstring with proper Args section",
                "Tools: validate_documentation, generate_docstrings",
                "Supports: Markdown, reST, Google/NumPy/Sphinx docstring styles",
                "Features: AST parsing, proper indentation, parameter detection"
            ]
        },
        {
            "name": "semantic-refactor-server",
            "entityType": "MCP_Server", 
            "observations": [
                "Status: NOT YET TESTED",
                "Uses Vulture for dead code detection",
                "AST analysis for refactoring opportunities", 
                "Tools: find_unused_symbols, suggest_refactoring_pattern, generate_code_summary",
                "Features: Duplicate code detection, extract method suggestions"
            ]
        },
        {
            "name": "test-runner-server",
            "entityType": "MCP_Server",
            "observations": [
                "Status: NOT YET TESTED", 
                "Extended timeout support (600 seconds)",
                "Test execution and reporting capabilities"
            ]
        },
        {
            "name": "critique-refine-server",
            "entityType": "MCP_Server",
            "observations": [
                "Status: NOT YET TESTED",
                "AI-powered code critique and refinement",
                "Multi-round improvement loops",
                "Integration with Google Gemini models"
            ]
        },
        {
            "name": "code-graph-server", 
            "entityType": "MCP_Server",
            "observations": [
                "Status: NOT YET TESTED",
                "Code relationship and dependency analysis",
                "Graph-based code understanding"
            ]
        },
        {
            "name": "memory-server",
            "entityType": "MCP_Server",
            "observations": [
                "Status: CURRENTLY TESTING",
                "Knowledge graph storage and retrieval",
                "Persistent memory across sessions",
                "Tools: create_entities, create_relations, add_observations, search_nodes, read_graph, open_nodes",
                "Storage: JSON-based knowledge graph file"
            ]
        },
        {
            "name": "github-mcp-server",
            "entityType": "MCP_Server", 
            "observations": [
                "Status: CONFIRMED WORKING",
                "100+ GitHub API tools available",
                "Comprehensive repository, issue, and PR management",
                "Requires GITHUB_PERSONAL_ACCESS_TOKEN",
                "Built in Go, uses stdio transport"
            ]
        }
    ]
    
    result = create_entities(entities)
    print(f"   {result}")
    
    # Create relations between entities
    print("\n2. Creating relationships...")
    relations = [
        {"from": "code-analysis-server", "relationType": "provides", "to": "Python code quality analysis"},
        {"from": "doc-validation-server", "relationType": "provides", "to": "Documentation validation and generation"},
        {"from": "semantic-refactor-server", "relationType": "provides", "to": "Code refactoring suggestions"},
        {"from": "test-runner-server", "relationType": "provides", "to": "Test execution services"},
        {"from": "critique-refine-server", "relationType": "provides", "to": "AI-powered code improvement"},
        {"from": "code-graph-server", "relationType": "provides", "to": "Code relationship analysis"},
        {"from": "memory-server", "relationType": "provides", "to": "Persistent knowledge storage"},
        {"from": "github-mcp-server", "relationType": "provides", "to": "GitHub API integration"},
        
        # Testing relationships
        {"from": "MCP_Testing_Session", "relationType": "completed_testing", "to": "code-analysis-server"},
        {"from": "MCP_Testing_Session", "relationType": "completed_testing", "to": "doc-validation-server"},
        {"from": "MCP_Testing_Session", "relationType": "confirmed_working", "to": "github-mcp-server"},
        {"from": "MCP_Testing_Session", "relationType": "currently_testing", "to": "memory-server"}
    ]
    
    # Add testing session entity
    test_session = [{
        "name": "MCP_Testing_Session",
        "entityType": "Test_Session",
        "observations": [
            "Date: July 20, 2025",
            "Goal: Test all cline-tool-foundry MCP servers",
            "Progress: 2 of 6 servers fully tested",
            "Method: Real code examples and actual tool execution",
            "Results: All tested tools working as designed",
            "Issues found: Server import paths needed fixing",
            "Environment: Windows with pyenv Python 3.12.10"
        ]
    }]
    
    create_entities(test_session)
    result = create_relations(relations)
    print(f"   {result}")
    
    # Test search functionality
    print("\n3. Testing search functionality...")
    search_result = search_nodes("code")
    print("   Search results for 'code':")
    results = json.loads(search_result)
    for result in results:
        print(f"     - {result['name']} ({result['entityType']})")
    
    # Save the knowledge graph
    print("\n4. Saving knowledge graph...")
    save_knowledge_graph(knowledge_graph)
    print("   Knowledge graph saved to file!")
    
    # Show final stats
    graph = read_graph()
    graph_data = json.loads(graph)
    print(f"\n5. Final Statistics:")
    print(f"   - Entities: {len(graph_data['entities'])}")
    print(f"   - Relations: {len(graph_data['relations'])}")
    print(f"   - Knowledge base ready for ongoing testing!")

if __name__ == "__main__":
    populate_memory_with_findings()