#!/usr/bin/env python3
"""Fixed test runner with proper Windows path handling."""

import sys
import os
import tempfile
import json
import subprocess
import logging
from typing import List, Optional
from dataclasses import dataclass

@dataclass
class TestFailureDetail:
    test_name: str
    message: str
    traceback: str = ""

@dataclass
class TestRunResult:
    passed: int
    failed: int
    errors: int
    skipped: int
    details: List[TestFailureDetail]

@dataclass
class FileCoverage:
    file_path: str
    covered_lines: int
    total_lines: int
    percent_covered: float
    missing_lines: List[int]
    uncovered_branches: List[dict]

@dataclass
class CoverageReport:
    total_percent_covered: float
    file_summaries: List[FileCoverage]
    raw_data: dict

def run_tests_fixed(test_target: str, timeout: int = 120) -> TestRunResult:
    """Fixed version of run_tests with proper Windows path handling."""
    
    # Get directory and filename
    test_dir = os.path.dirname(os.path.abspath(test_target))
    test_filename = os.path.basename(test_target)
    
    # Create temp file for report
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
        report_filename = os.path.basename(tmp.name)
    
    try:
        command = [
            sys.executable,
            "-m",
            "pytest",
            test_filename,
            "--json-report",
            f"--json-report-file={report_filename}",
            "-s"
        ]
        
        print(f"Running: {' '.join(command)}")
        print(f"Working directory: {test_dir}")
        
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=test_dir,
            check=False  # Don't raise on non-zero exit
        )
        
        # Report will be saved in the working directory
        report_path = os.path.join(test_dir, report_filename)
        
        if not os.path.exists(report_path):
            raise RuntimeError(f"Pytest JSON report not found at {report_path}")
        
        with open(report_path, 'r') as f:
            report = json.load(f)
        
        summary = report.get("summary", {})
        details = []
        
        for test in report.get("tests", []):
            if test.get("outcome") in ("failed", "error"):
                details.append(TestFailureDetail(
                    test_name=test.get("nodeid", ""),
                    message=test.get("longrepr", ""),
                    traceback=""
                ))
        
        return TestRunResult(
            passed=summary.get("passed", 0),
            failed=summary.get("failed", 0),
            errors=summary.get("error", 0),
            skipped=summary.get("skipped", 0),
            details=details
        )
        
    except Exception as e:
        print(f"Error: {e}")
        raise
    finally:
        # Cleanup
        report_path = os.path.join(test_dir, report_filename)
        if os.path.exists(report_path):
            os.remove(report_path)

def get_coverage_data_fixed(source_paths: List[str], test_target: str, timeout: int = 120) -> CoverageReport:
    """Fixed version of get_coverage_data with proper Windows path handling."""
    
    # Get directory and filename
    test_dir = os.path.dirname(os.path.abspath(test_target))
    test_filename = os.path.basename(test_target)
    
    # Coverage files
    coverage_data_file = os.path.join(test_dir, ".coverage")
    
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
        coverage_report_filename = os.path.basename(tmp.name)
    
    try:
        # Clean up previous coverage data
        if os.path.exists(coverage_data_file):
            os.remove(coverage_data_file)
        
        # Prepare source paths
        abs_source_paths = [os.path.abspath(p) for p in source_paths]
        
        # Run tests with coverage
        run_command = [
            sys.executable,
            "-m",
            "coverage",
            "run",
            f"--source={','.join(abs_source_paths)}",
            "-m",
            "pytest",
            test_filename
        ]
        
        print(f"Running coverage: {' '.join(run_command)}")
        print(f"Working directory: {test_dir}")
        
        process = subprocess.run(
            run_command,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=test_dir,
            check=False
        )
        
        if not os.path.exists(coverage_data_file):
            raise RuntimeError("Coverage data file (.coverage) was not generated")
        
        # Generate coverage JSON report
        coverage_report_path = os.path.join(test_dir, coverage_report_filename)
        report_command = [
            sys.executable,
            "-m",
            "coverage",
            "json",
            "-o",
            coverage_report_filename,
            "--fail-under=0",
            "-i"
        ]
        
        print(f"Generating coverage report: {' '.join(report_command)}")
        
        subprocess.run(
            report_command,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=test_dir,
            check=False
        )
        
        if not os.path.exists(coverage_report_path):
            raise RuntimeError(f"Coverage JSON report not found at {coverage_report_path}")
        
        with open(coverage_report_path, 'r') as f:
            coverage_data = json.load(f)
        
        file_summaries = []
        for file_path, data in coverage_data.get("files", {}).items():
            file_summaries.append(FileCoverage(
                file_path=file_path,
                covered_lines=data.get("summary", {}).get("covered_lines", 0),
                total_lines=data.get("summary", {}).get("num_statements", 0),
                percent_covered=data.get("summary", {}).get("percent_covered", 0.0),
                missing_lines=data.get("missing_lines", []),
                uncovered_branches=data.get("missing_branches", [])
            ))
        
        return CoverageReport(
            total_percent_covered=coverage_data.get("totals", {}).get("percent_covered", 0.0),
            file_summaries=file_summaries,
            raw_data=coverage_data
        )
        
    except Exception as e:
        print(f"Coverage error: {e}")
        raise
    finally:
        # Cleanup
        coverage_report_path = os.path.join(test_dir, coverage_report_filename)
        if os.path.exists(coverage_report_path):
            os.remove(coverage_report_path)
        if os.path.exists(coverage_data_file):
            os.remove(coverage_data_file)

def test_fixed_runner():
    """Test the fixed runner functions."""
    print("Testing Fixed Test Runner Functions")
    print("=" * 50)
    
    test_file = "test_sample_tests.py"
    source_file = "test_sample_module.py"
    
    # Test 1: Run tests
    print("1. Testing run_tests_fixed...")
    try:
        result = run_tests_fixed(test_file)
        print(f"   Results:")
        print(f"     - Passed: {result.passed}")
        print(f"     - Failed: {result.failed}")
        print(f"     - Errors: {result.errors}")
        print(f"     - Skipped: {result.skipped}")
        
        if result.details:
            print(f"   Failure Details:")
            for detail in result.details:
                print(f"     - Test: {detail.test_name}")
                print(f"       Message: {detail.message[:100]}...")
        print()
    except Exception as e:
        print(f"   Error: {e}")
        print()
    
    # Test 2: Get coverage
    print("2. Testing get_coverage_data_fixed...")
    try:
        coverage = get_coverage_data_fixed([source_file], test_file)
        print(f"   Coverage Results:")
        print(f"     - Total Coverage: {coverage.total_percent_covered:.2f}%")
        print(f"     - Files Analyzed: {len(coverage.file_summaries)}")
        
        for file_cov in coverage.file_summaries:
            print(f"     - {file_cov.file_path}:")
            print(f"       Coverage: {file_cov.percent_covered:.2f}%")
            print(f"       Lines: {file_cov.covered_lines}/{file_cov.total_lines}")
            if file_cov.missing_lines:
                print(f"       Missing: {file_cov.missing_lines}")
        print()
    except Exception as e:
        print(f"   Error: {e}")
        print()

if __name__ == "__main__":
    test_fixed_runner()