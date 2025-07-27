"""
Tests for MCP tools functionality.
Integration tests for all MCP tools without mocking core functionality.
"""

import pytest
import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from test_runner_server.tools import *
from test_runner_server.models import (
    TestFilter, TestExecutionConfig, TestFramework
)


class TestDiscoverTests:
    """Test discover_tests MCP tool."""
    
    @pytest.mark.asyncio
    async def test_discover_tests_basic(self, temp_project_dir):
        """Test basic test discovery."""
        os.chdir(temp_project_dir)
        
        result = await discover_tests(
            test_target=str(temp_project_dir),
            test_filter={}
        )
        
        assert "tests" in result
        assert "statistics" in result
        
        tests = result["tests"]
        assert len(tests) > 0
        
        # Check test structure
        for test in tests:
            assert "id" in test
            assert "name" in test
            assert "location" in test
            assert "framework" in test
            assert "metadata" in test
        
        # Check statistics
        stats = result["statistics"]
        assert "total_tests" in stats
        assert "by_framework" in stats
        assert "by_file" in stats
    
    @pytest.mark.asyncio
    async def test_discover_tests_with_filter(self, temp_project_dir):
        """Test test discovery with filtering."""
        os.chdir(temp_project_dir)
        
        # Test with pattern filter
        result = await discover_tests(
            test_target=str(temp_project_dir),
            test_filter={"patterns": ["*calculator*"]}
        )
        
        tests = result["tests"]
        assert len(tests) > 0
        
        # All tests should be from calculator file
        for test in tests:
            assert "calculator" in test["location"]["file_path"].lower()
    
    @pytest.mark.asyncio
    async def test_discover_tests_with_tags(self, temp_project_dir):
        """Test test discovery with tag filtering."""
        os.chdir(temp_project_dir)
        
        result = await discover_tests(
            test_target=str(temp_project_dir),
            test_filter={"tags": ["unit"], "exclude_tags": ["slow"]}
        )
        
        assert "tests" in result
        tests = result["tests"]
        
        # Should exclude tests with "slow" tag
        for test in tests:
            tags = test["metadata"]["tags"]
            assert "slow" not in tags


class TestRunTests:
    """Test run_tests MCP tool."""
    
    @pytest.mark.asyncio
    async def test_run_tests_basic(self, temp_project_dir):
        """Test basic test execution."""
        os.chdir(temp_project_dir)
        
        result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={},
            parallel=False,
            timeout=60,
            coverage=True
        )
        
        assert "session_id" in result
        assert "start_time" in result
        assert "end_time" in result
        assert "total_tests" in result
        assert "passed_tests" in result
        assert "failed_tests" in result
        assert "test_suites" in result
        
        # Should have executed some tests
        assert result["total_tests"] > 0
        
        # Check test suites structure
        test_suites = result["test_suites"]
        assert len(test_suites) > 0
        
        for suite in test_suites:
            assert "name" in suite
            assert "test_cases" in suite
            assert "total_tests" in suite
    
    @pytest.mark.asyncio
    async def test_run_tests_parallel(self, temp_project_dir):
        """Test parallel test execution."""
        os.chdir(temp_project_dir)
        
        result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={},
            parallel=True,
            max_workers=2,
            timeout=60
        )
        
        assert "session_id" in result
        assert result["total_tests"] > 0
        
        # Should complete successfully
        assert "end_time" in result
        assert result["end_time"] is not None
    
    @pytest.mark.asyncio
    async def test_run_tests_with_coverage(self, temp_project_dir):
        """Test test execution with coverage analysis."""
        os.chdir(temp_project_dir)
        
        result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={},
            coverage=True,
            output_format="json"
        )
        
        # Should include coverage data
        if "overall_coverage" in result:
            coverage = result["overall_coverage"]
            assert "coverage_percentage" in coverage
            assert "total_lines" in coverage
            assert "covered_lines" in coverage


