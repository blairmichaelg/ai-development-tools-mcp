#!/usr/bin/env python3
"""Test script for test-runner-server tools."""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(__file__))

from mcp_servers.test_runner_server.tools import run_tests, get_coverage_data

async def test_test_runner_server():
    print("Testing Test Runner Server Tools")
    print("=" * 50)
    
    test_file = "test_sample_tests.py"
    source_file = "test_sample_module.py"
    
    # Test 1: Run tests with pytest
    print("1. Testing run_tests with real pytest execution...")
    try:
        result = run_tests(test_file, timeout=120)
        print(f"   Test Results:")
        print(f"     - Passed: {result.passed}")
        print(f"     - Failed: {result.failed}")
        print(f"     - Errors: {result.errors}")
        print(f"     - Skipped: {result.skipped}")
        
        if result.details:
            print(f"   Failure Details:")
            for detail in result.details:
                print(f"     - Test: {detail.test_name}")
                print(f"       Message: {detail.message}")
        print()
    except Exception as e:
        print(f"   Error running tests: {e}")
        print()
    
    # Test 2: Get coverage data
    print("2. Testing get_coverage_data with real coverage analysis...")
    try:
        coverage_report = get_coverage_data([source_file], test_file, timeout=120)
        print(f"   Coverage Report:")
        print(f"     - Total Coverage: {coverage_report.total_percent_covered:.2f}%")
        print(f"     - Files Analyzed: {len(coverage_report.file_summaries)}")
        
        for file_coverage in coverage_report.file_summaries:
            print(f"     - {file_coverage.file_path}:")
            print(f"       Coverage: {file_coverage.percent_covered:.2f}%")
            print(f"       Lines: {file_coverage.covered_lines}/{file_coverage.total_lines}")
            if file_coverage.missing_lines:
                print(f"       Missing Lines: {file_coverage.missing_lines}")
        print()
    except Exception as e:
        print(f"   Error getting coverage data: {e}")
        print()
    
    print("Test Runner Server testing complete!")

if __name__ == "__main__":
    asyncio.run(test_test_runner_server())