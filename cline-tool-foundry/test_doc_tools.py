#!/usr/bin/env python3
"""Script to test doc validation server tools."""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(__file__))

from mcp_servers.doc_validation_server.tools import validate_documentation, generate_docstrings

async def test_doc_validation():
    print("Testing Documentation Validation Server Tools")
    print("=" * 50)
    
    # Test 1: Validate markdown documentation
    print("Validating test_doc.md...")
    try:
        errors = validate_documentation("test_doc.md", "markdown")
        print(f"Found {len(errors)} documentation errors:")
        for error in errors:
            print(f"  Line {error.line}: {error.error_type} - {error.description}")
        print()
    except Exception as e:
        print(f"Error validating documentation: {e}")
    
    # Test 2: Generate docstrings
    print("Generating docstring for undocumented_function...")
    try:
        result = generate_docstrings("test_python_for_docstring.py", "undocumented_function", "google")
        if result.error:
            print(f"Error: {result.error}")
        else:
            print("Generated docstring successfully!")
            print("Updated code preview:")
            lines = result.content.split('\n')
            for i, line in enumerate(lines[:10]):  # Show first 10 lines
                print(f"  {i+1}: {line}")
            if len(lines) > 10:
                print("  ...")
        print()
    except Exception as e:
        print(f"Error generating docstring: {e}")

if __name__ == "__main__":
    asyncio.run(test_doc_validation())