"""
Tests for data models and type definitions.
"""

import pytest
from datetime import datetime
from test_runner_server.models import (
    TestCase, TestLocation, TestMetadata, TestSuite, TestExecutionResult,
    TestFilter, TestExecutionConfig, CoverageData, PerformanceMetrics,
    TestFramework, TestStatus, AIAnalysisResult, WatchSession
)


class TestTestLocation:
    """Test TestLocation model."""
    
    def test_create_location(self):
        """Test creating a test location."""
        location = TestLocation(
            file_path="tests/test_example.py",
            line_number=10,
            function_name="test_function",
            class_name="TestClass",
            module_name="tests.test_example"
        )
        
        assert location.file_path == "tests/test_example.py"
        assert location.line_number == 10
        assert location.function_name == "test_function"
        assert location.class_name == "TestClass"
        assert location.module_name == "tests.test_example"
    
    def test_location_with_optional_fields(self):
        """Test creating location with only required fields."""
        location = TestLocation(file_path="tests/test_simple.py")
        
        assert location.file_path == "tests/test_simple.py"
        assert location.line_number is None
        assert location.function_name is None
        assert location.class_name is None
        assert location.module_name is None


class TestTestMetadata:
    """Test TestMetadata model."""
    
    def test_create_metadata(self):
        """Test creating test metadata."""
        metadata = TestMetadata(
            tags=["unit", "fast"],
            markers=["pytest.mark.unit"],
            priority="high",
            estimated_duration=2.5,
            dependencies=["test_setup"],
            timeout=30.0,
            retry_count=1,
            max_retries=3
        )
        
        assert metadata.tags == ["unit", "fast"]
        assert metadata.markers == ["pytest.mark.unit"]
        assert metadata.priority == "high"
        assert metadata.estimated_duration == 2.5
        assert metadata.dependencies == ["test_setup"]
        assert metadata.timeout == 30.0
        assert metadata.retry_count == 1
        assert metadata.max_retries == 3
    
    def test_default_metadata(self):
        """Test metadata with default values."""
        metadata = TestMetadata()
        
        assert metadata.tags == []
        assert metadata.markers == []
        assert metadata.priority == "normal"
        assert metadata.estimated_duration is None
        assert metadata.dependencies == []
        assert metadata.timeout is None
        assert metadata.retry_count == 0
        assert metadata.max_retries == 2


class TestTestCase:
    """Test TestCase model."""
    
    def test_create_test_case(self, sample_test_case):
        """Test creating a test case."""
        assert sample_test_case.id == "tests/test_sample.py::test_example"
        assert sample_test_case.name == "test_example"
        assert sample_test_case.framework == TestFramework.PYTEST
        assert sample_test_case.status == TestStatus.PENDING
        assert sample_test_case.start_time is None
        assert sample_test_case.end_time is None
        assert sample_test_case.duration is None
    
    def test_test_case_to_dict(self, sample_test_case):
        """Test converting test case to dictionary."""
        data = sample_test_case.to_dict()
        
        assert data["id"] == "tests/test_sample.py::test_example"
        assert data["name"] == "test_example"
        assert data["framework"] == "pytest"
        assert data["status"] == "pending"
        assert "location" in data
        assert "metadata" in data
        
        # Check location data
        location_data = data["location"]
        assert location_data["file_path"] == "tests/test_sample.py"
        assert location_data["function_name"] == "test_example"
        
        # Check metadata data
        metadata_data = data["metadata"]
        assert metadata_data["tags"] == ["unit", "fast"]
        assert metadata_data["priority"] == "normal"
    
    def test_test_case_with_results(self, sample_test_case):
        """Test test case with execution results."""
        # Simulate test execution
        sample_test_case.status = TestStatus.PASSED
        sample_test_case.start_time = datetime.now()
        sample_test_case.end_time = datetime.now()
        sample_test_case.duration = 0.05
        sample_test_case.stdout = "Test output"
        sample_test_case.stderr = ""
        
        assert sample_test_case.status == TestStatus.PASSED
        assert sample_test_case.duration == 0.05
        assert sample_test_case.stdout == "Test output"
        assert sample_test_case.stderr == ""


