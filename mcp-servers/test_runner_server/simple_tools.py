"""
Simplified Test Analysis Tools - Just the useful stuff
AI-powered analysis that adds value beyond pytest
"""

import asyncio
import subprocess
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


async def analyze_test_failures(
    test_output: str,
    include_suggestions: bool = True
) -> Dict:
    """
    Analyze pytest output for failures and provide AI-powered suggestions.
    
    Args:
        test_output: Raw pytest output with failures
        include_suggestions: Whether to include fix suggestions
    
    Returns:
        Analysis with failure patterns and suggestions
    """
    
    failure_patterns = {
        "assertion_error": {
            "pattern": r"assert\s+.*",
            "keywords": ["assert", "AssertionError", "!=", "=="],
            "suggestions": [
                "Check if the expected value is correct",
                "Verify the actual computation logic",
                "Consider edge cases in your test data",
                "Use pytest's assert rewriting for better error messages"
            ]
        },
        "import_error": {
            "pattern": r"ModuleNotFoundError|ImportError",
            "keywords": ["ModuleNotFoundError", "ImportError", "No module named"],
            "suggestions": [
                "Install missing dependency with pip install",
                "Check PYTHONPATH is set correctly",
                "Verify module name spelling",
                "Add __init__.py files if needed"
            ]
        },
        "type_error": {
            "pattern": r"TypeError",
            "keywords": ["TypeError", "unsupported operand", "takes", "positional argument"],
            "suggestions": [
                "Check function signature and arguments",
                "Verify data types being passed",
                "Consider type hints for clarity",
                "Use isinstance() for type checking"
            ]
        },
        "attribute_error": {
            "pattern": r"AttributeError",
            "keywords": ["AttributeError", "has no attribute"],
            "suggestions": [
                "Check object has the expected attribute",
                "Verify object initialization",
                "Consider using hasattr() for defensive coding",
                "Check for typos in attribute names"
            ]
        }
    }
    
    # Parse failures from pytest output
    failures = []
    current_failure = None
    
    lines = test_output.split('\n')
    for line in lines:
        # Look for FAILED test lines
        if "FAILED" in line and "::" in line:
            if current_failure:
                failures.append(current_failure)
            parts = line.split("::")
            current_failure = {
                "test_name": parts[1].split(" ")[0] if len(parts) > 1 else "unknown",
                "file_path": parts[0] if len(parts) > 0 else "unknown", 
                "error_lines": [],
                "category": "unknown",
                "suggestions": []
            }
        # Look for error lines (E prefix or direct error messages)
        elif current_failure and (line.startswith("E ") or line.startswith(">") or 
                                 any(err in line for err in ["Error:", "Exception:", "assert"])):
            current_failure["error_lines"].append(line.strip())
        # Also capture lines that contain common error types directly
        elif current_failure and any(err in line for err in ["AssertionError", "TypeError", "ModuleNotFoundError", "AttributeError", "ZeroDivisionError"]):
            current_failure["error_lines"].append(line.strip())
    
    if current_failure:
        failures.append(current_failure)
    
    # Categorize failures and add suggestions
    for failure in failures:
        error_text = " ".join(failure["error_lines"]).lower()
        
        for category, pattern_info in failure_patterns.items():
            if any(keyword.lower() in error_text for keyword in pattern_info["keywords"]):
                failure["category"] = category
                if include_suggestions:
                    failure["suggestions"] = pattern_info["suggestions"]
                break
        
        # If no pattern matched, try to categorize from test output
        if failure["category"] == "unknown":
            if "zerodivisionerror" in error_text:
                failure["category"] = "runtime_error"
                failure["suggestions"] = ["Check for division by zero", "Add validation for zero denominators"]
            elif "indexerror" in error_text:
                failure["category"] = "index_error" 
                failure["suggestions"] = ["Check list/array bounds", "Validate index values"]
    
    return {
        "total_failures": len(failures),
        "failures": failures,
        "patterns": {category: len([f for f in failures if f["category"] == category]) 
                    for category in failure_patterns.keys()},
        "recommendations": [
            "Run tests with -v for more detailed output",
            "Use --tb=short for cleaner tracebacks", 
            "Consider using --pdb to debug failing tests",
            "Add print statements or logging for debugging"
        ] if failures else ["All tests passed! 🎉"]
    }