class TestAnalyzeTestFailures:
    """Test analyze_test_failures MCP tool."""
    
    @pytest.mark.asyncio
    async def test_analyze_test_failures_basic(self, temp_project_dir):
        """Test basic failure analysis."""
        os.chdir(temp_project_dir)
        
        # First run tests to get some failures
        test_result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={},
            parallel=False
        )
        
        # Analyze failures
        result = await analyze_test_failures(
            test_target=str(temp_project_dir),
            include_suggestions=True
        )
        
        assert "failure_analysis" in result
        assert "summary" in result
        assert "recommendations" in result
        
        analysis = result["failure_analysis"]
        
        # Even if no failures, should have analysis structure
        assert "total_failures" in analysis
        assert "failure_patterns" in analysis
    
    @pytest.mark.asyncio
    async def test_analyze_test_failures_with_real_failure(self, temp_project_dir):
        """Test failure analysis with actual test failure."""
        os.chdir(temp_project_dir)
        
        # The temp project has a designed failing test
        result = await analyze_test_failures(
            test_target=str(temp_project_dir),
            include_suggestions=True,
            include_code_snippets=True
        )
        
        analysis = result["failure_analysis"]
        
        if analysis["total_failures"] > 0:
            assert "detailed_analyses" in result
            detailed = result["detailed_analyses"]
            
            # Should have analysis for each failure
            for analysis_item in detailed:
                assert "test_case_id" in analysis_item
                assert "failure_category" in analysis_item
                assert "confidence_score" in analysis_item
                assert "suggested_fixes" in analysis_item


class TestProfileTestPerformance:
    """Test profile_test_performance MCP tool."""
    
    @pytest.mark.asyncio
    async def test_profile_performance_basic(self, temp_project_dir):
        """Test basic performance profiling."""
        os.chdir(temp_project_dir)
        
        result = await profile_test_performance(
            test_target=str(temp_project_dir),
            detailed_profiling=False,
            benchmark_mode=False
        )
        
        assert "performance_report" in result
        assert "slowest_tests" in result
        assert "system_info" in result
        
        report = result["performance_report"]
        assert "summary" in report
        assert "total_tests" in report["summary"]
        
        # Check system info
        sys_info = result["system_info"]
        assert "cpu_count" in sys_info
        assert "memory_total_gb" in sys_info
    
    @pytest.mark.asyncio
    async def test_profile_performance_benchmark(self, temp_project_dir):
        """Test performance profiling in benchmark mode."""
        os.chdir(temp_project_dir)
        
        result = await profile_test_performance(
            test_target=str(temp_project_dir),
            benchmark_mode=True,
            benchmark_iterations=2  # Keep low for testing
        )
        
        assert "performance_report" in result
        report = result["performance_report"]
        
        if "benchmark_results" in report:
            benchmark = report["benchmark_results"]
            assert "iterations" in benchmark
            assert benchmark["iterations"] == 2


class TestAnalyzeTestCoverage:
    """Test analyze_test_coverage MCP tool."""
    
    @pytest.mark.asyncio
    async def test_analyze_coverage_basic(self, temp_project_dir):
        """Test basic coverage analysis."""
        os.chdir(temp_project_dir)
        
        result = await analyze_test_coverage(
            test_target=str(temp_project_dir),
            source_paths=[str(temp_project_dir / "src")],
            include_file_details=True
        )
        
        assert "coverage_report" in result
        assert "summary" in result
        
        report = result["coverage_report"]
        assert "summary" in report
        
        summary = report["summary"]
        assert "overall_coverage" in summary
        assert "total_files" in summary


class TestWatchModeTools:
    """Test watch mode MCP tools."""
    
    @pytest.mark.asyncio
    async def test_start_watch_mode(self, temp_project_dir):
        """Test starting watch mode."""
        os.chdir(temp_project_dir)
        
        result = await start_watch_mode(
            watch_paths=[str(temp_project_dir)],
            test_filter={},
            auto_run=True,
            debounce_delay=1.0
        )
        
        assert "session_id" in result
        assert "status" in result
        assert "watch_info" in result
        
        session_id = result["session_id"]
        assert session_id is not None
        
        # Clean up - stop the watch session
        try:
            await stop_watch_mode(session_id=session_id)
        except:
            pass  # May already be stopped
    
    @pytest.mark.asyncio
    async def test_get_watch_status(self, temp_project_dir):
        """Test getting watch status."""
        os.chdir(temp_project_dir)
        
        result = await get_watch_status()
        
        assert "active_sessions" in result
        assert "watch_statistics" in result
        
        # Should be a list (may be empty)
        assert isinstance(result["active_sessions"], list)
    
    @pytest.mark.asyncio
    async def test_stop_watch_mode(self, temp_project_dir):
        """Test stopping watch mode."""
        # Start a session first
        start_result = await start_watch_mode(
            watch_paths=[str(temp_project_dir)],
            test_filter={}
        )
        
        session_id = start_result["session_id"]
        
        # Stop the session
        result = await stop_watch_mode(session_id=session_id)
        
        assert "success" in result
        assert result["success"] is True


