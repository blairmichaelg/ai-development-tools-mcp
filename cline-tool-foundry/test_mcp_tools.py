#!/usr/bin/env python3
"""Script to test MCP server tools directly."""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(__file__))

from mcp_servers.code_analysis.tools import analyze_code, format_file

async def test_code_analysis():
    print("Testing Code Analysis Server Tools")
    print("=" * 50)
    
    test_file = "test_analyze.py"
    
    # Test 1: Analyze code
    print(f"Analyzing {test_file}...")
    try:
        issues = await analyze_code(test_file)
        print(f"Found {len(issues)} issues:")
        for issue in issues:
            print(f"  Line {issue['line']}: {issue['code']} - {issue['message']}")
        print()
    except Exception as e:
        print(f"Error analyzing code: {e}")
    
    # Test 2: Format file
    print(f"Formatting {test_file}...")
    try:
        result = await format_file(test_file)
        print(f"Format result: {result}")
        print()
    except Exception as e:
        print(f"Error formatting code: {e}")

if __name__ == "__main__":
    asyncio.run(test_code_analysis())