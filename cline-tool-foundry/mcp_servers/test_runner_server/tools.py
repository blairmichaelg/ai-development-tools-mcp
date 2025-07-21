import subprocess
import os
import sys
import json
import tempfile
import logging
from typing import List, Optional
from mcp_servers.test_runner_server.models import (
    TestRunResult,
    TestFailureDetail,
    CoverageReport,
    FileCoverage,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Constants
DEFAULT_TIMEOUT = 120  # seconds


def _run_command_with_timeout(
    command: List[str], timeout: int, cwd: Optional[str] = None, env: Optional[dict] = None
):
    """
    Executes a shell command with a timeout.

    Args:
        command: The command to execute as a list of strings.
        timeout: The maximum time in seconds to wait for the command to complete.
        cwd: The working directory for the command.

    Returns:
        A tuple of (stdout, stderr) if successful.

    Raises:
        subprocess.TimeoutExpired: If the command times out.
        RuntimeError: If the command fails for other reasons.
    """
    logger.info(f"Running command: {' '.join(command)}")
    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            check=False,  # Don't raise CalledProcessError automatically
        )
        if process.returncode != 0:
            raise RuntimeError(
                f"Command failed with exit code {process.returncode}: {process.stderr}"
            )
        return process.stdout, process.stderr
    except FileNotFoundError:
        logger.error(f"Command not found: {command[0]}")
        raise
    except subprocess.TimeoutExpired:
        logger.error(f"Command timed out after {timeout} seconds.")
        raise
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise


def run_tests(test_target: str, timeout: int = DEFAULT_TIMEOUT) -> TestRunResult:
    """
    Runs pytest on the specified test target and returns structured results.

    Args:
        test_target: The path to the test file or directory.
        timeout: The maximum time to wait for the tests to complete.

    Returns:
        A TestRunResult object with the test outcomes.
    """
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
        report_path = tmp.name

    try:
        command = [
            sys.executable,
            "-m",
            "pytest",
            os.path.basename(test_target), # Use basename as cwd is set
            "--json-report",
            f"--json-report-file={os.path.basename(report_path)}", # Use basename as cwd is set
            # Add -s to allow pytest to capture stdout/stderr for better error reporting if needed
            "-s",
        ]
        
        test_target_dir = os.path.dirname(test_target)
        stdout, stderr = _run_command_with_timeout(command, timeout, cwd=test_target_dir)
        logger.info(f"pytest stdout:\n{stdout}")
        logger.error(f"pytest stderr:\n{stderr}")

        if not os.path.exists(report_path) or os.path.getsize(report_path) == 0:
            raise RuntimeError("Pytest JSON report was not generated or is empty.")

        with open(report_path, "r") as f:
            report = json.load(f)

        summary = report.get("summary", {})
        return TestRunResult(
            passed=summary.get("passed", 0),
            failed=summary.get("failed", 0),
            errors=summary.get("error", 0),
            skipped=summary.get("skipped", 0),
            details=[
                TestFailureDetail(
                    test_name=test.get("nodeid"),
                    message=test.get("longrepr", ""),
                    traceback="",
                )
                for test in report.get("tests", [])
                if test.get("outcome") in ("failed", "error")
            ],
        )
    except (FileNotFoundError, RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        logger.error(f"Test run failed: {e}")
        raise
    finally:
        if os.path.exists(report_path):
            os.remove(report_path)


def get_coverage_data(
    source_paths: List[str], test_target: str, timeout: int = DEFAULT_TIMEOUT
) -> CoverageReport:
    """
    Runs tests with coverage and returns structured coverage data.

    Args:
        source_paths: A list of paths to the source files for coverage analysis.
        test_target: The path to the test file or directory.
        timeout: The maximum time to wait for the coverage run to complete.

    Returns:
        A CoverageReport object with coverage statistics.
    """
    project_root = os.getcwd()
    coverage_data_file = os.path.join(project_root, ".coverage")

    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as tmp:
        coverage_report_path = tmp.name

    try:
        # Clean up previous coverage data
        if os.path.exists(coverage_data_file):
            os.remove(coverage_data_file)

        # Run tests with coverage
        abs_source_paths = [os.path.abspath(p) for p in source_paths]
        run_command = [
            sys.executable,
            "-m",
            "coverage",
            "run",
            f"--source={','.join(abs_source_paths)}",
            "-m",
            "pytest",
            os.path.basename(test_target), # Use basename as cwd is set
        ]
        
        test_target_dir = os.path.dirname(test_target)
        _run_command_with_timeout(run_command, timeout, cwd=test_target_dir)

        if not os.path.exists(coverage_data_file):
            raise RuntimeError("Coverage data file (.coverage) was not generated.")

        # Generate coverage JSON report
        report_command = [
            sys.executable,
            "-m",
            "coverage",
            "json",
            "-o",
            coverage_report_path,
            "--fail-under=0",
            "-i",
        ]
        _run_command_with_timeout(report_command, timeout, cwd=project_root)

        if (
            not os.path.exists(coverage_report_path)
            or os.path.getsize(coverage_report_path) == 0
        ):
            raise RuntimeError("Coverage JSON report was not generated or is empty.")

        with open(coverage_report_path, "r") as f:
            coverage_data = json.load(f)

        return CoverageReport(
            total_percent_covered=coverage_data.get("totals", {}).get(
                "percent_covered", 0.0
            ),
            file_summaries=[
                FileCoverage(
                    file_path=file_path,
                    covered_lines=data.get("summary", {}).get("covered_lines", 0),
                    total_lines=data.get("summary", {}).get("num_statements", 0),
                    percent_covered=data.get("summary", {}).get("percent_covered", 0.0),
                    missing_lines=data.get("missing_lines", []),
                    uncovered_branches=data.get("missing_branches", []),
                )
                for file_path, data in coverage_data.get("files", {}).items()
            ],
            raw_data=coverage_data,
        )
    except (FileNotFoundError, RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        logger.error(f"Coverage analysis failed: {e}", exc_info=True)
        raise
    finally:
        # Clean up temporary files
        if os.path.exists(coverage_report_path):
            os.remove(coverage_report_path)
        if os.path.exists(coverage_data_file):
            os.remove(coverage_data_file)
