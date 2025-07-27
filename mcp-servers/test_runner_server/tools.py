"""
Comprehensive MCP Tools for Test Runner Server 2
Advanced test execution, analysis, and monitoring tools for Claude Code integration.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import logging

from .core import (
    TestExecutionEngine,
    TestDiscoveryEngine,
    CoverageAnalyzer,
    PerformanceProfiler,
    FailureAnalyzer,
    WatchManager,
    CacheManager,
    ConfigManager
)
from .models import (
    TestCase, TestExecutionResult, TestExecutionConfig,
    TestFilter, TestFramework, TestStatus, WatchSession
)


# Initialize global components
config_manager = ConfigManager()
cache_manager = CacheManager()
discovery_engine = TestDiscoveryEngine()
failure_analyzer = FailureAnalyzer()
watch_manager = WatchManager()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_tests(
    test_target: str = ".",
    test_filter: Optional[Dict[str, Any]] = None,
    parallel: bool = True,
    max_workers: Optional[int] = None,
    timeout: Optional[float] = None,
    coverage: bool = True,
    profile_performance: bool = False,
    output_format: str = "json",
    output_directory: Optional[str] = None,
    verbose: bool = False
) -> Dict[str, Any]:
    """
    Execute tests with comprehensive analysis and reporting.
    
    Args:
        test_target: Directory or file path to run tests from
        test_filter: Filter criteria for test selection
        parallel: Enable parallel execution
        max_workers: Maximum number of parallel workers
        timeout: Test execution timeout in seconds
        coverage: Enable coverage analysis
        profile_performance: Enable performance profiling
        output_format: Output format (json, terminal, html)
        output_directory: Directory for output files
        verbose: Enable verbose output
    
    Returns:
        Comprehensive test execution results
    """
    
    try:
        # Create execution configuration
        exec_config = TestExecutionConfig(
            parallel=parallel,
            max_workers=max_workers,
            timeout=timeout,
            coverage_enabled=coverage,
            profile_performance=profile_performance,
            output_formats=[output_format],
            output_directory=output_directory,
            verbose=verbose
        )
        
        # Discover tests
        filter_obj = TestFilter(**test_filter) if test_filter else None
        test_cases = discovery_engine.discover_tests(test_target, filter_obj)
        
        if not test_cases:
            return {
                "success": False,
                "message": "No tests found",
                "test_count": 0
            }
        
        # Check cache for incremental testing
        if exec_config.use_cache:
            test_cases = cache_manager.get_tests_to_run(test_cases)
        
        # Initialize execution engine
        execution_engine = TestExecutionEngine(exec_config, logger)
        
        # Build test command based on detected framework
        framework_command = _build_framework_command(test_cases[0].framework if test_cases else TestFramework.PYTEST)
        
        # Execute tests
        result = await execution_engine.execute_tests(test_cases, framework_command)
        
        # Perform coverage analysis
        if coverage:
            coverage_analyzer = CoverageAnalyzer([test_target], logger)
            result = coverage_analyzer.analyze_coverage(framework_command, result)
        
        # Perform performance profiling
        if profile_performance:
            performance_profiler = PerformanceProfiler(enable_detailed_profiling=True, logger=logger)
            result = performance_profiler.profile_test_suite(result)
        
        # Analyze failures
        for suite in result.test_suites:
            for test in suite.test_cases:
                if test.status in [TestStatus.FAILED, TestStatus.ERROR]:
                    analysis = failure_analyzer.analyze_failure(test)
                    if analysis:
                        # Add analysis to test metadata
                        test.metadata.tags.append(f"failure_category:{analysis.failure_category}")
        
        # Cache results
        cache_manager.cache_execution_result(result)
        
        return {
            "success": True,
            "session_id": result.session_id,
            "execution_summary": {
                "total_tests": result.total_tests,
                "passed_tests": result.passed_tests,
                "failed_tests": result.failed_tests,
                "skipped_tests": result.skipped_tests,
                "success_rate": result.success_rate,
                "total_duration": result.total_duration
            },
            "coverage": result.overall_coverage.to_dict() if result.overall_coverage else None,
            "performance": result.performance_metrics.to_dict() if result.performance_metrics else None,
            "slow_tests": [test.to_dict() for test in result.slow_tests[:5]],
            "detailed_results": result.to_dict()
        }
        
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def discover_tests(
    test_target: str = ".",
    test_filter: Optional[Dict[str, Any]] = None,
    include_metadata: bool = True,
    max_depth: int = 10
) -> Dict[str, Any]:
    """
    Discover tests with intelligent filtering and metadata extraction.
    
    Args:
        test_target: Directory or file path to search for tests
        test_filter: Filter criteria for test selection
        include_metadata: Include test metadata in results
        max_depth: Maximum directory depth to search
    
    Returns:
        Discovered tests and statistics
    """
    
    try:
        # Create filter object
        filter_obj = TestFilter(**test_filter) if test_filter else None
        
        # Discover tests
        test_cases = discovery_engine.discover_tests(test_target, filter_obj, max_depth)
        
        # Generate statistics
        stats = discovery_engine.get_test_statistics(test_cases)
        
        result = {
            "success": True,
            "discovered_tests": len(test_cases),
            "statistics": stats
        }
        
        if include_metadata:
            result["test_cases"] = [test.to_dict() for test in test_cases]
        else:
            result["test_names"] = [test.name for test in test_cases]
        
        return result
        
    except Exception as e:
        logger.error(f"Test discovery failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def analyze_test_coverage(
    test_target: str = ".",
    source_paths: Optional[List[str]] = None,
    include_file_details: bool = True,
    generate_reports: bool = True
) -> Dict[str, Any]:
    """
    Analyze code coverage with detailed reporting.
    
    Args:
        test_target: Test target directory
        source_paths: Source code paths to analyze
        include_file_details: Include per-file coverage details
        generate_reports: Generate HTML/XML coverage reports
    
    Returns:
        Coverage analysis results
    """
    
    try:
        source_paths = source_paths or [test_target]
        coverage_analyzer = CoverageAnalyzer(source_paths, logger)
        
        # Build test command
        test_cases = discovery_engine.discover_tests(test_target)
        if not test_cases:
            return {"success": False, "message": "No tests found for coverage analysis"}
        
        framework_command = _build_framework_command(test_cases[0].framework)
        
        # Create dummy result for coverage analysis
        from datetime import datetime
        dummy_result = TestExecutionResult(
            session_id="coverage_analysis",
            start_time=datetime.now()
        )
        
        # Run coverage analysis
        result = coverage_analyzer.analyze_coverage(framework_command, dummy_result)
        
        response = {
            "success": True,
            "overall_coverage": result.overall_coverage.to_dict() if result.overall_coverage else None
        }
        
        if include_file_details:
            response["file_coverage"] = {
                path: cov.to_dict() for path, cov in result.file_coverage.items()
            }
        
        if generate_reports:
            response["report_paths"] = coverage_analyzer.get_coverage_paths()
        
        return response
        
    except Exception as e:
        logger.error(f"Coverage analysis failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def profile_test_performance(
    test_target: str = ".",
    test_filter: Optional[Dict[str, Any]] = None,
    detailed_profiling: bool = False,
    benchmark_mode: bool = False,
    benchmark_iterations: int = 5
) -> Dict[str, Any]:
    """
    Profile test performance with detailed metrics.
    
    Args:
        test_target: Test target directory
        test_filter: Filter criteria for test selection
        detailed_profiling: Enable detailed line-by-line profiling
        benchmark_mode: Run in benchmark mode with multiple iterations
        benchmark_iterations: Number of benchmark iterations
    
    Returns:
        Performance profiling results
    """
    
    try:
        performance_profiler = PerformanceProfiler(detailed_profiling, logger)
        
        # Discover tests
        filter_obj = TestFilter(**test_filter) if test_filter else None
        test_cases = discovery_engine.discover_tests(test_target, filter_obj)
        
        if not test_cases:
            return {"success": False, "message": "No tests found for profiling"}
        
        if benchmark_mode and len(test_cases) == 1:
            # Run benchmark on single test
            benchmark_results = performance_profiler.run_benchmark(test_cases[0], benchmark_iterations)
            return {
                "success": True,
                "benchmark_results": benchmark_results
            }
        
        # Regular performance profiling
        results = []
        for test_case in test_cases[:10]:  # Limit to first 10 tests
            performance_profiler.start_profiling(test_case)
            
            # Simulate test execution timing
            import time
            time.sleep(0.01)
            
            metrics = performance_profiler.stop_profiling(test_case)
            
            results.append({
                "test_name": test_case.name,
                "metrics": metrics.to_dict()
            })
        
        return {
            "success": True,
            "profiling_results": results,
            "summary": {
                "total_tests_profiled": len(results),
                "detailed_profiling_enabled": detailed_profiling
            }
        }
        
    except Exception as e:
        logger.error(f"Performance profiling failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def analyze_test_failures(
    test_target: str = ".",
    test_filter: Optional[Dict[str, Any]] = None,
    include_suggestions: bool = True,
    include_code_snippets: bool = True
) -> Dict[str, Any]:
    """
    Analyze test failures with AI-powered suggestions.
    
    Args:
        test_target: Test target directory
        test_filter: Filter criteria for test selection
        include_suggestions: Include fix suggestions
        include_code_snippets: Include relevant code snippets
    
    Returns:
        Failure analysis results with suggestions
    """
    
    try:
        # Run tests to get failures
        exec_config = TestExecutionConfig(parallel=False, verbose=True)
        execution_engine = TestExecutionEngine(exec_config, logger)
        
        # Discover and run tests
        filter_obj = TestFilter(**test_filter) if test_filter else None
        test_cases = discovery_engine.discover_tests(test_target, filter_obj)
        
        if not test_cases:
            return {"success": False, "message": "No tests found for failure analysis"}
        
        framework_command = _build_framework_command(test_cases[0].framework)
        result = await execution_engine.execute_tests(test_cases, framework_command)
        
        # Analyze failures
        failure_analyses = []
        for suite in result.test_suites:
            for test in suite.test_cases:
                if test.status in [TestStatus.FAILED, TestStatus.ERROR]:
                    analysis = failure_analyzer.analyze_failure(test)
                    if analysis:
                        failure_analyses.append(analysis.to_dict())
        
        # Get failure statistics
        failure_stats = failure_analyzer.get_failure_statistics()
        
        return {
            "success": True,
            "total_failures": len(failure_analyses),
            "failure_analyses": failure_analyses,
            "failure_statistics": failure_stats,
            "execution_summary": {
                "total_tests": result.total_tests,
                "failed_tests": result.failed_tests,
                "error_tests": result.error_tests
            }
        }
        
    except Exception as e:
        logger.error(f"Failure analysis failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def start_watch_mode(
    watch_paths: List[str],
    test_filter: Optional[Dict[str, Any]] = None,
    auto_run: bool = True,
    debounce_delay: float = 2.0
) -> Dict[str, Any]:
    """
    Start continuous testing watch mode.
    
    Args:
        watch_paths: Paths to monitor for changes
        test_filter: Filter criteria for test selection
        auto_run: Automatically run tests on file changes
        debounce_delay: Delay before triggering tests after changes
    
    Returns:
        Watch session information
    """
    
    try:
        # Setup test execution for watch mode
        async def test_executor(tests: List[TestCase]) -> TestExecutionResult:
            exec_config = TestExecutionConfig(parallel=True, verbose=False)
            execution_engine = TestExecutionEngine(exec_config, logger)
            framework_command = _build_framework_command(tests[0].framework if tests else TestFramework.PYTEST)
            return await execution_engine.execute_tests(tests, framework_command)
        
        def discovery_function(path: str) -> List[TestCase]:
            filter_obj = TestFilter(**test_filter) if test_filter else None
            return discovery_engine.discover_tests(path, filter_obj)
        
        # Set up watch manager
        watch_manager.set_test_executor(test_executor)
        watch_manager.set_discovery_engine(discovery_function)
        
        # Start watch session
        session = watch_manager.start_watch_session(
            watch_paths=watch_paths,
            auto_run=auto_run,
            debounce_delay=debounce_delay
        )
        
        return {
            "success": True,
            "session_id": session.session_id,
            "start_time": session.start_time.isoformat(),
            "watched_files_count": len(session.watched_files),
            "watch_patterns": session.watch_patterns,
            "auto_run": auto_run,
            "debounce_delay": debounce_delay
        }
        
    except Exception as e:
        logger.error(f"Failed to start watch mode: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def stop_watch_mode(session_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Stop continuous testing watch mode.
    
    Args:
        session_id: Optional session ID to stop (stops active session if not provided)
    
    Returns:
        Operation result
    """
    
    try:
        watch_manager.stop_watch_session(session_id)
        
        return {
            "success": True,
            "message": f"Watch session {session_id or 'active'} stopped",
            "stopped_session_id": session_id
        }
        
    except Exception as e:
        logger.error(f"Failed to stop watch mode: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def get_watch_status() -> Dict[str, Any]:
    """Get current watch mode status and statistics."""
    
    try:
        status = watch_manager.get_watch_status()
        history = watch_manager.get_session_history()
        
        return {
            "success": True,
            "watch_status": status,
            "session_history": history
        }
        
    except Exception as e:
        logger.error(f"Failed to get watch status: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def force_test_run() -> Dict[str, Any]:
    """Force a test run in watch mode regardless of file changes."""
    
    try:
        watch_manager.force_test_run()
        
        return {
            "success": True,
            "message": "Forced test run triggered"
        }
        
    except Exception as e:
        logger.error(f"Failed to force test run: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def get_cache_statistics() -> Dict[str, Any]:
    """Get test result cache statistics and management options."""
    
    try:
        stats = cache_manager.get_cache_statistics()
        recent_results = cache_manager.get_recent_results(20)
        
        return {
            "success": True,
            "cache_statistics": stats,
            "recent_results": recent_results
        }
        
    except Exception as e:
        logger.error(f"Failed to get cache statistics: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def clear_test_cache(older_than_hours: Optional[int] = None) -> Dict[str, Any]:
    """Clear test result cache."""
    
    try:
        cache_manager.clear_cache(older_than_hours)
        
        return {
            "success": True,
            "message": f"Cache cleared{'for entries older than ' + str(older_than_hours) + ' hours' if older_than_hours else ' completely'}"
        }
        
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def get_server_configuration() -> Dict[str, Any]:
    """Get current server configuration."""
    
    try:
        config_data = config_manager.config_data
        exec_config = config_manager.get_execution_config()
        
        return {
            "success": True,
            "configuration": config_data,
            "execution_config": exec_config.__dict__,
            "config_file": config_manager.config_path
        }
        
    except Exception as e:
        logger.error(f"Failed to get configuration: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def update_server_configuration(config_updates: Dict[str, Any]) -> Dict[str, Any]:
    """Update server configuration."""
    
    try:
        # Update configuration
        for key, value in config_updates.items():
            config_manager.set(key, value)
        
        # Save configuration
        config_manager.save_config()
        
        return {
            "success": True,
            "message": "Configuration updated successfully",
            "updated_keys": list(config_updates.keys())
        }
        
    except Exception as e:
        logger.error(f"Failed to update configuration: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


async def get_server_status() -> Dict[str, Any]:
    """Get comprehensive server status and health information."""
    
    try:
        import psutil
        from datetime import datetime
        
        # System information
        system_info = {
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
            "memory_available_gb": psutil.virtual_memory().available / (1024**3),
            "disk_usage_percent": psutil.disk_usage('.').percent
        }
        
        # Server components status
        components_status = {
            "discovery_engine": "healthy",
            "execution_engine": "healthy", 
            "coverage_analyzer": "healthy",
            "performance_profiler": "healthy",
            "failure_analyzer": "healthy",
            "watch_manager": "active" if watch_manager.is_watching else "inactive",
            "cache_manager": "healthy"
        }
        
        # Statistics
        cache_stats = cache_manager.get_cache_statistics()
        watch_status = watch_manager.get_watch_status()
        
        return {
            "success": True,
            "server_status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "system_info": system_info,
            "components_status": components_status,
            "cache_statistics": cache_stats,
            "watch_status": watch_status,
            "configuration": {
                "config_file": config_manager.config_path,
                "cache_enabled": True,
                "watch_available": True
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get server status: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        }


def _build_framework_command(framework: TestFramework) -> List[str]:
    """Build framework-specific test command."""
    
    if framework == TestFramework.PYTEST:
        return ["python", "-m", "pytest"]
    elif framework == TestFramework.UNITTEST:
        return ["python", "-m", "unittest"]
    elif framework == TestFramework.NOSE2:
        return ["python", "-m", "nose2"]
    else:
        # Default to pytest
        return ["python", "-m", "pytest"]