"""
Tests for cache manager functionality.
"""

import pytest
import os
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from test_runner_server.core.cache_manager import CacheManager
from test_runner_server.models import (
    TestCase, TestLocation, TestMetadata, TestFramework, TestStatus,
    TestExecutionResult, CoverageData
)


class TestCacheManager:
    """Test cache manager functionality with real file operations."""
    
    def test_init_cache_manager(self, temp_project_dir):
        """Test initializing cache manager."""
        os.chdir(temp_project_dir)
        
        cache_dir = temp_project_dir / ".test_cache"
        cache_manager = CacheManager(str(cache_dir))
        
        # Cache directory should be created
        assert cache_dir.exists()
        assert cache_manager.cache_dir == cache_dir
        
        # Cache files should be defined
        assert cache_manager.test_results_cache.name == "test_results.json"
        assert cache_manager.file_hashes_cache.name == "file_hashes.json"
        assert cache_manager.coverage_cache.name == "coverage_data.json"
        assert cache_manager.metadata_cache.name == "cache_metadata.json"
    
    def test_file_hash_calculation(self, cache_manager, temp_project_dir):
        """Test file hash calculation."""
        # Create test file
        test_file = temp_project_dir / "test_file.py"
        test_file.write_text("def test_function(): pass")
        
        # Calculate hash
        hash1 = cache_manager.get_file_hash(str(test_file))
        assert hash1
        assert len(hash1) == 64  # SHA256 hex digest length
        
        # Hash should be consistent
        hash2 = cache_manager.get_file_hash(str(test_file))
        assert hash1 == hash2
        
        # Different content should give different hash
        test_file.write_text("def test_different_function(): pass")
        hash3 = cache_manager.get_file_hash(str(test_file))
        assert hash3 != hash1
    
    def test_file_change_detection(self, cache_manager, temp_project_dir):
        """Test file change detection."""
        # Create test file
        test_file = temp_project_dir / "test_change.py"
        test_file.write_text("def test_original(): pass")
        
        # Initially, file should be considered changed (no cached hash)
        assert cache_manager.has_file_changed(str(test_file))
        
        # Update cached hash
        cache_manager.update_file_hash(str(test_file))
        
        # Now file should not be considered changed
        assert not cache_manager.has_file_changed(str(test_file))
        
        # Modify file
        test_file.write_text("def test_modified(): pass")
        
        # Should detect change
        assert cache_manager.has_file_changed(str(test_file))
    
    def test_get_changed_files(self, cache_manager, temp_project_dir):
        """Test getting list of changed files."""
        # Create multiple test files
        files = []
        for i in range(3):
            file_path = temp_project_dir / f"test_file_{i}.py"
            file_path.write_text(f"def test_{i}(): pass")
            files.append(str(file_path))
        
        # All files should be changed initially
        changed_files = cache_manager.get_changed_files(files)
        assert len(changed_files) == 3
        assert set(changed_files) == set(files)
        
        # Update hashes for all files
        for file_path in files:
            cache_manager.update_file_hash(file_path)
        
        # No files should be changed now
        changed_files = cache_manager.get_changed_files(files)
        assert len(changed_files) == 0
        
        # Modify one file
        Path(files[1]).write_text("def test_modified(): pass")
        
        # Only one file should be changed
        changed_files = cache_manager.get_changed_files(files)
        assert len(changed_files) == 1
        assert changed_files == {files[1]}
    
    def test_cache_test_result(self, cache_manager, sample_test_case, temp_project_dir):
        """Test caching test results."""
        # Simulate test execution
        sample_test_case.status = TestStatus.PASSED
        sample_test_case.duration = 0.05
        sample_test_case.location.file_path = str(temp_project_dir / "test_sample.py")
        
        # Create the test file so hash calculation works
        test_file = Path(sample_test_case.location.file_path)
        test_file.write_text("def test_example(): pass")
        
        # Cache the result
        cache_manager.cache_test_result(sample_test_case)
        
        # Should be in cache
        assert sample_test_case.id in cache_manager._test_results
        cached_result = cache_manager._test_results[sample_test_case.id]
        
        assert cached_result["status"] == "passed"
        assert cached_result["duration"] == 0.05
        assert "cached_at" in cached_result
        assert "file_hash" in cached_result
    
    def test_get_cached_test_result(self, cache_manager, sample_test_case, temp_project_dir):
        """Test retrieving cached test results."""
        # Create test file
        test_file = temp_project_dir / "test_cached.py"
        test_file.write_text("def test_cached(): pass")
        sample_test_case.location.file_path = str(test_file)
        
        # No cached result initially
        cached_result = cache_manager.get_cached_test_result(sample_test_case)
        assert cached_result is None
        
        # Cache a result
        sample_test_case.status = TestStatus.PASSED
        sample_test_case.duration = 0.1
        cache_manager.cache_test_result(sample_test_case)
        
        # Should get cached result
        cached_result = cache_manager.get_cached_test_result(sample_test_case)
        assert cached_result is not None
        assert cached_result["status"] == "passed"
        assert cached_result["duration"] == 0.1
        
        # Modify file - cache should be invalid
        test_file.write_text("def test_cached_modified(): pass")
        cached_result = cache_manager.get_cached_test_result(sample_test_case)
        assert cached_result is None
    
    def test_cache_validity_by_age(self, cache_manager, sample_test_case, temp_project_dir):
        """Test cache validity based on age."""
        # Create test file
        test_file = temp_project_dir / "test_age.py"
        test_file.write_text("def test_age(): pass")
        sample_test_case.location.file_path = str(test_file)
        
        # Cache a result
        sample_test_case.status = TestStatus.PASSED
        cache_manager.cache_test_result(sample_test_case)
        
        # Should be valid immediately
        cached_result = cache_manager.get_cached_test_result(sample_test_case)
        assert cached_result is not None
        
        # Manually set old timestamp to test expiration
        test_id = sample_test_case.id
        old_time = (datetime.now() - timedelta(hours=25)).isoformat()
        cache_manager._test_results[test_id]["cached_at"] = old_time
        
        # Should be invalid due to age
        cached_result = cache_manager.get_cached_test_result(sample_test_case)
        assert cached_result is None
    
    def test_get_tests_to_run_incremental(self, cache_manager, temp_project_dir):
        """Test incremental test selection."""
        # Create test cases
        test_cases = []
        for i in range(3):
            test_file = temp_project_dir / f"test_{i}.py"
            test_file.write_text(f"def test_{i}(): pass")
            
            test_case = TestCase(
                id=f"test_{i}",
                name=f"test_{i}",
                location=TestLocation(file_path=str(test_file)),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_cases.append(test_case)
        
        # All tests should run initially (no cache)
        tests_to_run = cache_manager.get_tests_to_run(test_cases, run_all=False)
        assert len(tests_to_run) == 3
        
        # Cache successful results for first two tests
        test_cases[0].status = TestStatus.PASSED
        test_cases[1].status = TestStatus.PASSED
        cache_manager.cache_test_result(test_cases[0])
        cache_manager.cache_test_result(test_cases[1])
        
        # Only uncached test should run
        tests_to_run = cache_manager.get_tests_to_run(test_cases, run_all=False)
        assert len(tests_to_run) == 1
        assert tests_to_run[0].id == "test_2"
        
        # Force run all should return all tests
        tests_to_run = cache_manager.get_tests_to_run(test_cases, run_all=True)
        assert len(tests_to_run) == 3
    
    def test_failed_tests_always_run(self, cache_manager, temp_project_dir):
        """Test that failed tests always run even if cached."""
        # Create test case
        test_file = temp_project_dir / "test_failed.py"
        test_file.write_text("def test_failed(): pass")
        
        test_case = TestCase(
            id="test_failed",
            name="test_failed",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Cache failed result
        test_case.status = TestStatus.FAILED
        test_case.error_message = "Test failed"
        cache_manager.cache_test_result(test_case)
        
        # Failed test should still run
        tests_to_run = cache_manager.get_tests_to_run([test_case], run_all=False)
        assert len(tests_to_run) == 1
        assert tests_to_run[0].id == "test_failed"
    
    def test_cache_execution_result(self, cache_manager, temp_project_dir):
        """Test caching complete execution results."""
        # Create test execution result
        result = TestExecutionResult(
            session_id="test_session_123",
            start_time=datetime.now()
        )
        
        # Add coverage data
        result.overall_coverage = CoverageData(
            covered_lines=80,
            total_lines=100,
            coverage_percentage=80.0
        )
        
        result.file_coverage = {
            "test_file.py": CoverageData(
                covered_lines=40,
                total_lines=50,
                coverage_percentage=80.0
            )
        }
        
        # Cache the result
        cache_manager.cache_execution_result(result)
        
        # Coverage should be cached
        assert result.session_id in cache_manager._coverage_data
        coverage_entry = cache_manager._coverage_data[result.session_id]
        assert coverage_entry["coverage"]["coverage_percentage"] == 80.0
        assert "test_file.py" in coverage_entry["file_coverage"]
    
    def test_get_recent_results(self, cache_manager, temp_project_dir):
        """Test getting recent test results."""
        # Cache several test results
        for i in range(5):
            test_file = temp_project_dir / f"test_recent_{i}.py"
            test_file.write_text(f"def test_{i}(): pass")
            
            test_case = TestCase(
                id=f"test_recent_{i}",
                name=f"test_recent_{i}",
                location=TestLocation(file_path=str(test_file)),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_case.status = TestStatus.PASSED
            
            cache_manager.cache_test_result(test_case)
            time.sleep(0.01)  # Small delay to ensure different timestamps
        
        # Get recent results
        recent_results = cache_manager.get_recent_results(limit=3)
        
        assert len(recent_results) <= 3
        assert len(recent_results) > 0
        
        # Should be sorted by recency (most recent first)
        for result in recent_results:
            assert "test_id" in result
            assert "cached_at" in result
            assert "status" in result
    
    def test_clear_cache(self, cache_manager, temp_project_dir):
        """Test clearing cache."""
        # Add some cache data
        test_file = temp_project_dir / "test_clear.py"
        test_file.write_text("def test_clear(): pass")
        
        test_case = TestCase(
            id="test_clear",
            name="test_clear",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case.status = TestStatus.PASSED
        cache_manager.cache_test_result(test_case)
        
        # Should have cached data
        assert len(cache_manager._test_results) > 0
        
        # Clear all cache
        cache_manager.clear_cache()
        
        # Should be empty
        assert len(cache_manager._test_results) == 0
        assert len(cache_manager._file_hashes) == 0
        assert len(cache_manager._coverage_data) == 0
    
    def test_clear_cache_by_age(self, cache_manager, temp_project_dir):
        """Test clearing cache by age."""
        # Add test result with old timestamp
        test_file = temp_project_dir / "test_old.py"
        test_file.write_text("def test_old(): pass")
        
        test_case = TestCase(
            id="test_old",
            name="test_old",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case.status = TestStatus.PASSED
        cache_manager.cache_test_result(test_case)
        
        # Manually set old timestamp
        old_time = (datetime.now() - timedelta(hours=25)).isoformat()
        cache_manager._test_results["test_old"]["cached_at"] = old_time
        
        # Add recent test result
        test_case2 = TestCase(
            id="test_recent",
            name="test_recent",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case2.status = TestStatus.PASSED
        cache_manager.cache_test_result(test_case2)
        
        # Should have 2 results
        assert len(cache_manager._test_results) == 2
        
        # Clear old cache (older than 24 hours)
        cache_manager.clear_cache(older_than_hours=24)
        
        # Should only have recent result
        assert len(cache_manager._test_results) == 1
        assert "test_recent" in cache_manager._test_results
        assert "test_old" not in cache_manager._test_results
    
    def test_get_cache_statistics(self, cache_manager, temp_project_dir):
        """Test getting cache statistics."""
        # Add some cached data
        test_file = temp_project_dir / "test_stats.py"
        test_file.write_text("def test_stats(): pass")
        
        test_case = TestCase(
            id="test_stats",
            name="test_stats",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case.status = TestStatus.PASSED
        cache_manager.cache_test_result(test_case)
        
        # Get statistics
        stats = cache_manager.get_cache_statistics()
        
        # Check required fields
        assert "total_cached_tests" in stats
        assert "valid_cached_tests" in stats
        assert "total_tracked_files" in stats
        assert "cache_hit_rate" in stats
        assert "cache_size_mb" in stats
        assert "last_updated" in stats
        assert "cache_version" in stats
        
        # Check values make sense
        assert stats["total_cached_tests"] >= 1
        assert stats["valid_cached_tests"] >= 0
        assert stats["cache_hit_rate"] >= 0
        assert stats["cache_hit_rate"] <= 100
        assert stats["cache_size_mb"] >= 0
    
    def test_cache_persistence(self, temp_project_dir):
        """Test that cache persists across manager instances."""
        cache_dir = temp_project_dir / ".test_cache_persist"
        
        # Create first cache manager and add data
        cache_manager1 = CacheManager(str(cache_dir))
        
        test_file = temp_project_dir / "test_persist.py"
        test_file.write_text("def test_persist(): pass")
        
        test_case = TestCase(
            id="test_persist",
            name="test_persist",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case.status = TestStatus.PASSED
        cache_manager1.cache_test_result(test_case)
        
        # Save cache
        cache_manager1.save_caches()
        
        # Create second cache manager
        cache_manager2 = CacheManager(str(cache_dir))
        
        # Should load existing cache data
        assert "test_persist" in cache_manager2._test_results
        cached_result = cache_manager2._test_results["test_persist"]
        assert cached_result["status"] == "passed"
    
    def test_apply_cached_results(self, cache_manager, temp_project_dir):
        """Test applying cached results to test cases."""
        # Create test cases
        test_cases = []
        for i in range(2):
            test_file = temp_project_dir / f"test_apply_{i}.py"
            test_file.write_text(f"def test_{i}(): pass")
            
            test_case = TestCase(
                id=f"test_apply_{i}",
                name=f"test_apply_{i}",
                location=TestLocation(file_path=str(test_file)),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_cases.append(test_case)
        
        # Cache result for first test
        test_cases[0].status = TestStatus.PASSED
        test_cases[0].duration = 0.123
        cache_manager.cache_test_result(test_cases[0])
        
        # Reset test case status
        test_cases[0].status = TestStatus.PENDING
        test_cases[0].duration = None
        
        # Apply cached results
        updated_test_cases = cache_manager.apply_cached_results(test_cases)
        
        # First test should have cached results applied
        assert updated_test_cases[0].status == TestStatus.PASSED
        assert updated_test_cases[0].duration == 0.123
        assert updated_test_cases[0].start_time is not None
        assert updated_test_cases[0].end_time is not None
        
        # Second test should remain unchanged
        assert updated_test_cases[1].status == TestStatus.PENDING
        assert updated_test_cases[1].duration is None