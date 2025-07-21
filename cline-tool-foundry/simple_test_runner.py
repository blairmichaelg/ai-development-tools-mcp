#!/usr/bin/env python3
"""Simple test script to debug test runner server."""

import sys
import os
import tempfile
import json
import subprocess

def test_basic_run():
    """Test basic run with corrected paths."""
    print("Testing basic pytest run...")
    
    test_file = "test_sample_tests.py"
    cwd = os.path.dirname(os.path.abspath(test_file))
    test_filename = os.path.basename(test_file)
    
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
        report_path = tmp.name
    
    try:
        # Construct command similar to the tools.py
        command = [
            sys.executable,
            "-m",
            "pytest",
            test_filename,
            "--json-report",
            f"--json-report-file={os.path.basename(report_path)}",
            "-s"
        ]
        
        print(f"Command: {' '.join(command)}")
        print(f"Working directory: {cwd}")
        print(f"Report path: {report_path}")
        
        # Run command
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=120,
            cwd=cwd,
            check=False
        )
        
        print(f"Return code: {process.returncode}")
        print(f"Stdout: {process.stdout}")
        print(f"Stderr: {process.stderr}")
        
        # Check if report exists
        report_in_cwd = os.path.join(cwd, os.path.basename(report_path))
        print(f"Report in cwd: {report_in_cwd}, exists: {os.path.exists(report_in_cwd)}")
        print(f"Original report path: {report_path}, exists: {os.path.exists(report_path)}")
        
        # Try to read the report
        actual_report_path = report_in_cwd if os.path.exists(report_in_cwd) else report_path
        if os.path.exists(actual_report_path):
            with open(actual_report_path, 'r') as f:
                report_data = json.load(f)
            
            summary = report_data.get("summary", {})
            print(f"Test results: {summary}")
        else:
            print("No report file found!")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Cleanup
        if os.path.exists(report_path):
            os.remove(report_path)
        report_in_cwd = os.path.join(cwd, os.path.basename(report_path))
        if os.path.exists(report_in_cwd):
            os.remove(report_in_cwd)

if __name__ == "__main__":
    test_basic_run()