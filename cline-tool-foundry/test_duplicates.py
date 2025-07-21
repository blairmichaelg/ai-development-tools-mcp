#!/usr/bin/env python3
"""Test duplicate code detection."""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(__file__))

from mcp_servers.semantic_refactor_server.tools import suggest_refactoring_pattern

async def test_duplicate_detection():
    print("Testing duplicate code detection...")
    opportunities = await suggest_refactoring_pattern("extract_method", "test_duplicate_code.py")
    print(f"Found {len(opportunities)} refactoring opportunities:")
    for opp in opportunities:
        print(f"  - Pattern: {opp.pattern_name}")
        print(f"    Lines: {opp.line_start}-{opp.line_end}")
        print(f"    Description: {opp.description}")
        print(f"    Suggestion: {opp.suggested_change}")
        print()

if __name__ == "__main__":
    asyncio.run(test_duplicate_detection())