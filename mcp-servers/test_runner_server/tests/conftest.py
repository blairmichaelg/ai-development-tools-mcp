"""
Pytest configuration and fixtures for test runner server tests.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any
import os
import sys

# Add the parent directory to sys.path so we can import the server modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from test_runner_server.core import (
    TestExecutionEngine, TestDiscoveryEngine, CoverageAnalyzer,
    PerformanceProfiler, FailureAnalyzer, WatchManager,
    CacheManager, ConfigManager
)
from test_runner_server.models import (
    TestCase, TestLocation, TestMetadata, TestFramework,
    TestExecutionConfig, TestFilter
)


@pytest.fixture
def temp_project_dir():
    """Create a temporary project directory with test files."""
    temp_dir = tempfile.mkdtemp(prefix="test_runner_")
    project_path = Path(temp_dir)
    
    # Create project structure
    (project_path / "src").mkdir()
    (project_path / "tests").mkdir()
    
    # Create sample source files
    (project_path / "src" / "__init__.py").write_text("")
    (project_path / "src" / "calculator.py").write_text('''
def add(a, b):
    """Add two numbers."""
    return a + b

def subtract(a, b):
    """Subtract two numbers."""
    return a - b

def multiply(a, b):
    """Multiply two numbers."""
    return a * b

def divide(a, b):
    """Divide two numbers."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b

class Calculator:
    """A simple calculator class."""
    
    def __init__(self):
        self.history = []
    
    def calculate(self, operation, a, b):
        """Perform calculation and store in history."""
        if operation == "add":
            result = add(a, b)
        elif operation == "subtract":
            result = subtract(a, b)
        elif operation == "multiply":
            result = multiply(a, b)
        elif operation == "divide":
            result = divide(a, b)
        else:
            raise ValueError(f"Unknown operation: {operation}")
        
        self.history.append(f"{operation}({a}, {b}) = {result}")
        return result
''')
    
    # Create sample test files
    (project_path / "tests" / "__init__.py").write_text("")
    (project_path / "tests" / "test_calculator.py").write_text('''
"""
Tests for calculator module.
"""
import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from calculator import add, subtract, multiply, divide, Calculator


def test_add():
    """Test addition function."""
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
    assert add(0, 0) == 0


def test_subtract():
    """Test subtraction function."""
    assert subtract(5, 3) == 2
    assert subtract(0, 1) == -1
    assert subtract(10, 10) == 0


def test_multiply():
    """Test multiplication function."""
    assert multiply(3, 4) == 12
    assert multiply(-2, 3) == -6
    assert multiply(0, 5) == 0


def test_divide():
    """Test division function."""
    assert divide(10, 2) == 5
    assert divide(7, 2) == 3.5
    
    with pytest.raises(ValueError, match="Cannot divide by zero"):
        divide(5, 0)


class TestCalculator:
    """Test Calculator class."""
    
    def test_init(self):
        """Test calculator initialization."""
        calc = Calculator()
        assert calc.history == []
    
    def test_calculate_add(self):
        """Test calculator add operation."""
        calc = Calculator()
        result = calc.calculate("add", 3, 4)
        assert result == 7
        assert len(calc.history) == 1
        assert "add(3, 4) = 7" in calc.history[0]
    
    def test_calculate_unknown_operation(self):
        """Test calculator with unknown operation."""
        calc = Calculator()
        with pytest.raises(ValueError, match="Unknown operation"):
            calc.calculate("modulo", 5, 3)


@pytest.mark.slow
def test_slow_operation():
    """A slow test for testing performance profiling."""
    import time
    time.sleep(0.1)  # Simulate slow operation
    assert True


def test_failing_test():
    """A test that should fail for failure analysis testing."""
    # This test is designed to fail for testing failure analysis
    assert False, "This test is designed to fail"


@pytest.mark.integration
def test_integration_calculator():
    """Integration test for calculator functionality."""
    calc = Calculator()
    
    # Test multiple operations
    assert calc.calculate("add", 10, 5) == 15
    assert calc.calculate("subtract", 10, 5) == 5
    assert calc.calculate("multiply", 10, 5) == 50
    assert calc.calculate("divide", 10, 5) == 2
    
    # Check history
    assert len(calc.history) == 4
