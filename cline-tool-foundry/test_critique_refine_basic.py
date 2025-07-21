#!/usr/bin/env python3
"""Basic test of critique-refine-server tools."""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(__file__))

async def test_critique_refine_basic():
    print("Testing Critique-Refine Server Basic Functionality")
    print("=" * 60)
    
    # Check if we can import the modules
    try:
        from mcp_servers.critique_refine.server import run_critique_refine_loop
        from mcp_servers.critique_refine.utils.config import get_gemini_api_key, get_config
        print("[OK] Module imports: SUCCESS")
    except Exception as e:
        print(f"[ERROR] Module imports: FAILED - {e}")
        return
    
    # Check API key
    api_key = get_gemini_api_key()
    if api_key:
        print("[OK] GEMINI_API_KEY: Found")
    else:
        print("[ERROR] GEMINI_API_KEY: Not found - server will not be operational")
        print("  Set environment variable: GEMINI_API_KEY=your_api_key")
    
    # Check config files
    try:
        config = get_config()
        print("[OK] config.json: Loaded successfully")
        print(f"  Available sections: {list(config.keys())}")
    except Exception as e:
        print(f"[ERROR] config.json: FAILED - {e}")
        return
    
    # Check strategy configuration
    try:
        from mcp_servers.critique_refine.utils.config import get_strategies_config_all
        strategies = get_strategies_config_all()
        if strategies:
            print(f"[OK] strategies.yaml: Found {len(strategies)} strategies")
            print(f"  Available strategies: {list(strategies.keys())}")
        else:
            print("[WARN] strategies.yaml: No strategies found or file missing")
    except Exception as e:
        print(f"[ERROR] strategies.yaml: ERROR - {e}")
    
    # Check role templates
    try:
        from mcp_servers.critique_refine.core.roles import load_role_template
        
        # Try loading default roles
        default_roles = ["critic.txt", "refiner.txt", "general_critic.txt"]
        found_roles = []
        
        for role in default_roles:
            try:
                template = load_role_template(role)
                if template:
                    found_roles.append(role)
            except:
                pass
        
        if found_roles:
            print(f"[OK] Role templates: Found {len(found_roles)} roles")
            print(f"  Available roles: {found_roles}")
        else:
            print("[ERROR] Role templates: No role templates found")
            
    except Exception as e:
        print(f"[ERROR] Role templates: ERROR - {e}")
    
    print()
    print("ARCHITECTURE ANALYSIS:")
    print("=" * 60)
    
    # Analyze the critique-refine loop architecture
    try:
        from mcp_servers.critique_refine.core.loop import CritiqueRefineLoop
        from mcp_servers.critique_refine.core.config import RunConfig
        
        print("[OK] Core components found:")
        print("  - CritiqueRefineLoop: Main workflow orchestrator")
        print("  - RunConfig: Configuration management")
        
        # Check model router
        from mcp_servers.critique_refine.core.model_router import initialize, ModelAPIError
        print("  - ModelRouter: AI model interface")
        
    except Exception as e:
        print(f"[ERROR] Core components: ERROR - {e}")
    
    # Test a simple critique-refine operation (if API key available)
    if api_key:
        print("\nTESTING SIMPLE OPERATION:")
        print("=" * 60)
        
        test_content = """
def calculate_total(items):
    total = 0
    for item in items:
        total = total + item
    return total
        """
        
        try:
            # We would need a proper context here for the full test
            # For now, just check if we can create the basic objects
            print("[OK] Ready for full operation test")
            print("  Test content prepared: Simple Python function")
            print("  Would test strategy: 'default' or available strategy")
            print("  (Full test requires proper MCP context setup)")
            
        except Exception as e:
            print(f"[ERROR] Operation test setup: ERROR - {e}")
    
    print("\nARCHITECTURE OBSERVATIONS:")
    print("=" * 60)
    print("COMPLEXITY FACTORS:")
    print("• Multi-role AI system (critic, refiner, meta-critic)")
    print("• Strategy-based configuration system")
    print("• Dynamic role template loading")
    print("• Multiple AI model support (Gemini)")
    print("• Comprehensive logging and error handling")
    print("• Async/await architecture")
    print()
    print("OPTIMIZATION OPPORTUNITIES:")
    print("• Configuration loading (multiple file reads)")
    print("• Role template caching")
    print("• Model initialization efficiency")
    print("• Error handling consolidation")
    print("• Memory usage optimization")

if __name__ == "__main__":
    asyncio.run(test_critique_refine_basic())