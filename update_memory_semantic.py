#!/usr/bin/env python3
"""Update memory with semantic refactor server test results."""

import json

KNOWLEDGE_GRAPH_FILE = "comprehensive_mcp_knowledge_graph.json"

def load_knowledge_graph():
    with open(KNOWLEDGE_GRAPH_FILE, "r") as f:
        return json.load(f)

def save_knowledge_graph(graph):
    with open(KNOWLEDGE_GRAPH_FILE, "w") as f:
        json.dump(graph, f, indent=2)

def update_semantic_refactor_results():
    print("Updating memory with semantic refactor server test results...")
    
    knowledge_graph = load_knowledge_graph()
    
    # Update semantic-refactor-server entity with test results
    if "semantic-refactor-server" in knowledge_graph["entities"]:
        entity = knowledge_graph["entities"]["semantic-refactor-server"]
        
        # Update observations with test results
        updated_observations = []
        for obs in entity["observations"]:
            if obs == "STATUS: NOT YET TESTED":
                updated_observations.append("STATUS: FULLY TESTED AND WORKING")
            else:
                updated_observations.append(obs)
        
        # Add new test result observations
        test_results = [
            "TESTED RESULTS:",
            "  - find_unused_symbols(): WORKING - Found 16 unused symbols in test file",
            "  - Vulture integration: WORKING - Detected imports, variables, functions, classes",
            "  - Symbol confidence levels: 60-100% confidence ratings provided",
            "  - generate_code_summary(): WORKING - Generated function and class summaries",
            "  - Function analysis: Correctly identified inputs (data: list, multiplier: int) and outputs (list)",
            "  - Class analysis: Identified 3 methods in ExampleClass",
            "  - suggest_refactoring_pattern(): WORKING - Extract method pattern implemented",
            "  - Duplicate detection: Uses AST body hashing for comparison",
            "  - Performance: Fast analysis with detailed logging",
            "VULTURE OUTPUT EXAMPLE:",
            "  - unused import 'os' (90% confidence)",
            "  - unused variable 'UNUSED_CONSTANT' (60% confidence)", 
            "  - unused function 'dead_code_function' (60% confidence)",
            "AST ANALYSIS CAPABILITIES:",
            "  - Function parameter extraction with type annotations",
            "  - Return type identification from annotations",
            "  - Method counting in class definitions",
            "  - Accurate line number reporting"
        ]
        
        updated_observations.extend(test_results)
        entity["observations"] = updated_observations
        
        print("   Updated semantic-refactor-server with test results")
    
    # Update testing session
    if "MCP_Testing_Session_2025_07_20" in knowledge_graph["entities"]:
        session = knowledge_graph["entities"]["MCP_Testing_Session_2025_07_20"]
        
        # Update progress
        updated_observations = []
        for obs in session["observations"]:
            if "PROGRESS: 3 of 8 servers fully tested" in obs:
                updated_observations.append("PROGRESS: 4 of 8 servers fully tested (code-analysis, doc-validation, memory, semantic-refactor)")
            else:
                updated_observations.append(obs)
        
        session["observations"] = updated_observations
        print("   Updated testing session progress")
    
    # Update relation from pending to completed
    for relation in knowledge_graph["relations"]:
        if (relation["from"] == "MCP_Testing_Session_2025_07_20" and 
            relation["to"] == "semantic-refactor-server" and
            relation["relationType"] == "pending_test"):
            relation["relationType"] = "fully_tested"
            print("   Updated relation: semantic-refactor-server now fully tested")
    
    # Save updated knowledge graph
    save_knowledge_graph(knowledge_graph)
    print("   Knowledge base updated and saved!")
    
    # Show updated statistics
    tested_servers = 0
    pending_servers = 0
    
    for entity_name, entity_data in knowledge_graph["entities"].items():
        if entity_data["entityType"] == "MCP_Server":
            status_obs = [obs for obs in entity_data["observations"] if "STATUS:" in obs]
            if status_obs:
                status = status_obs[0]
                if "FULLY TESTED" in status:
                    tested_servers += 1
                elif "NOT YET TESTED" in status:
                    pending_servers += 1
    
    print(f"\n   Current Testing Status:")
    print(f"     - Fully Tested: {tested_servers} servers")
    print(f"     - Pending Test: {pending_servers} servers")

if __name__ == "__main__":
    update_semantic_refactor_results()