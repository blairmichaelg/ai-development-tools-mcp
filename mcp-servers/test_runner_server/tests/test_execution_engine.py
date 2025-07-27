"""
Tests for test execution engine.
Real execution tests without mocking the core functionality.
"""

import pytest
import asyncio
import os
import time
from datetime import datetime
from pathlib import Path
from test_runner_server.core.execution_engine import TestExecutionEngine, ExecutionWorker
from test_runner_server.models import (
    TestCase, TestLocation, TestMetadata, TestFramework, TestStatus,
    TestExecutionConfig, TestExecutionResult
)


class TestExecutionWorker:
    """Test execution worker functionality."""
    
    def test_worker_initialization(self):
        """Test worker initialization."""
        worker = ExecutionWorker("worker_1", timeout=120)
        
        assert worker.worker_id == "worker_1"
        assert worker.timeout == 120
        assert worker.current_test is None
        assert worker.start_time is None
    
    def test_build_pytest_command(self, sample_test_case):
        """Test building pytest command."""
        worker = ExecutionWorker("test_worker")
        sample_test_case.framework = TestFramework.PYTEST
        sample_test_case.location.file_path = "tests/test_example.py"
        sample_test_case.location.function_name = "test_function"
        
        base_command = ["python", "-m", "pytest"]
        cmd = worker._build_test_command(base_command, sample_test_case)
        
        expected_test_path = "tests/test_example.py::test_function"
        assert "-v" in cmd
        assert expected_test_path in cmd
        assert cmd[:3] == ["python", "-m", "pytest"]
    
    def test_build_pytest_command_with_class(self, sample_test_case):
        """Test building pytest command with class name."""
        worker = ExecutionWorker("test_worker")
        sample_test_case.framework = TestFramework.PYTEST
        sample_test_case.location.file_path = "tests/test_example.py"
        sample_test_case.location.class_name = "TestClass"
        sample_test_case.location.function_name = "test_method"
        
        base_command = ["python", "-m", "pytest"]
        cmd = worker._build_test_command(base_command, sample_test_case)
        
        expected_test_path = "tests/test_example.py::TestClass::test_method"
        assert expected_test_path in cmd
    
    def test_build_unittest_command(self, sample_test_case):
        """Test building unittest command."""
        worker = ExecutionWorker("test_worker")
        sample_test_case.framework = TestFramework.UNITTEST
        sample_test_case.location.module_name = "tests.test_example"
        sample_test_case.location.class_name = "TestClass"
        sample_test_case.location.function_name = "test_method"
        
        base_command = ["python", "-m", "unittest"]
        cmd = worker._build_test_command(base_command, sample_test_case)
        
        expected_test_path = "tests.test_example.TestClass.test_method"
        assert expected_test_path in cmd
    
    def test_parse_pytest_passed_output(self, sample_test_case):
        """Test parsing successful pytest output."""
        worker = ExecutionWorker("test_worker")
        sample_test_case.framework = TestFramework.PYTEST
        
        # Mock successful result
        import subprocess
        result = subprocess.CompletedProcess(
            args=["pytest"],
            returncode=0,
            stdout="test_example.py::test_function PASSED",
            stderr=""
        )
        
        parsed_test = worker._parse_test_result(sample_test_case, result)
        
        assert parsed_test.status == TestStatus.PASSED
        assert parsed_test.stdout == "test_example.py::test_function PASSED"
        assert parsed_test.stderr == ""
    
    def test_parse_pytest_failed_output(self, sample_test_case):
        """Test parsing failed pytest output."""
        worker = ExecutionWorker("test_worker")
        sample_test_case.framework = TestFramework.PYTEST
        
        # Mock failed result
        import subprocess
        result = subprocess.CompletedProcess(
            args=["pytest"],
            returncode=1,
            stdout="""
test_example.py::test_function FAILED

FAILURES
test_example.py::test_function

    def test_function():
>       assert False
E       assert False

test_example.py:10: AssertionError
""",
            stderr=""
        )
        
        parsed_test = worker._parse_test_result(sample_test_case, result)
        
        assert parsed_test.status == TestStatus.FAILED
        assert "FAILED" in parsed_test.stdout
        assert parsed_test.error_message == "assert False"
        assert "AssertionError" in parsed_test.traceback
    
    def test_parse_pytest_skipped_output(self, sample_test_case):
        """Test parsing skipped pytest output."""
        worker = ExecutionWorker("test_worker")
        sample_test_case.framework = TestFramework.PYTEST
        
        # Mock skipped result
        import subprocess
        result = subprocess.CompletedProcess(
            args=["pytest"],
            returncode=0,
            stdout="test_example.py::test_function SKIPPED [1] reason: Test skipped",
            stderr=""
        )
        
        parsed_test = worker._parse_test_result(sample_test_case, result)
        
        assert parsed_test.status == TestStatus.SKIPPED
        assert parsed_test.error_message == "reason: Test skipped"