''')
    
    # Create a second test file
    (project_path / "tests" / "test_advanced.py").write_text('''
"""
Advanced tests for additional coverage.
"""
import pytest


def test_list_operations():
    """Test list operations."""
    my_list = [1, 2, 3, 4, 5]
    assert len(my_list) == 5
    assert 3 in my_list
    assert my_list[0] == 1
    assert my_list[-1] == 5


def test_string_operations():
    """Test string operations."""
    text = "Hello World"
    assert text.upper() == "HELLO WORLD"
    assert text.lower() == "hello world"
    assert len(text) == 11
    assert "World" in text


@pytest.mark.unit
def test_dictionary_operations():
    """Test dictionary operations."""
    data = {"name": "John", "age": 30, "city": "New York"}
    assert data["name"] == "John"
    assert len(data) == 3
    assert "age" in data
    assert data.get("country", "USA") == "USA"


def test_with_fixture(temp_project_dir):
    """Test that uses the temp_project_dir fixture."""
    # This test uses the fixture to ensure it works
    assert temp_project_dir.exists()
    assert (temp_project_dir / "src").exists()
    assert (temp_project_dir / "tests").exists()
''')
    
    # Create pytest.ini configuration
    (project_path / "pytest.ini").write_text('''
[tool:pytest]
markers =
    slow: marks tests as slow (deselect with '-m "not slow"')
    integration: marks tests as integration tests
    unit: marks tests as unit tests
    
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

addopts = 
    --tb=short
    --strict-markers
    -v
''')
    
    yield project_path
    
    # Cleanup
    try:
        shutil.rmtree(temp_dir)
    except Exception:
        pass  # Ignore cleanup errors


@pytest.fixture
def sample_test_case():
    """Create a sample test case for testing."""
    location = TestLocation(
        file_path="tests/test_sample.py",
        line_number=10,
        function_name="test_example",
        class_name=None,
        module_name="tests.test_sample"
    )
    
    metadata = TestMetadata(
        tags=["unit", "fast"],
        markers=["pytest.mark.unit"],
        priority="normal",
        estimated_duration=0.1
    )
    
    return TestCase(
        id="tests/test_sample.py::test_example",
        name="test_example",
        location=location,
        metadata=metadata,
        framework=TestFramework.PYTEST
    )


@pytest.fixture
def test_execution_config():
    """Create a test execution configuration."""
    return TestExecutionConfig(
        parallel=True,
        max_workers=2,
        timeout=60,
        coverage_enabled=True,
        profile_performance=True,
        output_formats=["json"],
        verbose=False
    )


@pytest.fixture
def test_filter():
    """Create a test filter."""
    return TestFilter(
        patterns=["test_*.py"],
        tags=["unit"],
        exclude_tags=["slow"],
        max_duration=30.0
    )


@pytest.fixture
def config_manager(temp_project_dir):
    """Create a config manager with temporary directory."""
    os.chdir(temp_project_dir)
    config_path = temp_project_dir / "test_config.yaml"
    config_path.write_text('''
execution:
  max_workers: 2
  timeout: 30
  parallel: true

coverage:
  enabled: true
  minimum_threshold: 80.0

performance:
  enabled: true
  slow_test_threshold: 1.0
''')
    return ConfigManager(str(config_path))


@pytest.fixture
def cache_manager(temp_project_dir):
    """Create a cache manager with temporary directory."""
    cache_dir = temp_project_dir / ".test_cache"
    return CacheManager(str(cache_dir))


@pytest.fixture
def discovery_engine():
    """Create a test discovery engine."""
    return TestDiscoveryEngine()


@pytest.fixture
def execution_engine(test_execution_config):
    """Create a test execution engine."""
    return TestExecutionEngine(test_execution_config)


@pytest.fixture
def performance_profiler():
    """Create a performance profiler."""
    return PerformanceProfiler(enable_detailed_profiling=False)


@pytest.fixture
def failure_analyzer():
    """Create a failure analyzer."""
    return FailureAnalyzer()


@pytest.fixture
def watch_manager():
    """Create a watch manager."""
    return WatchManager()


@pytest.fixture
def coverage_analyzer(temp_project_dir):
    """Create a coverage analyzer."""
    source_paths = [str(temp_project_dir / "src")]
    return CoverageAnalyzer(source_paths)