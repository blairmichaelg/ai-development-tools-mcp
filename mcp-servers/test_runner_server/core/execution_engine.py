"""
Test Execution Engine - Core parallel test execution with intelligent scheduling
"""

import asyncio
import concurrent.futures
import multiprocessing
import subprocess
import time
import uuid
import signal
import psutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Tuple
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import threading
import queue
import logging

from ..models import (
    TestCase, TestSuite, TestExecutionResult, TestExecutionConfig,
    TestStatus, TestFramework, PerformanceMetrics
)


class ExecutionWorker:
    """Individual worker for executing tests."""
    
    def __init__(self, worker_id: str, timeout: float = 300):
        self.worker_id = worker_id
        self.timeout = timeout
        self.current_test: Optional[TestCase] = None
        self.start_time: Optional[datetime] = None
        
    def execute_test(self, test_case: TestCase, framework_command: List[str]) -> TestCase:
        """Execute a single test case."""
        self.current_test = test_case
        self.start_time = datetime.now()
        
        test_case.status = TestStatus.RUNNING
        test_case.start_time = self.start_time
        
        try:
            # Build test-specific command
            cmd = self._build_test_command(framework_command, test_case)
            
            # Execute with timeout and monitoring
            result = self._execute_with_monitoring(cmd, test_case)
            
            # Parse results
            test_case = self._parse_test_result(test_case, result)
            
        except subprocess.TimeoutExpired:
            test_case.status = TestStatus.TIMEOUT
            test_case.error_message = f"Test timed out after {self.timeout} seconds"
            
        except Exception as e:
            test_case.status = TestStatus.ERROR
            test_case.error_message = str(e)
            
        finally:
            test_case.end_time = datetime.now()
            if test_case.start_time:
                test_case.duration = (test_case.end_time - test_case.start_time).total_seconds()
            
            self.current_test = None
            
        return test_case
    
    def _build_test_command(self, base_command: List[str], test_case: TestCase) -> List[str]:
        """Build framework-specific command for individual test."""
        cmd = base_command.copy()
        
        if test_case.framework == TestFramework.PYTEST:
            # pytest specific test selection
            test_path = f"{test_case.location.file_path}::{test_case.location.function_name}"
            if test_case.location.class_name:
                test_path = f"{test_case.location.file_path}::{test_case.location.class_name}::{test_case.location.function_name}"
            cmd.extend(["-v", test_path])
            
        elif test_case.framework == TestFramework.UNITTEST:
            # unittest specific test selection
            module_path = test_case.location.module_name or test_case.location.file_path.replace('.py', '').replace('/', '.')
            test_path = f"{module_path}.{test_case.location.class_name}.{test_case.location.function_name}"
            cmd.extend([test_path])
            
        # Add timeout if specified
        if test_case.metadata.timeout:
            if test_case.framework == TestFramework.PYTEST:
                cmd.extend(["--timeout", str(test_case.metadata.timeout)])
        
        return cmd
    
    def _execute_with_monitoring(self, cmd: List[str], test_case: TestCase) -> subprocess.CompletedProcess:
        """Execute command with resource monitoring."""
        env = {
            'PYTHONPATH': ':'.join([str(Path.cwd()), *subprocess.os.environ.get('PYTHONPATH', '').split(':')]),
            **subprocess.os.environ
        }
        
        # Start process with monitoring
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            cwd=Path.cwd()
        )
        
        # Monitor resources
        start_time = time.time()
        max_memory = 0
        cpu_times = []
        
        try:
            ps_process = psutil.Process(process.pid)
            
            while process.poll() is None:
                try:
                    # Monitor memory
                    memory_info = ps_process.memory_info()
                    max_memory = max(max_memory, memory_info.rss / 1024 / 1024)  # MB
                    
                    # Monitor CPU
                    cpu_percent = ps_process.cpu_percent()
                    cpu_times.append(cpu_percent)
                    
                    time.sleep(0.1)  # Small delay
                    
                    # Check timeout
                    if time.time() - start_time > self.timeout:
                        process.terminate()
                        time.sleep(2)
                        if process.poll() is None:
                            process.kill()
                        raise subprocess.TimeoutExpired(cmd, self.timeout)
                        
                except psutil.NoSuchProcess:
                    break
                    
        except Exception:
            # If monitoring fails, just wait for process
            pass
        
        # Get final result
        stdout, stderr = process.communicate()
        
        # Store performance metrics
        execution_time = time.time() - start_time
        avg_cpu = sum(cpu_times) / len(cpu_times) if cpu_times else 0
        
        # Create performance metrics (will be attached to test case later)
        setattr(test_case, '_performance_metrics', PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=max_memory,
            cpu_usage_percent=avg_cpu,
            peak_memory_mb=max_memory
        ))
        
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=process.returncode,
            stdout=stdout,
            stderr=stderr
        )
    
    def _parse_test_result(self, test_case: TestCase, result: subprocess.CompletedProcess) -> TestCase:
        """Parse test execution result."""
        test_case.stdout = result.stdout
        test_case.stderr = result.stderr
        
        # Determine status based on return code and output
        if result.returncode == 0:
            test_case.status = TestStatus.PASSED
        else:
            # Parse framework-specific output for more detailed status
            if test_case.framework == TestFramework.PYTEST:
                test_case = self._parse_pytest_output(test_case, result)
            elif test_case.framework == TestFramework.UNITTEST:
                test_case = self._parse_unittest_output(test_case, result)
            else:
                test_case.status = TestStatus.FAILED
                test_case.error_message = f"Command failed with return code {result.returncode}"
        
        return test_case
    
    def _parse_pytest_output(self, test_case: TestCase, result: subprocess.CompletedProcess) -> TestCase:
        """Parse pytest-specific output."""
        output = result.stdout + result.stderr
        
        if "FAILED" in output:
            test_case.status = TestStatus.FAILED
            # Extract error message and traceback
            lines = output.split('\n')
            in_traceback = False
            traceback_lines = []
            error_lines = []
            
            for line in lines:
                if "FAILURES" in line or "ERRORS" in line:
                    in_traceback = True
                elif in_traceback and line.strip():
                    if line.startswith('E   '):
                        error_lines.append(line[4:])  # Remove 'E   ' prefix
                    else:
                        traceback_lines.append(line)
            
            test_case.traceback = '\n'.join(traceback_lines) if traceback_lines else None
            test_case.error_message = '\n'.join(error_lines) if error_lines else "Test failed"
            
        elif "SKIPPED" in output:
            test_case.status = TestStatus.SKIPPED
            # Extract skip reason
            if "SKIPPED [" in output:
                skip_line = [line for line in output.split('\n') if "SKIPPED [" in line]
                if skip_line:
                    test_case.error_message = skip_line[0].split('] ', 1)[-1] if '] ' in skip_line[0] else "Skipped"
        else:
            test_case.status = TestStatus.PASSED
            
        return test_case
    
    def _parse_unittest_output(self, test_case: TestCase, result: subprocess.CompletedProcess) -> TestCase:
        """Parse unittest-specific output."""
        output = result.stdout + result.stderr
        
        if "FAIL:" in output or "ERROR:" in output:
            test_case.status = TestStatus.FAILED
            # Extract traceback
            lines = output.split('\n')
            in_traceback = False
            traceback_lines = []
            
            for line in lines:
                if line.startswith('Traceback') or "AssertionError" in line:
                    in_traceback = True
                if in_traceback:
                    traceback_lines.append(line)
                    
            test_case.traceback = '\n'.join(traceback_lines) if traceback_lines else None
            test_case.error_message = traceback_lines[-1] if traceback_lines else "Test failed"
            
        elif "SKIP:" in output:
            test_case.status = TestStatus.SKIPPED
            skip_lines = [line for line in output.split('\n') if "SKIP:" in line]
            if skip_lines:
                test_case.error_message = skip_lines[0].split('SKIP: ', 1)[-1]
        else:
            test_case.status = TestStatus.PASSED
            
        return test_case