async def smart_test_runner(
    target_path: str = ".",
    filter_pattern: Optional[str] = None,
    analyze_failures: bool = True
) -> Dict:
    """
    Run pytest with smart defaults and analysis.
    
    Args:
        target_path: Path to run tests from
        filter_pattern: Optional pattern to filter tests (e.g., "test_specific")
        analyze_failures: Whether to analyze failures
    
    Returns:
        Test results with analysis
    """
    
    try:
        print(f"DEBUG: Starting smart_test_runner with target_path: {target_path}")
        # Build pytest command
        cmd = ["python", "-m", "pytest", target_path, "-v", "--tb=short"]
        
        if filter_pattern:
            cmd.extend(["-k", filter_pattern])
        
        # Determine working directory and adjust command
        if os.path.isdir(target_path):
            working_dir = target_path
            pytest_target = "."
        else:
            working_dir = os.path.dirname(target_path)
            pytest_target = os.path.basename(target_path)
        
        # Update command with correct target
        cmd = ["python", "-m", "pytest", pytest_target, "-v", "--tb=short"]
        if filter_pattern:
            cmd.extend(["-k", filter_pattern])
        
        # Debug info
        debug_info = {
            "command": " ".join(cmd),
            "working_dir": working_dir,
            "target_exists": os.path.exists(target_path)
        }
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=working_dir,
            timeout=30  # 30 seconds timeout
        )
        
        output = result.stdout + result.stderr
        success = result.returncode == 0
        
        # Parse basic results
        passed_match = re.search(r"(\d+) passed", output)
        failed_match = re.search(r"(\d+) failed", output)
        skipped_match = re.search(r"(\d+) skipped", output)
        
        passed = int(passed_match.group(1)) if passed_match else 0
        failed = int(failed_match.group(1)) if failed_match else 0
        skipped = int(skipped_match.group(1)) if skipped_match else 0
        total = passed + failed + skipped
        
        result_data = {
            "success": success,
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "output": output,
            "command_run": " ".join(cmd)
        }
        
        # Add failure analysis if requested and there are failures
        if analyze_failures and failed > 0:
            failure_analysis = await analyze_test_failures(output)
            result_data["failure_analysis"] = failure_analysis
        
        print("DEBUG: Returning result_data")
        return result_data
        
    except subprocess.TimeoutExpired:
        print("DEBUG: Tests timed out")
        return {
            "success": False,
            "error": "Tests timed out after 30 seconds",
            "suggestion": "Consider running fewer tests or optimizing slow tests",
            "debug": debug_info
        }
    except Exception as e:
        print(f"DEBUG: Subprocess exception: {e}")
        return {
            "success": False,
            "error": f"Failed to run tests: {str(e)}",
            "suggestion": "Check that pytest is installed and target path exists",
            "debug": debug_info
        }
    
    except Exception as outer_e:
        print(f"DEBUG: Caught outer exception: {outer_e}")
        return {
            "success": False,
            "error": f"Unexpected error in smart_test_runner: {str(outer_e)}",
            "suggestion": "Check target path and pytest installation",
            "target_path": target_path
        }


async def coverage_summary(target_path: str = ".") -> Dict:
    """
    Quick coverage check using pytest-cov.
    
    Args:
        target_path: Path to run coverage from
    
    Returns:
        Coverage summary
    """
    
    cmd = ["python", "-m", "pytest", target_path, "--cov=.", "--cov-report=term-missing", "--quiet"]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=target_path, timeout=300)
        output = result.stdout + result.stderr
        
        # Parse coverage percentage
        coverage_match = re.search(r"TOTAL.*?(\d+)%", output)
        coverage_percent = int(coverage_match.group(1)) if coverage_match else 0
        
        # Extract missing lines info
        missing_lines = []
        for line in output.split('\n'):
            if line.strip() and not line.startswith('TOTAL') and '%' in line:
                parts = line.split()
                if len(parts) >= 4 and parts[-1] not in ['0', '100%']:
                    missing_lines.append({
                        "file": parts[0],
                        "missing": parts[-1] if parts[-1] != '100%' else None
                    })
        
        return {
            "success": result.returncode == 0,
            "coverage_percent": coverage_percent,
            "missing_coverage": missing_lines,
            "recommendations": [
                f"Current coverage: {coverage_percent}%",
                "Add tests for uncovered lines" if coverage_percent < 80 else "Great coverage! 🎉",
                "Run with --cov-report=html for detailed report"
            ]
        }
        
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Coverage analysis timed out"}
    except Exception as e:
        return {"success": False, "error": f"Coverage failed: {str(e)}"}


async def quick_test_health_check(target_path: str = ".") -> Dict:
    """
    Quick health check - just run tests and report basic status.
    
    Args:
        target_path: Path to check
    
    Returns:
        Health status
    """
    
    # Quick syntax check first
    cmd = ["python", "-m", "py_compile"] + [str(f) for f in Path(target_path).rglob("*.py")]
    
    try:
        syntax_result = subprocess.run(cmd[:10], capture_output=True, text=True, timeout=30)  # Limit files
        syntax_ok = syntax_result.returncode == 0
    except:
        syntax_ok = False
    
    # Quick test run
    test_result = await smart_test_runner(target_path, analyze_failures=False)
    
    return {
        "syntax_ok": syntax_ok,
        "tests_runnable": test_result.get("success", False),
        "test_count": test_result.get("total_tests", 0),
        "quick_status": "healthy" if syntax_ok and test_result.get("success") else "issues_found",
        "next_steps": [
            "Run full test suite" if syntax_ok else "Fix syntax errors first",
            "Check failing tests" if test_result.get("failed", 0) > 0 else "All tests passing",
            f"Found {test_result.get('total_tests', 0)} tests"
        ]
    }