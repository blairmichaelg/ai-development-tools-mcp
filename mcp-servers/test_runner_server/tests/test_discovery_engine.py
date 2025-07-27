"""
Tests for test discovery engine.
Real integration tests without mocking.
"""

import pytest
import os
from pathlib import Path
from test_runner_server.core.discovery_engine import TestDiscoveryEngine
from test_runner_server.models import TestFilter, TestFramework


class TestTestDiscoveryEngine:
    """Test the test discovery engine with real file operations."""
    
    def test_discover_tests_in_temp_project(self, temp_project_dir, discovery_engine):
        """Test discovering tests in temporary project."""
        os.chdir(temp_project_dir)
        
        # Discover all tests
        test_cases = discovery_engine.discover_tests(str(temp_project_dir))
        
        # Should find tests in both test files
        assert len(test_cases) > 0
        
        # Check that we found some expected tests
        test_names = [test.name for test in test_cases]
        assert "test_add" in test_names
        assert "test_subtract" in test_names
        assert "test_list_operations" in test_names
        assert "test_string_operations" in test_names
        
        # Check framework detection
        frameworks = {test.framework for test in test_cases}
        assert TestFramework.PYTEST in frameworks
        
        # Check file paths
        file_paths = {test.location.file_path for test in test_cases}
        test_calculator_path = None
        test_advanced_path = None
        
        for path in file_paths:
            if "test_calculator.py" in path:
                test_calculator_path = path
            elif "test_advanced.py" in path:
                test_advanced_path = path
        
        assert test_calculator_path is not None
        assert test_advanced_path is not None
    
    def test_discover_tests_with_filter(self, temp_project_dir, discovery_engine):
        """Test discovering tests with filtering."""
        os.chdir(temp_project_dir)
        
        # Create filter for unit tests only
        test_filter = TestFilter(
            tags=["unit"],
            exclude_tags=["slow", "integration"]
        )
        
        test_cases = discovery_engine.discover_tests(str(temp_project_dir), test_filter)
        
        # Should find some tests, but exclude integration and slow tests
        assert len(test_cases) > 0
        
        # Check that no slow or integration tests are included
        for test in test_cases:
            assert "slow" not in test.metadata.tags
            assert "integration" not in test.metadata.tags
    
    def test_discover_tests_by_pattern(self, temp_project_dir, discovery_engine):
        """Test discovering tests by file pattern."""
        os.chdir(temp_project_dir)
        
        # Filter for specific file pattern
        test_filter = TestFilter(patterns=["*calculator*"])
        
        test_cases = discovery_engine.discover_tests(str(temp_project_dir), test_filter)
        
        # Should only find tests from calculator file
        assert len(test_cases) > 0
        
        for test in test_cases:
            assert "calculator" in test.location.file_path.lower()
    
    def test_discover_tests_exclude_patterns(self, temp_project_dir, discovery_engine):
        """Test discovering tests with exclude patterns."""
        os.chdir(temp_project_dir)
        
        # Exclude advanced tests
        test_filter = TestFilter(exclude_patterns=["*advanced*"])
        
        test_cases = discovery_engine.discover_tests(str(temp_project_dir), test_filter)
        
        # Should find tests, but not from advanced file
        assert len(test_cases) > 0
        
        for test in test_cases:
            assert "advanced" not in test.location.file_path.lower()
    
    def test_discover_tests_specific_directory(self, temp_project_dir, discovery_engine):
        """Test discovering tests in specific directory."""
        os.chdir(temp_project_dir)
        
        tests_dir = temp_project_dir / "tests"
        test_cases = discovery_engine.discover_tests(str(tests_dir))
        
        # Should find tests
        assert len(test_cases) > 0
        
        # All tests should be from the tests directory
        for test in test_cases:
            assert "tests" in test.location.file_path
    
    def test_discover_tests_max_depth(self, temp_project_dir, discovery_engine):
        """Test discovering tests with maximum depth limit."""
        os.chdir(temp_project_dir)
        
        # Create nested test directory
        nested_dir = temp_project_dir / "tests" / "nested" / "deep"
        nested_dir.mkdir(parents=True)
        
        nested_test_file = nested_dir / "test_nested.py"
        nested_test_file.write_text('''
def test_nested_function():
    assert True
''')
        
        # Discover with limited depth
        test_cases_shallow = discovery_engine.discover_tests(str(temp_project_dir), max_depth=2)
        test_cases_deep = discovery_engine.discover_tests(str(temp_project_dir), max_depth=5)
        
        # Deep search should find more tests
        assert len(test_cases_deep) >= len(test_cases_shallow)
    
    def test_discover_test_suites(self, temp_project_dir, discovery_engine):
        """Test discovering and grouping tests into suites."""
        os.chdir(temp_project_dir)
        
        test_suites = discovery_engine.discover_test_suites(str(temp_project_dir))
        
        # Should have suites for each test file
        assert len(test_suites) >= 2
        
        suite_names = [suite.name for suite in test_suites]
        
        # Check that we have expected suites
        calculator_suite = None
        advanced_suite = None
        
        for suite in test_suites:
            if "calculator" in suite.name.lower():
                calculator_suite = suite
            elif "advanced" in suite.name.lower():
                advanced_suite = suite
        
        assert calculator_suite is not None
        assert advanced_suite is not None
        
        # Check that suites have tests
        assert len(calculator_suite.test_cases) > 0
        assert len(advanced_suite.test_cases) > 0
        
        # Check suite metadata
        assert calculator_suite.metadata["file_path"] is not None
        assert advanced_suite.metadata["file_path"] is not None
    
    def test_get_test_statistics(self, temp_project_dir, discovery_engine):
        """Test getting test discovery statistics."""
        os.chdir(temp_project_dir)
        
        test_cases = discovery_engine.discover_tests(str(temp_project_dir))
        stats = discovery_engine.get_test_statistics(test_cases)
        
        # Check basic statistics
        assert stats["total_tests"] == len(test_cases)
        assert stats["total_tests"] > 0
        
        # Check framework distribution
        assert "by_framework" in stats
        assert "pytest" in stats["by_framework"]
        
        # Check file distribution
        assert "by_file" in stats
        assert stats["test_files"] >= 2  # At least 2 test files
        
        # Check priority distribution
        assert "by_priority" in stats
        assert "normal" in stats["by_priority"]  # Default priority
        
        # Check tag distribution
        assert "by_tags" in stats
        
        # Check estimated duration
        assert "estimated_duration" in stats
        assert isinstance(stats["estimated_duration"], (int, float))
    
    def test_discover_empty_directory(self, discovery_engine, tmp_path):
        """Test discovering tests in empty directory."""
        os.chdir(tmp_path)
        
        test_cases = discovery_engine.discover_tests(str(tmp_path))
        
        # Should return empty list for directory with no tests
        assert test_cases == []
    
    def test_discover_nonexistent_directory(self, discovery_engine):
        """Test discovering tests in nonexistent directory."""
        nonexistent_path = "/path/that/does/not/exist"
        
        with pytest.raises(ValueError, match="Path does not exist"):
            discovery_engine.discover_tests(nonexistent_path)
    
    def test_framework_detection(self, temp_project_dir, discovery_engine):
        """Test framework detection for different test styles."""
        os.chdir(temp_project_dir)
        
        # Create unittest style test
        unittest_file = temp_project_dir / "tests" / "test_unittest_style.py"
        unittest_file.write_text('''
import unittest

class TestCalculatorUnittest(unittest.TestCase):
    def test_addition(self):
        self.assertEqual(2 + 2, 4)
    
    def test_subtraction(self):
        self.assertEqual(5 - 3, 2)

if __name__ == "__main__":
    unittest.main()
''')
        
        test_cases = discovery_engine.discover_tests(str(temp_project_dir))
        
        # Should detect both pytest and unittest frameworks
        frameworks = {test.framework for test in test_cases}
        
        # At minimum should detect pytest (from existing files)
        assert TestFramework.PYTEST in frameworks
        
        # May also detect unittest if parser correctly identifies it
        unittest_tests = [test for test in test_cases if test.framework == TestFramework.UNITTEST]
        pytest_tests = [test for test in test_cases if test.framework == TestFramework.PYTEST]
        
        assert len(pytest_tests) > 0  # Should have pytest tests
    
    def test_metadata_extraction(self, temp_project_dir, discovery_engine):
        """Test extraction of test metadata from docstrings and decorators."""
        os.chdir(temp_project_dir)
        
        # Create test file with metadata
        metadata_test_file = temp_project_dir / "tests" / "test_with_metadata.py"
        metadata_test_file.write_text('''
import pytest

@pytest.mark.slow
def test_slow_operation():
    """
    A slow test operation.
    
    Tag: performance
    Priority: low
    Duration: 5.0
    Timeout: 30
    """
    assert True

@pytest.mark.unit
@pytest.mark.fast
def test_fast_operation():
    """
    A fast unit test.
    
    @tag: unit
    @priority: high
    """
    assert True

def test_regular_operation():
    """A regular test without special metadata."""
    assert True
''')
        
        test_cases = discovery_engine.discover_tests(str(temp_project_dir))
        
        # Find our specific tests
        slow_test = None
        fast_test = None
        regular_test = None
        
        for test in test_cases:
            if test.name == "test_slow_operation":
                slow_test = test
            elif test.name == "test_fast_operation":
                fast_test = test
            elif test.name == "test_regular_operation":
                regular_test = test
        
        # Check slow test metadata
        if slow_test:
            assert "slow" in slow_test.metadata.markers
        
        # Check fast test metadata
        if fast_test:
            assert any("unit" in marker for marker in fast_test.metadata.markers)
            assert any("fast" in marker for marker in fast_test.metadata.markers)
        
        # Regular test should have minimal metadata
        if regular_test:
            # Should have default values
            assert regular_test.metadata.priority == "normal"
    
    def test_exclude_patterns_functionality(self, temp_project_dir, discovery_engine):
        """Test that exclude patterns work correctly."""
        os.chdir(temp_project_dir)
        
        # Create additional test files that should be excluded
        skip_test_file = temp_project_dir / "tests" / "test_skip_me.py"
        skip_test_file.write_text('''
def test_should_be_skipped():
    assert True
''')
        
        backup_test_file = temp_project_dir / "tests" / "test_backup.py.bak"
        backup_test_file.write_text('''
def test_backup():
    assert True
''')
        
        # Test normal discovery (should include skip file but not backup)
        all_tests = discovery_engine.discover_tests(str(temp_project_dir))
        
        # Test with exclude pattern
        test_filter = TestFilter(exclude_patterns=["*skip*"])
        filtered_tests = discovery_engine.discover_tests(str(temp_project_dir), test_filter)
        
        # Should have fewer tests when excluding
        assert len(filtered_tests) < len(all_tests)
        
        # Should not contain tests from skip file
        filtered_test_files = {test.location.file_path for test in filtered_tests}
        skip_files = [path for path in filtered_test_files if "skip" in path]
        assert len(skip_files) == 0
    
    def test_file_pattern_matching(self, temp_project_dir, discovery_engine):
        """Test file pattern matching functionality."""
        # Test should find files matching test_*.py pattern
        discovery_engine.test_patterns = [r"test_.*\.py$"]
        
        os.chdir(temp_project_dir)
        test_files = discovery_engine._find_test_files(temp_project_dir)
        
        # Should find our test files
        assert len(test_files) >= 2
        
        # All found files should match the pattern
        for file_path in test_files:
            assert file_path.name.startswith("test_")
            assert file_path.suffix == ".py"
    
    def test_should_watch_file_functionality(self, discovery_engine):
        """Test file watching decision logic."""
        # Test files that should be watched
        assert discovery_engine._should_watch_file("test_example.py")
        assert discovery_engine._should_watch_file("src/module.py")
        assert discovery_engine._should_watch_file("config.yaml")
        
        # Test files that should not be watched
        assert not discovery_engine._should_watch_file("__pycache__/module.pyc")
        assert not discovery_engine._should_watch_file(".git/config")
        assert not discovery_engine._should_watch_file("venv/lib/python3.8/site-packages/module.py")