class TestExecutionEngine:
    """High-performance parallel test execution engine."""
    
    def __init__(self, config: TestExecutionConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        
        # Execution state
        self.active_workers: Dict[str, ExecutionWorker] = {}
        self.execution_queue: queue.Queue = queue.Queue()
        self.results_queue: queue.Queue = queue.Queue()
        self.is_running = False
        
        # Threading
        self.executor: Optional[ThreadPoolExecutor] = None
        self.monitor_thread: Optional[threading.Thread] = None
        
        # Statistics
        self.total_tests = 0
        self.completed_tests = 0
        self.failed_tests = 0
        
    async def execute_tests(
        self, 
        test_cases: List[TestCase], 
        framework_command: List[str],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> TestExecutionResult:
        """Execute test cases with parallel processing."""
        
        session_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        self.logger.info(f"Starting test execution session {session_id} with {len(test_cases)} tests")
        
        # Initialize execution state
        self.total_tests = len(test_cases)
        self.completed_tests = 0
        self.failed_tests = 0
        self.is_running = True
        
        # Determine worker count
        max_workers = self.config.max_workers or min(multiprocessing.cpu_count(), len(test_cases))
        
        # Create result object
        result = TestExecutionResult(
            session_id=session_id,
            start_time=start_time,
            framework=TestFramework.PYTEST,  # Default, should be detected
            configuration=self.config.__dict__
        )
        
        try:
            if self.config.parallel and len(test_cases) > 1:
                # Parallel execution
                executed_tests = await self._execute_parallel(
                    test_cases, framework_command, max_workers, progress_callback
                )
            else:
                # Sequential execution
                executed_tests = await self._execute_sequential(
                    test_cases, framework_command, progress_callback
                )
            
            # Process results
            result = self._process_execution_results(result, executed_tests)
            
        except Exception as e:
            self.logger.error(f"Test execution failed: {e}")
            raise
        finally:
            self.is_running = False
            
        result.end_time = datetime.now()
        result.total_duration = (result.end_time - result.start_time).total_seconds()
        
        self.logger.info(f"Test execution completed: {result.passed_tests}/{result.total_tests} passed")
        
        return result
    
    async def _execute_parallel(
        self, 
        test_cases: List[TestCase], 
        framework_command: List[str],
        max_workers: int,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> List[TestCase]:
        """Execute tests in parallel using thread pool."""
        
        executed_tests = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            self.executor = executor
            
            # Submit all test cases
            future_to_test = {
                executor.submit(self._execute_single_test, test_case, framework_command): test_case
                for test_case in test_cases
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_test):
                try:
                    executed_test = future.result(timeout=self.config.timeout)
                    executed_tests.append(executed_test)
                    
                    self.completed_tests += 1
                    if executed_test.status == TestStatus.FAILED:
                        self.failed_tests += 1
                    
                    # Progress callback
                    if progress_callback:
                        progress_callback(self.completed_tests, self.total_tests)
                        
                    self.logger.debug(f"Completed test: {executed_test.name} - {executed_test.status.value}")
                    
                except Exception as e:
                    test_case = future_to_test[future]
                    test_case.status = TestStatus.ERROR
                    test_case.error_message = str(e)
                    executed_tests.append(test_case)
                    self.logger.error(f"Test execution error for {test_case.name}: {e}")
        
        return executed_tests
    
    async def _execute_sequential(
        self, 
        test_cases: List[TestCase], 
        framework_command: List[str],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> List[TestCase]:
        """Execute tests sequentially."""
        
        executed_tests = []
        
        for i, test_case in enumerate(test_cases):
            try:
                executed_test = self._execute_single_test(test_case, framework_command)
                executed_tests.append(executed_test)
                
                self.completed_tests += 1
                if executed_test.status == TestStatus.FAILED:
                    self.failed_tests += 1
                    
                # Progress callback
                if progress_callback:
                    progress_callback(self.completed_tests, self.total_tests)
                    
                self.logger.debug(f"Completed test: {executed_test.name} - {executed_test.status.value}")
                
            except Exception as e:
                test_case.status = TestStatus.ERROR
                test_case.error_message = str(e)
                executed_tests.append(test_case)
                self.logger.error(f"Test execution error for {test_case.name}: {e}")
        
        return executed_tests
    
    def _execute_single_test(self, test_case: TestCase, framework_command: List[str]) -> TestCase:
        """Execute a single test case (thread-safe)."""
        worker_id = threading.current_thread().name
        worker = ExecutionWorker(worker_id, self.config.timeout or 60)
        
        # Track active worker
        self.active_workers[worker_id] = worker
        
        try:
            return worker.execute_test(test_case, framework_command)
        finally:
            # Clean up worker
            if worker_id in self.active_workers:
                del self.active_workers[worker_id]
    
    def _process_execution_results(self, result: TestExecutionResult, executed_tests: List[TestCase]) -> TestExecutionResult:
        """Process and organize test execution results."""
        
        # Group tests by file/suite
        suites: Dict[str, TestSuite] = {}
        
        for test in executed_tests:
            suite_name = test.location.file_path
            
            if suite_name not in suites:
                suites[suite_name] = TestSuite(name=suite_name)
            
            suites[suite_name].test_cases.append(test)
        
        result.test_suites = list(suites.values())
        
        # Calculate totals
        result.total_tests = len(executed_tests)
        result.passed_tests = len([t for t in executed_tests if t.status == TestStatus.PASSED])
        result.failed_tests = len([t for t in executed_tests if t.status == TestStatus.FAILED])
        result.skipped_tests = len([t for t in executed_tests if t.status == TestStatus.SKIPPED])
        result.error_tests = len([t for t in executed_tests if t.status == TestStatus.ERROR])
        
        # Find slow tests
        slow_threshold = 5.0  # seconds
        result.slow_tests = [
            test for test in executed_tests 
            if test.duration and test.duration > slow_threshold
        ]
        
        # Sort slow tests by duration
        result.slow_tests.sort(key=lambda t: t.duration or 0, reverse=True)
        
        return result
    
    def stop_execution(self):
        """Stop test execution gracefully."""
        self.logger.info("Stopping test execution...")
        self.is_running = False
        
        # Terminate active workers
        for worker in self.active_workers.values():
            if worker.current_test:
                worker.current_test.status = TestStatus.ERROR
                worker.current_test.error_message = "Execution stopped by user"
        
        # Shutdown executor
        if self.executor:
            self.executor.shutdown(wait=False)
    
    def get_execution_status(self) -> Dict[str, Any]:
        """Get current execution status."""
        return {
            'is_running': self.is_running,
            'total_tests': self.total_tests,
            'completed_tests': self.completed_tests,
            'failed_tests': self.failed_tests,
            'active_workers': len(self.active_workers),
            'progress_percentage': (self.completed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
        }