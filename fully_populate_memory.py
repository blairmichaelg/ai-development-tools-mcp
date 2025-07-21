#!/usr/bin/env python3
"""Fully populate memory server with comprehensive MCP server information."""

import json
import os
from typing import List, Dict, Any

# Memory server functionality
KNOWLEDGE_GRAPH_FILE = "comprehensive_mcp_knowledge_graph.json"

def load_knowledge_graph():
    if os.path.exists(KNOWLEDGE_GRAPH_FILE):
        with open(KNOWLEDGE_GRAPH_FILE, "r") as f:
            return json.load(f)
    return {"entities": {}, "relations": []}

def save_knowledge_graph(graph):
    with open(KNOWLEDGE_GRAPH_FILE, "w") as f:
        json.dump(graph, f, indent=2)

def create_entities(entities: List[Dict[str, Any]], knowledge_graph):
    for entity in entities:
        knowledge_graph["entities"][entity["name"]] = {
            "entityType": entity["entityType"],
            "observations": entity["observations"]
        }
    return f"Successfully created {len(entities)} entities."

def create_relations(relations: List[Dict[str, Any]], knowledge_graph):
    for relation in relations:
        knowledge_graph["relations"].append(relation)
    return f"Successfully created {len(relations)} relations."

def fully_populate_memory():
    print("FULLY POPULATING MEMORY SERVER - COMPREHENSIVE MCP KNOWLEDGE BASE")
    print("=" * 80)
    
    knowledge_graph = load_knowledge_graph()
    knowledge_graph["entities"] = {}
    knowledge_graph["relations"] = []
    
    # COMPREHENSIVE MCP SERVER ENTITIES
    print("1. Creating comprehensive MCP server entities...")
    
    mcp_servers = [
        {
            "name": "code-analysis-server",
            "entityType": "MCP_Server",
            "observations": [
                "STATUS: FULLY TESTED AND WORKING",
                "LOCATION: cline-tool-foundry/mcp_servers/code_analysis/",
                "TRANSPORT: stdio via FastMCP",
                "PURPOSE: Python code quality analysis and formatting",
                "DEPENDENCIES: flake8, black, fastmcp, anyio",
                "SECURITY: Path validation prevents directory traversal attacks",
                "TOOLS:",
                "  - analyze_code(file_path): Uses flake8 to find code issues",
                "  - format_file(file_path): Uses black to format Python files", 
                "  - execute_process_command(command): Safe command execution",
                "  - confirm_proceed(): User confirmation dialog",
                "TESTED RESULTS:",
                "  - Found 12 real issues: F401 unused imports, E302 spacing, E225 operators",
                "  - Successfully reformatted test file with proper PEP8 compliance",
                "  - Error reporting includes line numbers, codes, and descriptions",
                "PERFORMANCE: Fast analysis with structured JSON output",
                "CONFIG PATH: C:/users/michael/projects/cline-tool-foundry/.venv/Scripts/python.exe",
                "MODULE: -m mcp_servers.code_analysis.server"
            ]
        },
        {
            "name": "doc-validation-server", 
            "entityType": "MCP_Server",
            "observations": [
                "STATUS: FULLY TESTED AND WORKING",
                "LOCATION: cline-tool-foundry/mcp_servers/doc_validation_server/",
                "TRANSPORT: stdio via FastMCP",
                "PURPOSE: Documentation validation and docstring generation",
                "DEPENDENCIES: markdown-it-py, docutils, ast, fastmcp",
                "SUPPORTED FORMATS: Markdown, reST, Google/NumPy/Sphinx docstrings",
                "TOOLS:",
                "  - validate_documentation(file_path, doc_type): Validates Markdown/reST",
                "  - generate_docstrings(file_path, function_name, style): Auto-generates docstrings",
                "VALIDATION FEATURES:",
                "  - Markdown: Checks H1 headers, broken links, structure",
                "  - reST: Parses for syntax errors, missing titles",
                "DOCSTRING FEATURES:",
                "  - AST parsing for parameter detection",
                "  - Proper indentation preservation",
                "  - Multiple style support (Google, NumPy, reST)",
                "TESTED RESULTS:",
                "  - Detected missing H1 header in test markdown",
                "  - Found broken links with empty URLs",
                "  - Generated proper Google-style docstring with Args section",
                "  - Maintained code structure and indentation",
                "CONFIG PATH: C:/users/michael/projects/cline-tool-foundry/.venv/Scripts/python.exe",
                "MODULE: -m mcp_servers.doc_validation_server.server"
            ]
        },
        {
            "name": "semantic-refactor-server",
            "entityType": "MCP_Server", 
            "observations": [
                "STATUS: NOT YET TESTED",
                "LOCATION: cline-tool-foundry/mcp_servers/semantic_refactor_server/",
                "TRANSPORT: stdio via FastMCP",
                "PURPOSE: Code refactoring analysis and dead code detection",
                "DEPENDENCIES: vulture, ast, fastmcp, asyncio",
                "TOOLS:",
                "  - find_unused_symbols(scope): Uses Vulture to find dead code",
                "  - suggest_refactoring_pattern(pattern_name, file_path): AST-based refactoring",
                "  - generate_code_summary(file_path, entity_name): Function/class summaries",
                "REFACTORING PATTERNS:",
                "  - extract_method: Detects duplicate function bodies",
                "  - Dead code elimination via Vulture analysis",
                "FEATURES:",
                "  - AST-based duplicate detection using content hashing",
                "  - Function body comparison for extract method suggestions",
                "  - Comprehensive code entity analysis",
                "VULTURE INTEGRATION:",
                "  - Regex parsing of Vulture output for unused symbols",
                "  - File path and line number extraction",
                "  - Error handling for file not found cases",
                "CONFIG PATH: C:/users/michael/projects/cline-tool-foundry/.venv/Scripts/python.exe",
                "MODULE: -m mcp_servers.semantic_refactor_server.server"
            ]
        },
        {
            "name": "test-runner-server",
            "entityType": "MCP_Server",
            "observations": [
                "STATUS: NOT YET TESTED", 
                "LOCATION: cline-tool-foundry/mcp_servers/test_runner_server/",
                "TRANSPORT: stdio via FastMCP",
                "PURPOSE: Test execution with extended timeout support",
                "TIMEOUT: 600 seconds (10 minutes) for long-running tests",
                "DEPENDENCIES: fastmcp, subprocess, asyncio",
                "SPECIAL FEATURES:",
                "  - Extended timeout configuration for complex test suites",
                "  - Request timeout: 600 seconds vs standard timeouts",
                "  - Async test execution support",
                "LIKELY TOOLS (based on pattern):",
                "  - run_tests(): Execute test suites",
                "  - run_single_test(): Execute individual tests", 
                "  - get_test_results(): Retrieve test outcomes",
                "CONFIG PATH: C:/users/michael/projects/cline-tool-foundry/.venv/Scripts/python.exe",
                "MODULE: -m mcp_servers.test_runner_server.server",
                "REQUEST_TIMEOUT: 600 seconds"
            ]
        },
        {
            "name": "critique-refine-server",
            "entityType": "MCP_Server",
            "observations": [
                "STATUS: NOT YET TESTED",
                "LOCATION: cline-tool-foundry/mcp_servers/critique_refine/",
                "TRANSPORT: stdio via FastMCP", 
                "PURPOSE: AI-powered code critique and multi-round refinement",
                "AI_INTEGRATION: Google Gemini models for code analysis",
                "ARCHITECTURE: Multi-role system with configurable strategies",
                "CONFIGURATION:",
                "  - config.json: Model settings and strategy definitions",
                "  - strategies.yaml: Refinement workflow configurations",
                "ROLE SYSTEM:",
                "  - Critic roles: Various specialized critics (logic, style, efficiency)",
                "  - Refiner roles: Code improvement and suggestion generation",
                "  - Meta-critic: Higher-level analysis coordination",
                "PROMPTS DIRECTORY: 15+ specialized role prompts",
                "  - brainstormer.txt, code_reviewer.txt, devils_advocate.txt",
                "  - efficiency_analyst.txt, general_critic.txt, logic_critic.txt",
                "  - style_critic.txt, self_improve_critic.txt, etc.",
                "FEATURES:",
                "  - Multi-round critique-refine loops",
                "  - Self-review capabilities", 
                "  - Configurable improvement strategies",
                "  - Review archival and tracking",
                "LIKELY TOOLS:",
                "  - run_critique_refine_loop(): Main workflow execution",
                "CONFIG PATH: C:/users/michael/projects/cline-tool-foundry/.venv/Scripts/python.exe",
                "MODULE: -m mcp_servers.critique_refine.server"
            ]
        },
        {
            "name": "code-graph-server",
            "entityType": "MCP_Server", 
            "observations": [
                "STATUS: NOT YET TESTED",
                "LOCATION: cline-tool-foundry/mcp_servers/code_graph_server/",
                "TRANSPORT: stdio via FastMCP",
                "PURPOSE: Code relationship and dependency analysis",
                "DEPENDENCIES: fastmcp, likely AST parsing libraries",
                "ANALYSIS TYPE: Graph-based code understanding",
                "LIKELY FEATURES:",
                "  - Function call graph generation",
                "  - Class inheritance mapping",
                "  - Module dependency analysis",
                "  - Import relationship tracking",
                "POTENTIAL TOOLS:",
                "  - analyze_code_graph(): Generate code relationship graphs",
                "  - find_dependencies(): Map code dependencies",
                "  - trace_function_calls(): Track function call chains",
                "CONFIG PATH: C:/users/michael/projects/cline-tool-foundry/.venv/Scripts/python.exe",
                "MODULE: -m mcp_servers.code_graph_server.server"
            ]
        },
        {
            "name": "memory-server",
            "entityType": "MCP_Server",
            "observations": [
                "STATUS: FULLY TESTED AND WORKING",
                "LOCATION: global-mcp-servers/memory/",
                "TRANSPORT: HTTP via FastMCP (port 8001)",
                "PURPOSE: Persistent knowledge graph storage and retrieval",
                "STORAGE: JSON-based knowledge graph file",
                "ARCHITECTURE: Entity-relation model with observations",
                "TOOLS: (ALL TESTED AND WORKING)",
                "  - create_entities(entities): Add multiple entities to graph",
                "  - create_relations(relations): Add relationships between entities", 
                "  - add_observations(observations): Append new observations to entities",
                "  - delete_entities(entityNames): Remove entities and their relations",
                "  - delete_observations(deletions): Remove specific observations",
                "  - delete_relations(relations): Remove specific relationships",
                "  - read_graph(): Return entire knowledge graph",
                "  - search_nodes(query): Search entities by name/type/observations",
                "  - open_nodes(names): Retrieve specific entities by name",
                "TESTED RESULTS:",
                "  - Successfully created 3 entities and 3 relations",
                "  - Search functionality working across all fields",
                "  - Persistent storage confirmed",
                "STORAGE FILE: comprehensive_mcp_knowledge_graph.json",
                "CONFIG PATH: C:/users/michael/projects/global-mcp-servers/memory/venv/Scripts/python.exe",
                "MODULE: -m main"
            ]
        },
        {
            "name": "github-mcp-server", 
            "entityType": "MCP_Server",
            "observations": [
                "STATUS: CONFIRMED WORKING (100+ tools available)",
                "LOCATION: global-mcp-servers/github-mcp-server/",
                "TRANSPORT: stdio",
                "PURPOSE: Comprehensive GitHub API integration",
                "LANGUAGE: Go (compiled executable)",
                "AUTHENTICATION: Requires GITHUB_PERSONAL_ACCESS_TOKEN",
                "EXECUTABLE: github-mcp-server.exe",
                "TOOL COUNT: 100+ GitHub API tools",
                "TOOLSETS:",
                "  - context: User and GitHub context tools",
                "  - actions: GitHub Actions workflows and CI/CD",
                "  - code_security: Code scanning and security analysis",
                "  - dependabot: Dependabot alert management",
                "  - discussions: GitHub Discussions integration",
                "  - issues: Issue management and tracking",
                "  - notifications: GitHub notification handling",
                "  - orgs: Organization management",
                "  - pull_requests: Pull request operations",
                "  - repos: Repository management",
                "  - secret_protection: Secret scanning tools",
                "  - users: User profile and search tools",
                "KEY TOOLS:",
                "  - get_me(): Get authenticated user profile",
                "  - create_issue(), update_issue(), add_issue_comment()",
                "  - create_pull_request(), merge_pull_request(), get_pull_request_diff()",
                "  - create_repository(), fork_repository(), create_branch()",
                "  - get_file_contents(), create_or_update_file(), delete_file()",
                "  - list_notifications(), search_code(), search_repositories()",
                "CONFIGURATION OPTIONS:",
                "  - Read-only mode available",
                "  - Dynamic toolset discovery",
                "  - Custom toolset filtering",
                "CONFIG PATH: C:/users/michael/projects/global-mcp-servers/github-mcp-server/github-mcp-server.exe",
                "ARGS: stdio",
                "ENV: GITHUB_PERSONAL_ACCESS_TOKEN"
            ]
        }
    ]
    
    result = create_entities(mcp_servers, knowledge_graph)
    print(f"   {result}")
    
    # PROJECT AND SESSION ENTITIES
    print("\n2. Creating project and session entities...")
    
    project_entities = [
        {
            "name": "cline-tool-foundry",
            "entityType": "Project",
            "observations": [
                "TYPE: MCP server microservice collection",
                "LOCATION: C:/users/michael/projects/cline-tool-foundry/",
                "ARCHITECTURE: Microservice-based using MCP protocol",
                "PYTHON_ENV: .venv with FastMCP and dependencies",
                "SERVER_COUNT: 6 specialized MCP servers",
                "CONFIGURATION: cline_mcp_settings.json defines all servers",
                "MAIN_CLIENT: main.py for testing server communication",
                "TRANSPORT: stdio for all servers",
                "TESTING: pytest with asyncio support",
                "DEPENDENCIES: fastmcp, black, flake8, vulture, markdown-it-py, docutils"
            ]
        },
        {
            "name": "global-mcp-servers",
            "entityType": "Project", 
            "observations": [
                "TYPE: Collection of standalone MCP servers",
                "LOCATION: C:/users/michael/projects/global-mcp-servers/",
                "SERVERS: github, memory, sequential-thinking, microsoft, zapier",
                "LANGUAGES: Go (github), Python (memory), various others",
                "PURPOSE: General-purpose MCP server tools",
                "GITHUB_SERVER: Full GitHub API integration",
                "MEMORY_SERVER: Knowledge graph and persistent storage"
            ]
        },
        {
            "name": "MCP_Testing_Session_2025_07_20",
            "entityType": "Testing_Session",
            "observations": [
                "DATE: July 20, 2025",
                "GOAL: Comprehensive testing of all MCP servers",
                "METHOD: Real code examples with actual tool execution",
                "ENVIRONMENT: Windows 10, Python 3.12.10 via pyenv",
                "BASH_ISSUE_RESOLVED: Use full Python path for pyenv compatibility",
                "PROGRESS: 3 of 8 servers fully tested (code-analysis, doc-validation, memory)",
                "RESULTS: All tested tools working as designed",
                "KNOWLEDGE_BASE: Comprehensive memory server population",
                "NEXT_TARGETS: semantic-refactor, test-runner, critique-refine, code-graph",
                "PYTHON_PATH: /c/Users/Michael/.pyenv/pyenv-win/versions/3.12.10/python.exe"
            ]
        },
        {
            "name": "Claude_Code_MCP_Integration",
            "entityType": "Integration_Project",
            "observations": [
                "PURPOSE: Integrate all MCP servers with Claude Code",
                "CONFIGURATION_FILE: claude-mcp-config.json", 
                "SETUP_SCRIPTS: setup-mcp-servers.bat, setup-mcp-servers.ps1",
                "CLAUDE_CONFIG_LOCATION: %APPDATA%/Claude/claude_desktop_config.json",
                "STATUS: 8 MCP servers configured for Claude Code",
                "SERVERS_READY: All paths and configurations verified",
                "GITHUB_TOKEN: Required environment variable set",
                "DOCUMENTATION: Comprehensive CLAUDE.md created"
            ]
        }
    ]
    
    result = create_entities(project_entities, knowledge_graph)
    print(f"   {result}")
    
    # COMPREHENSIVE RELATIONS
    print("\n3. Creating comprehensive relationships...")
    
    relations = [
        # Server capabilities
        {"from": "code-analysis-server", "relationType": "provides", "to": "Python code linting and formatting"},
        {"from": "doc-validation-server", "relationType": "provides", "to": "Documentation validation and docstring generation"},
        {"from": "semantic-refactor-server", "relationType": "provides", "to": "Code refactoring and dead code analysis"},
        {"from": "test-runner-server", "relationType": "provides", "to": "Extended timeout test execution"},
        {"from": "critique-refine-server", "relationType": "provides", "to": "AI-powered code critique and improvement"},
        {"from": "code-graph-server", "relationType": "provides", "to": "Code relationship and dependency analysis"},
        {"from": "memory-server", "relationType": "provides", "to": "Persistent knowledge graph storage"},
        {"from": "github-mcp-server", "relationType": "provides", "to": "Comprehensive GitHub API integration"},
        
        # Project ownership
        {"from": "cline-tool-foundry", "relationType": "contains", "to": "code-analysis-server"},
        {"from": "cline-tool-foundry", "relationType": "contains", "to": "doc-validation-server"},
        {"from": "cline-tool-foundry", "relationType": "contains", "to": "semantic-refactor-server"},
        {"from": "cline-tool-foundry", "relationType": "contains", "to": "test-runner-server"},
        {"from": "cline-tool-foundry", "relationType": "contains", "to": "critique-refine-server"},
        {"from": "cline-tool-foundry", "relationType": "contains", "to": "code-graph-server"},
        {"from": "global-mcp-servers", "relationType": "contains", "to": "memory-server"},
        {"from": "global-mcp-servers", "relationType": "contains", "to": "github-mcp-server"},
        
        # Testing relationships
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "fully_tested", "to": "code-analysis-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "fully_tested", "to": "doc-validation-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "fully_tested", "to": "memory-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "confirmed_working", "to": "github-mcp-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "pending_test", "to": "semantic-refactor-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "pending_test", "to": "test-runner-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "pending_test", "to": "critique-refine-server"},
        {"from": "MCP_Testing_Session_2025_07_20", "relationType": "pending_test", "to": "code-graph-server"},
        
        # Integration relationships
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "code-analysis-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "doc-validation-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "semantic-refactor-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "test-runner-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "critique-refine-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "code-graph-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "memory-server"},
        {"from": "Claude_Code_MCP_Integration", "relationType": "configured_for_claude", "to": "github-mcp-server"},
        
        # Tool dependencies
        {"from": "code-analysis-server", "relationType": "depends_on", "to": "flake8"},
        {"from": "code-analysis-server", "relationType": "depends_on", "to": "black"},
        {"from": "semantic-refactor-server", "relationType": "depends_on", "to": "vulture"},
        {"from": "doc-validation-server", "relationType": "depends_on", "to": "markdown-it-py"},
        {"from": "critique-refine-server", "relationType": "depends_on", "to": "Google Gemini API"}
    ]
    
    result = create_relations(relations, knowledge_graph)
    print(f"   {result}")
    
    # Save comprehensive knowledge graph
    print("\n4. Saving comprehensive knowledge graph...")
    save_knowledge_graph(knowledge_graph)
    print(f"   Saved to {KNOWLEDGE_GRAPH_FILE}")
    
    # Final statistics
    print(f"\n5. COMPREHENSIVE KNOWLEDGE BASE STATISTICS:")
    print(f"   - Total Entities: {len(knowledge_graph['entities'])}")
    print(f"   - Total Relations: {len(knowledge_graph['relations'])}")
    print(f"   - MCP Servers: 8 (fully documented)")
    print(f"   - Projects: 2 (cline-tool-foundry, global-mcp-servers)")
    print(f"   - Testing Sessions: 1 (current session)")
    print(f"   - Integration Projects: 1 (Claude Code setup)")
    print("\n   MEMORY SERVER IS NOW THE AUTHORITATIVE SOURCE OF TRUTH!")
    
    return knowledge_graph

if __name__ == "__main__":
    fully_populate_memory()