class TestCacheManagement:
    """Test cache management MCP tools."""
    
    @pytest.mark.asyncio
    async def test_get_cache_statistics(self, temp_project_dir):
        """Test getting cache statistics."""
        os.chdir(temp_project_dir)
        
        result = await get_cache_statistics()
        
        assert "cache_stats" in result
        stats = result["cache_stats"]
        
        assert "total_cached_tests" in stats
        assert "valid_cached_tests" in stats
        assert "cache_hit_rate" in stats
        assert "cache_size_mb" in stats
        assert "cache_version" in stats
    
    @pytest.mark.asyncio
    async def test_clear_test_cache(self, temp_project_dir):
        """Test clearing test cache."""
        os.chdir(temp_project_dir)
        
        result = await clear_test_cache(older_than_hours=None)
        
        assert "success" in result
        assert "message" in result
        assert result["success"] is True


class TestConfigurationTools:
    """Test configuration management MCP tools."""
    
    @pytest.mark.asyncio
    async def test_get_server_configuration(self, temp_project_dir):
        """Test getting server configuration."""
        os.chdir(temp_project_dir)
        
        result = await get_server_configuration()
        
        assert "configuration" in result
        config = result["configuration"]
        
        # Should have main configuration sections
        assert "execution" in config
        assert "discovery" in config
        assert "coverage" in config
    
    @pytest.mark.asyncio
    async def test_update_server_configuration(self, temp_project_dir):
        """Test updating server configuration."""
        os.chdir(temp_project_dir)
        
        # Update some configuration
        config_updates = {
            "execution.max_workers": 6,
            "coverage.minimum_threshold": 85.0
        }
        
        result = await update_server_configuration(config_updates=config_updates)
        
        assert "success" in result
        assert "updated_config" in result
        assert result["success"] is True
        
        # Check that values were updated
        updated_config = result["updated_config"]
        assert updated_config["execution"]["max_workers"] == 6
        assert updated_config["coverage"]["minimum_threshold"] == 85.0


class TestServerStatus:
    """Test server status MCP tool."""
    
    @pytest.mark.asyncio
    async def test_get_server_status(self, temp_project_dir):
        """Test getting comprehensive server status."""
        os.chdir(temp_project_dir)
        
        result = await get_server_status()
        
        assert "server_info" in result
        assert "system_info" in result
        assert "health_checks" in result
        assert "recent_activity" in result
        
        # Check server info
        server_info = result["server_info"]
        assert "version" in server_info
        assert "uptime" in server_info
        assert "status" in server_info
        
        # Check system info
        system_info = result["system_info"]
        assert "python_version" in system_info
        assert "platform" in system_info
        assert "memory_usage" in system_info
        
        # Check health checks
        health = result["health_checks"]
        assert "overall_status" in health
        assert "components" in health