class TestTestExecutionEngine:
    """Test the main execution engine."""
    
    def test_engine_initialization(self, test_execution_config):
        """Test execution engine initialization."""
        engine = TestExecutionEngine(test_execution_config)
        
        assert engine.config == test_execution_config
        assert engine.active_workers == {}
        assert engine.is_running is False
        assert engine.total_tests == 0
        assert engine.completed_tests == 0
        assert engine.failed_tests == 0
    
    @pytest.mark.asyncio
    async def test_execute_single_test_real(self, temp_project_dir, test_execution_config):
        """Test executing a single real test."""
        os.chdir(temp_project_dir)
        
        # Create a simple test file that will actually pass
        test_file = temp_project_dir / "tests" / "test_real_execution.py"
        test_file.write_text('''
def test_simple_pass():
    """A simple test that should pass."""
    assert 1 + 1 == 2

def test_simple_math():
    """Test basic math operations."""
    assert 2 * 3 == 6
    assert 10 / 2 == 5
''')
        
        # Create test case
        test_case = TestCase(
            id="tests/test_real_execution.py::test_simple_pass",
            name="test_simple_pass",
            location=TestLocation(
                file_path=str(test_file),
                function_name="test_simple_pass"
            ),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Execute test
        engine = TestExecutionEngine(test_execution_config)
        framework_command = ["python", "-m", "pytest"]
        
        result = await engine.execute_tests([test_case], framework_command)
        
        # Check result
        assert isinstance(result, TestExecutionResult)
        assert result.total_tests == 1
        assert result.session_id is not None
        assert result.start_time is not None
        assert result.end_time is not None
        assert result.total_duration is not None
        
        # Check test execution
        executed_test = result.test_suites[0].test_cases[0]
        assert executed_test.status in [TestStatus.PASSED, TestStatus.FAILED]  # Should have executed
        assert executed_test.start_time is not None
        assert executed_test.end_time is not None
        assert executed_test.duration is not None
    
    @pytest.mark.asyncio
    async def test_execute_multiple_tests_sequential(self, temp_project_dir):
        """Test executing multiple tests sequentially."""
        os.chdir(temp_project_dir)
        
        # Create test cases from the existing temp project
        test_cases = []
        
        # Use existing test files from temp_project_dir fixture
        test_calculator_path = temp_project_dir / "tests" / "test_calculator.py"
        
        # Create a few specific test cases
        for i, test_name in enumerate(["test_add", "test_subtract", "test_multiply"]):
            test_case = TestCase(
                id=f"tests/test_calculator.py::{test_name}",
                name=test_name,
                location=TestLocation(
                    file_path=str(test_calculator_path),
                    function_name=test_name
                ),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_cases.append(test_case)
        
        # Configure for sequential execution
        config = TestExecutionConfig(parallel=False, timeout=60)
        engine = TestExecutionEngine(config)
        framework_command = ["python", "-m", "pytest"]
        
        result = await engine.execute_tests(test_cases, framework_command)
        
        # Check result
        assert result.total_tests == len(test_cases)
        assert len(result.test_suites) > 0
        
        # All tests should have been executed
        all_executed_tests = []
        for suite in result.test_suites:
            all_executed_tests.extend(suite.test_cases)
        
        assert len(all_executed_tests) == len(test_cases)
        
        # Check that tests were executed (have timing information)
        for test in all_executed_tests:
            assert test.start_time is not None
            assert test.end_time is not None
    
    @pytest.mark.asyncio
    async def test_execute_parallel_tests(self, temp_project_dir):
        """Test executing tests in parallel."""
        os.chdir(temp_project_dir)
        
        # Create multiple test cases
        test_cases = []
        test_calculator_path = temp_project_dir / "tests" / "test_calculator.py"
        
        test_names = ["test_add", "test_subtract", "test_multiply", "test_divide"]
        for test_name in test_names:
            test_case = TestCase(
                id=f"tests/test_calculator.py::{test_name}",
                name=test_name,
                location=TestLocation(
                    file_path=str(test_calculator_path),
                    function_name=test_name
                ),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_cases.append(test_case)
        
        # Configure for parallel execution
        config = TestExecutionConfig(parallel=True, max_workers=2, timeout=60)
        engine = TestExecutionEngine(config)
        framework_command = ["python", "-m", "pytest"]
        
        start_time = time.time()
        result = await engine.execute_tests(test_cases, framework_command)
        end_time = time.time()
        
        # Check result
        assert result.total_tests == len(test_cases)
        
        # Parallel execution should complete
        execution_time = end_time - start_time
        assert execution_time > 0  # Should take some time
        
        # All tests should have results
        all_executed_tests = []
        for suite in result.test_suites:
            all_executed_tests.extend(suite.test_cases)
        
        assert len(all_executed_tests) == len(test_cases)
    
    @pytest.mark.asyncio
    async def test_execute_tests_with_failures(self, temp_project_dir):
        """Test executing tests that include failures."""
        os.chdir(temp_project_dir)
        
        # Use the existing test file that has a designed failure
        test_file = temp_project_dir / "tests" / "test_calculator.py"
        
        # Create test case that should fail (the designed failing test)
        test_case = TestCase(
            id="tests/test_calculator.py::test_failing_test",
            name="test_failing_test",
            location=TestLocation(
                file_path=str(test_file),
                function_name="test_failing_test"
            ),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        config = TestExecutionConfig(parallel=False, timeout=60)
        engine = TestExecutionEngine(config)
        framework_command = ["python", "-m", "pytest"]
        
        result = await engine.execute_tests([test_case], framework_command)
        
        # Check that failure was captured
        assert result.total_tests == 1
        
        executed_test = result.test_suites[0].test_cases[0]
        assert executed_test.status == TestStatus.FAILED
        assert executed_test.error_message is not None
        assert "designed to fail" in executed_test.error_message or "assert False" in executed_test.error_message
        
        # Result should show failure
        assert result.failed_tests == 1
        assert result.passed_tests == 0
        assert result.is_success is False
    
    def test_get_execution_status(self, test_execution_config):
        """Test getting execution status."""
        engine = TestExecutionEngine(test_execution_config)
        
        status = engine.get_execution_status()
        
        assert "is_running" in status
        assert "total_tests" in status
        assert "completed_tests" in status
        assert "failed_tests" in status
        assert "active_workers" in status
        assert "progress_percentage" in status
        
        # Initial state
        assert status["is_running"] is False
        assert status["total_tests"] == 0
        assert status["completed_tests"] == 0
        assert status["failed_tests"] == 0
        assert status["active_workers"] == 0
        assert status["progress_percentage"] == 0
    
    def test_stop_execution(self, test_execution_config):
        """Test stopping execution."""
        engine = TestExecutionEngine(test_execution_config)
        
        # Simulate running state
        engine.is_running = True
        
        # Stop execution
        engine.stop_execution()
        
        assert engine.is_running is False
    
    @pytest.mark.asyncio
    async def test_execution_with_timeout(self, temp_project_dir):
        """Test execution with timeout configuration."""
        os.chdir(temp_project_dir)
        
        # Create a test that includes a slow test
        test_file = temp_project_dir / "tests" / "test_timeout.py"
        test_file.write_text('''
import time

def test_quick():
    """A quick test."""
    assert True

def test_medium_slow():
    """A test that takes a bit of time."""
    time.sleep(0.1)
    assert True
''')
        
        test_case = TestCase(
            id="tests/test_timeout.py::test_medium_slow",
            name="test_medium_slow",
            location=TestLocation(
                file_path=str(test_file),
                function_name="test_medium_slow"
            ),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Set a reasonable timeout
        config = TestExecutionConfig(parallel=False, timeout=30)
        engine = TestExecutionEngine(config)
        framework_command = ["python", "-m", "pytest"]
        
        result = await engine.execute_tests([test_case], framework_command)
        
        # Should complete within timeout
        assert result.total_tests == 1
        executed_test = result.test_suites[0].test_cases[0]
        assert executed_test.status in [TestStatus.PASSED, TestStatus.FAILED]
        assert executed_test.duration is not None
        assert executed_test.duration > 0.05  # Should take at least the sleep time
    
    @pytest.mark.asyncio
    async def test_process_execution_results(self, temp_project_dir, test_execution_config):
        """Test processing of execution results."""
        # Create multiple test cases from different files
        test_cases = []
        
        # Test cases from calculator file
        calc_path = temp_project_dir / "tests" / "test_calculator.py"
        for test_name in ["test_add", "test_subtract"]:
            test_case = TestCase(
                id=f"tests/test_calculator.py::{test_name}",
                name=test_name,
                location=TestLocation(file_path=str(calc_path), function_name=test_name),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_case.status = TestStatus.PASSED
            test_case.duration = 0.05
            test_cases.append(test_case)
        
        # Test case from advanced file
        adv_path = temp_project_dir / "tests" / "test_advanced.py"
        test_case = TestCase(
            id="tests/test_advanced.py::test_list_operations",
            name="test_list_operations",
            location=TestLocation(file_path=str(adv_path), function_name="test_list_operations"),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case.status = TestStatus.FAILED
        test_case.duration = 0.1
        test_cases.append(test_case)
        
        # Process results
        engine = TestExecutionEngine(test_execution_config)
        result = TestExecutionResult(
            session_id="test_session",
            start_time=datetime.now()
        )
        
        processed_result = engine._process_execution_results(result, test_cases)
        
        # Check that suites were created by file
        assert len(processed_result.test_suites) == 2  # Two different files
        
        suite_names = [suite.name for suite in processed_result.test_suites]
        calc_file_in_suites = any("calculator" in name for name in suite_names)
        adv_file_in_suites = any("advanced" in name for name in suite_names)
        
        assert calc_file_in_suites
        assert adv_file_in_suites
        
        # Check totals
        assert processed_result.total_tests == 3
        assert processed_result.passed_tests == 2
        assert processed_result.failed_tests == 1
        
        # Check slow tests (duration > 5.0 seconds, so none should be slow)
        assert len(processed_result.slow_tests) == 0
    
    @pytest.mark.asyncio
    async def test_execution_with_progress_callback(self, temp_project_dir):
        """Test execution with progress callback."""
        os.chdir(temp_project_dir)
        
        # Track progress calls
        progress_calls = []
        
        def progress_callback(completed, total):
            progress_calls.append((completed, total))
        
        # Create test cases
        test_cases = []
        calc_path = temp_project_dir / "tests" / "test_calculator.py"
        
        for i, test_name in enumerate(["test_add", "test_subtract"]):
            test_case = TestCase(
                id=f"tests/test_calculator.py::{test_name}",
                name=test_name,
                location=TestLocation(file_path=str(calc_path), function_name=test_name),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_cases.append(test_case)
        
        config = TestExecutionConfig(parallel=False, timeout=60)
        engine = TestExecutionEngine(config)
        framework_command = ["python", "-m", "pytest"]
        
        result = await engine.execute_tests(test_cases, framework_command, progress_callback)
        
        # Should have received progress updates
        assert len(progress_calls) > 0
        
        # Final progress should match total tests
        if progress_calls:
            final_completed, final_total = progress_calls[-1]
            assert final_total == len(test_cases)
            assert final_completed <= final_total