class TestTestSuite:
    """Test TestSuite model."""
    
    def test_create_test_suite(self):
        """Test creating a test suite."""
        suite = TestSuite(name="test_calculator.py")
        
        assert suite.name == "test_calculator.py"
        assert suite.test_cases == []
        assert suite.setup_fixtures == []
        assert suite.teardown_fixtures == []
        assert suite.metadata == {}
    
    def test_suite_properties(self, sample_test_case):
        """Test test suite properties."""
        suite = TestSuite(name="test_suite")
        
        # Add test cases with different statuses
        test1 = sample_test_case
        test1.status = TestStatus.PASSED
        
        test2 = TestCase(
            id="test2", name="test2",
            location=TestLocation(file_path="test.py"),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test2.status = TestStatus.FAILED
        
        test3 = TestCase(
            id="test3", name="test3",
            location=TestLocation(file_path="test.py"),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test3.status = TestStatus.PASSED
        
        suite.test_cases = [test1, test2, test3]
        
        assert suite.total_tests == 3
        assert suite.passed_tests == 2
        assert suite.failed_tests == 1
        assert suite.success_rate == pytest.approx(66.67, rel=1e-2)
    
    def test_empty_suite_properties(self):
        """Test properties of empty test suite."""
        suite = TestSuite(name="empty_suite")
        
        assert suite.total_tests == 0
        assert suite.passed_tests == 0
        assert suite.failed_tests == 0
        assert suite.success_rate == 0.0


class TestCoverageData:
    """Test CoverageData model."""
    
    def test_create_coverage_data(self):
        """Test creating coverage data."""
        coverage = CoverageData(
            covered_lines=80,
            total_lines=100,
            coverage_percentage=80.0,
            missing_lines=[5, 10, 15],
            excluded_lines=[1, 2],
            branch_coverage=75.0,
            function_coverage=90.0
        )
        
        assert coverage.covered_lines == 80
        assert coverage.total_lines == 100
        assert coverage.coverage_percentage == 80.0
        assert coverage.missing_lines == [5, 10, 15]
        assert coverage.excluded_lines == [1, 2]
        assert coverage.branch_coverage == 75.0
        assert coverage.function_coverage == 90.0
    
    def test_coverage_to_dict(self):
        """Test converting coverage data to dictionary."""
        coverage = CoverageData(
            covered_lines=50,
            total_lines=75,
            coverage_percentage=66.67
        )
        
        data = coverage.to_dict()
        
        assert data["covered_lines"] == 50
        assert data["total_lines"] == 75
        assert data["coverage_percentage"] == 66.67
        assert data["missing_lines"] == []
        assert data["excluded_lines"] == []
        assert data["branch_coverage"] is None
        assert data["function_coverage"] is None


class TestPerformanceMetrics:
    """Test PerformanceMetrics model."""
    
    def test_create_performance_metrics(self):
        """Test creating performance metrics."""
        metrics = PerformanceMetrics(
            execution_time=2.5,
            memory_usage_mb=150.5,
            cpu_usage_percent=45.0,
            peak_memory_mb=200.0,
            memory_allocations=1000,
            gc_collections=5
        )
        
        assert metrics.execution_time == 2.5
        assert metrics.memory_usage_mb == 150.5
        assert metrics.cpu_usage_percent == 45.0
        assert metrics.peak_memory_mb == 200.0
        assert metrics.memory_allocations == 1000
        assert metrics.gc_collections == 5
    
    def test_performance_metrics_to_dict(self):
        """Test converting performance metrics to dictionary."""
        metrics = PerformanceMetrics(execution_time=1.0)
        
        data = metrics.to_dict()
        
        assert data["execution_time"] == 1.0
        assert data["memory_usage_mb"] is None
        assert data["cpu_usage_percent"] is None
        assert data["peak_memory_mb"] is None
        assert data["memory_allocations"] is None
        assert data["gc_collections"] is None


class TestTestExecutionResult:
    """Test TestExecutionResult model."""
    
    def test_create_execution_result(self):
        """Test creating test execution result."""
        start_time = datetime.now()
        result = TestExecutionResult(
            session_id="test_session_123",
            start_time=start_time
        )
        
        assert result.session_id == "test_session_123"
        assert result.start_time == start_time
        assert result.end_time is None
        assert result.total_duration is None
        assert result.test_suites == []
        assert result.total_tests == 0
        assert result.passed_tests == 0
        assert result.failed_tests == 0
        assert result.skipped_tests == 0
        assert result.error_tests == 0
    
    def test_execution_result_properties(self):
        """Test execution result computed properties."""
        result = TestExecutionResult(
            session_id="test_session",
            start_time=datetime.now()
        )
        
        # Set test counts
        result.total_tests = 10
        result.passed_tests = 8
        result.failed_tests = 1
        result.error_tests = 1
        
        assert result.success_rate == 80.0
        assert result.is_success is False  # Has failures and errors
        
        # Test successful result
        result.failed_tests = 0
        result.error_tests = 0
        assert result.is_success is True
    
    def test_execution_result_to_dict(self):
        """Test converting execution result to dictionary."""
        start_time = datetime.now()
        result = TestExecutionResult(
            session_id="test_session",
            start_time=start_time
        )
        result.total_tests = 5
        result.passed_tests = 4
        result.failed_tests = 1
        
        data = result.to_dict()
        
        assert data["session_id"] == "test_session"
        assert data["start_time"] == start_time.isoformat()
        assert data["total_tests"] == 5
        assert data["passed_tests"] == 4
        assert data["failed_tests"] == 1
        assert data["success_rate"] == 80.0
        assert data["is_success"] is False


class TestTestFilter:
    """Test TestFilter model."""
    
    def test_create_test_filter(self):
        """Test creating test filter."""
        filter_obj = TestFilter(
            patterns=["test_*.py"],
            tags=["unit", "integration"],
            markers=["pytest.mark.unit"],
            files=["test_specific.py"],
            directories=["tests/unit"],
            exclude_patterns=["test_skip_*.py"],
            exclude_tags=["slow"],
            max_duration=30.0,
            min_duration=0.1,
            priority="high",
            failed_only=True,
            changed_only=False
        )
        
        assert filter_obj.patterns == ["test_*.py"]
        assert filter_obj.tags == ["unit", "integration"]
        assert filter_obj.markers == ["pytest.mark.unit"]
        assert filter_obj.files == ["test_specific.py"]
        assert filter_obj.directories == ["tests/unit"]
        assert filter_obj.exclude_patterns == ["test_skip_*.py"]
        assert filter_obj.exclude_tags == ["slow"]
        assert filter_obj.max_duration == 30.0
        assert filter_obj.min_duration == 0.1
        assert filter_obj.priority == "high"
        assert filter_obj.failed_only is True
        assert filter_obj.changed_only is False
    
    def test_default_test_filter(self):
        """Test test filter with default values."""
        filter_obj = TestFilter()
        
        assert filter_obj.patterns == []
        assert filter_obj.tags == []
        assert filter_obj.markers == []
        assert filter_obj.files == []
        assert filter_obj.directories == []
        assert filter_obj.exclude_patterns == []
        assert filter_obj.exclude_tags == []
        assert filter_obj.max_duration is None
        assert filter_obj.min_duration is None
        assert filter_obj.priority is None
        assert filter_obj.failed_only is False
        assert filter_obj.changed_only is False


class TestTestExecutionConfig:
    """Test TestExecutionConfig model."""
    
    def test_create_execution_config(self):
        """Test creating execution configuration."""
        config = TestExecutionConfig(
            parallel=True,
            max_workers=4,
            timeout=120,
            retry_failed=True,
            max_retries=3,
            coverage_enabled=True,
            coverage_threshold=85.0,
            branch_coverage=True,
            profile_performance=True,
            memory_profiling=True,
            benchmark_mode=False,
            output_formats=["json", "html"],
            output_directory="test_results",
            verbose=True,
            framework=TestFramework.PYTEST,
            framework_args=["--tb=short"],
            watch_mode=False,
            watch_patterns=["*.py"],
            use_cache=True,
            incremental=True
        )
        
        assert config.parallel is True
        assert config.max_workers == 4
        assert config.timeout == 120
        assert config.retry_failed is True
        assert config.max_retries == 3
        assert config.coverage_enabled is True
        assert config.coverage_threshold == 85.0
        assert config.branch_coverage is True
        assert config.profile_performance is True
        assert config.memory_profiling is True
        assert config.benchmark_mode is False
        assert config.output_formats == ["json", "html"]
        assert config.output_directory == "test_results"
        assert config.verbose is True
        assert config.framework == TestFramework.PYTEST
        assert config.framework_args == ["--tb=short"]
        assert config.watch_mode is False
        assert config.watch_patterns == ["*.py"]
        assert config.use_cache is True
        assert config.incremental is True
    
    def test_default_execution_config(self):
        """Test execution configuration with default values."""
        config = TestExecutionConfig()
        
        assert config.parallel is True
        assert config.max_workers is None
        assert config.timeout is None
        assert config.retry_failed is True
        assert config.max_retries == 2
        assert config.coverage_enabled is True
        assert config.coverage_threshold is None
        assert config.branch_coverage is True
        assert config.profile_performance is False
        assert config.memory_profiling is False
        assert config.benchmark_mode is False
        assert config.output_formats == ["terminal", "json"]
        assert config.output_directory is None
        assert config.verbose is False
        assert config.framework is None
        assert config.framework_args == []
        assert config.watch_mode is False
        assert config.watch_patterns == []
        assert config.use_cache is True
        assert config.incremental is False


class TestAIAnalysisResult:
    """Test AIAnalysisResult model."""
    
    def test_create_ai_analysis_result(self):
        """Test creating AI analysis result."""
        analysis = AIAnalysisResult(
            test_case_id="test_123",
            failure_category="assertion_error",
            confidence_score=0.85,
            suggested_fixes=["Check expected vs actual values", "Update test data"],
            related_issues=["Similar failure in test_456"],
            code_snippets=["assert result == expected"],
            documentation_links=["https://docs.python.org/3/library/unittest.html"]
        )
        
        assert analysis.test_case_id == "test_123"
        assert analysis.failure_category == "assertion_error"
        assert analysis.confidence_score == 0.85
        assert analysis.suggested_fixes == ["Check expected vs actual values", "Update test data"]
        assert analysis.related_issues == ["Similar failure in test_456"]
        assert analysis.code_snippets == ["assert result == expected"]
        assert analysis.documentation_links == ["https://docs.python.org/3/library/unittest.html"]
    
    def test_ai_analysis_to_dict(self):
        """Test converting AI analysis result to dictionary."""
        analysis = AIAnalysisResult(
            test_case_id="test_123",
            failure_category="type_error",
            confidence_score=0.9,
            suggested_fixes=["Check argument types"],
            related_issues=[],
            code_snippets=[],
            documentation_links=[]
        )
        
        data = analysis.to_dict()
        
        assert data["test_case_id"] == "test_123"
        assert data["failure_category"] == "type_error"
        assert data["confidence_score"] == 0.9
        assert data["suggested_fixes"] == ["Check argument types"]
        assert data["related_issues"] == []
        assert data["code_snippets"] == []
        assert data["documentation_links"] == []


class TestWatchSession:
    """Test WatchSession model."""
    
    def test_create_watch_session(self):
        """Test creating watch session."""
        start_time = datetime.now()
        session = WatchSession(
            session_id="watch_123",
            start_time=start_time,
            watch_patterns=["*.py", "*.yaml"],
            watched_files=["test1.py", "test2.py"],
            test_runs=["run_1", "run_2"],
            is_active=True
        )
        
        assert session.session_id == "watch_123"
        assert session.start_time == start_time
        assert session.watch_patterns == ["*.py", "*.yaml"]
        assert session.watched_files == ["test1.py", "test2.py"]
        assert session.test_runs == ["run_1", "run_2"]
        assert session.is_active is True
    
    def test_watch_session_to_dict(self):
        """Test converting watch session to dictionary."""
        start_time = datetime.now()
        session = WatchSession(
            session_id="watch_456",
            start_time=start_time,
            watch_patterns=["*.py"]
        )
        
        data = session.to_dict()
        
        assert data["session_id"] == "watch_456"
        assert data["start_time"] == start_time.isoformat()
        assert data["watch_patterns"] == ["*.py"]
        assert data["watched_files"] == []
        assert data["test_runs"] == []
        assert data["is_active"] is True


class TestEnums:
    """Test enum definitions."""
    
    def test_test_status_enum(self):
        """Test TestStatus enum values."""
        assert TestStatus.PENDING.value == "pending"
        assert TestStatus.RUNNING.value == "running"
        assert TestStatus.PASSED.value == "passed"
        assert TestStatus.FAILED.value == "failed"
        assert TestStatus.SKIPPED.value == "skipped"
        assert TestStatus.ERROR.value == "error"
        assert TestStatus.TIMEOUT.value == "timeout"
    
    def test_test_framework_enum(self):
        """Test TestFramework enum values."""
        assert TestFramework.PYTEST.value == "pytest"
        assert TestFramework.UNITTEST.value == "unittest"
        assert TestFramework.NOSE2.value == "nose2"
        assert TestFramework.TOX.value == "tox"
        assert TestFramework.CUSTOM.value == "custom"
    
    def test_coverage_type_enum(self):
        """Test CoverageType enum values."""
        from test_runner_server.models import CoverageType
        
        assert CoverageType.LINE.value == "line"
        assert CoverageType.BRANCH.value == "branch"
        assert CoverageType.STATEMENT.value == "statement"
        assert CoverageType.FUNCTION.value == "function"