class TestToolIntegration:
    """Test integration between different MCP tools."""
    
    @pytest.mark.asyncio
    async def test_discover_and_run_integration(self, temp_project_dir):
        """Test integration between discover and run tools."""
        os.chdir(temp_project_dir)
        
        # First discover tests
        discover_result = await discover_tests(
            test_target=str(temp_project_dir),
            test_filter={}
        )
        
        discovered_tests = discover_result["tests"]
        assert len(discovered_tests) > 0
        
        # Then run the discovered tests
        run_result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={},
            parallel=False
        )
        
        executed_tests = run_result["total_tests"]
        
        # Should have executed at least some of the discovered tests
        assert executed_tests > 0
    
    @pytest.mark.asyncio
    async def test_run_and_analyze_integration(self, temp_project_dir):
        """Test integration between run and analyze tools."""
        os.chdir(temp_project_dir)
        
        # Run tests
        run_result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={}
        )
        
        # Analyze failures
        failure_result = await analyze_test_failures(
            test_target=str(temp_project_dir),
            include_suggestions=True
        )
        
        # Analyze performance
        perf_result = await profile_test_performance(
            test_target=str(temp_project_dir)
        )
        
        # All should complete successfully
        assert "session_id" in run_result
        assert "failure_analysis" in failure_result
        assert "performance_report" in perf_result
    
    @pytest.mark.asyncio
    async def test_cache_integration(self, temp_project_dir):
        """Test cache integration across multiple tool calls."""
        os.chdir(temp_project_dir)
        
        # Get initial cache stats
        initial_stats = await get_cache_statistics()
        initial_cached = initial_stats["cache_stats"]["total_cached_tests"]
        
        # Run tests (should populate cache)
        await run_tests(
            test_target=str(temp_project_dir),
            test_filter={}
        )
        
        # Get cache stats after run
        after_stats = await get_cache_statistics()
        after_cached = after_stats["cache_stats"]["total_cached_tests"]
        
        # Should have cached some tests
        assert after_cached >= initial_cached
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self, temp_project_dir):
        """Test error handling across MCP tools."""
        os.chdir(temp_project_dir)
        
        # Test with invalid test target
        with pytest.raises(Exception):
            await discover_tests(
                test_target="/nonexistent/path",
                test_filter={}
            )
        
        # Test with invalid session ID
        try:
            result = await stop_watch_mode(session_id="invalid_session_id")
            # Should handle gracefully, not crash
            assert "error" in result or "success" in result
        except Exception as e:
            # Should be a reasonable error message
            assert "not found" in str(e).lower() or "invalid" in str(e).lower()


class TestToolParameterValidation:
    """Test parameter validation for MCP tools."""
    
    @pytest.mark.asyncio
    async def test_discover_tests_parameter_validation(self, temp_project_dir):
        """Test parameter validation for discover_tests."""
        os.chdir(temp_project_dir)
        
        # Test with minimal parameters
        result = await discover_tests(test_target=str(temp_project_dir))
        assert "tests" in result
        
        # Test with all parameters
        result = await discover_tests(
            test_target=str(temp_project_dir),
            test_filter={
                "patterns": ["*.py"],
                "tags": ["unit"],
                "exclude_tags": ["slow"]
            },
            include_metadata=True,
            max_depth=5
        )
        assert "tests" in result
        assert "statistics" in result
    
    @pytest.mark.asyncio
    async def test_run_tests_parameter_validation(self, temp_project_dir):
        """Test parameter validation for run_tests."""
        os.chdir(temp_project_dir)
        
        # Test with minimal parameters
        result = await run_tests(test_target=str(temp_project_dir))
        assert "total_tests" in result
        
        # Test with comprehensive parameters
        result = await run_tests(
            test_target=str(temp_project_dir),
            test_filter={"patterns": ["*.py"]},
            parallel=True,
            max_workers=2,
            timeout=60,
            coverage=True,
            profile_performance=False,
            output_format="json",
            verbose=False
        )
        assert "total_tests" in result


class TestAsyncBehavior:
    """Test asynchronous behavior of MCP tools."""
    
    @pytest.mark.asyncio
    async def test_concurrent_tool_execution(self, temp_project_dir):
        """Test concurrent execution of multiple tools."""
        os.chdir(temp_project_dir)
        
        # Run multiple tools concurrently
        tasks = [
            discover_tests(test_target=str(temp_project_dir)),
            get_cache_statistics(),
            get_server_configuration(),
            get_server_status()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All should complete successfully
        assert len(results) == 4
        
        # Check that none raised exceptions
        for result in results:
            assert not isinstance(result, Exception)
        
        # Check basic structure of results
        discover_result, cache_result, config_result, status_result = results
        assert "tests" in discover_result
        assert "cache_stats" in cache_result
        assert "configuration" in config_result
        assert "server_info" in status_result