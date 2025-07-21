#!/usr/bin/env python3
"""Test semantic refactor server tools."""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(__file__))

from mcp_servers.semantic_refactor_server.tools import (
    find_unused_symbols,
    suggest_refactoring_pattern, 
    generate_code_summary
)

async def test_semantic_refactor_server():
    print("Testing Semantic Refactor Server Tools")
    print("=" * 50)
    
    test_file = "test_refactor_code.py"
    
    # Test 1: Find unused symbols with Vulture
    print("1. Testing find_unused_symbols...")
    try:
        unused_symbols = await find_unused_symbols(test_file)
        print(f"   Found {len(unused_symbols)} unused symbols:")
        for symbol in unused_symbols:
            print(f"     - {symbol.symbol} in {symbol.file_path}:{symbol.line}")
        print()
    except Exception as e:
        print(f"   Error finding unused symbols: {e}")
        print()
    
    # Test 2: Suggest refactoring patterns (extract method)
    print("2. Testing suggest_refactoring_pattern...")
    try:
        opportunities = await suggest_refactoring_pattern("extract_method", test_file)
        print(f"   Found {len(opportunities)} refactoring opportunities:")
        for opp in opportunities:
            print(f"     - Pattern: {opp.pattern_name}")
            print(f"       Lines: {opp.line_start}-{opp.line_end}")
            print(f"       Description: {opp.description}")
            print(f"       Suggestion: {opp.suggested_change}")
            print()
    except Exception as e:
        print(f"   Error suggesting refactoring: {e}")
        print()
    
    # Test 3: Generate code summary for function
    print("3. Testing generate_code_summary for function...")
    try:
        summary = await generate_code_summary(test_file, "complex_function_for_summary")
        print(f"   Function Summary:")
        print(f"     - Entity: {summary.entity_name}")
        print(f"     - Summary: {summary.summary}")
        print(f"     - Inputs: {summary.inputs}")
        print(f"     - Outputs: {summary.outputs}")
        print()
    except Exception as e:
        print(f"   Error generating function summary: {e}")
        print()
    
    # Test 4: Generate code summary for class
    print("4. Testing generate_code_summary for class...")
    try:
        summary = await generate_code_summary(test_file, "ExampleClass")
        print(f"   Class Summary:")
        print(f"     - Entity: {summary.entity_name}")
        print(f"     - Summary: {summary.summary}")
        print(f"     - Inputs: {summary.inputs}")
        print(f"     - Outputs: {summary.outputs}")
        print()
    except Exception as e:
        print(f"   Error generating class summary: {e}")
        print()

if __name__ == "__main__":
    asyncio.run(test_semantic_refactor_server())