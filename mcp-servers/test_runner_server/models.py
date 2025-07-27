"""
Data models for Test Runner Server 2
Comprehensive type definitions for test execution, results, and analysis.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union, Literal
from enum import Enum
from datetime import datetime
from pathlib import Path
import json


class TestStatus(Enum):
    """Test execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    TIMEOUT = "timeout"


class TestFramework(Enum):
    """Supported test frameworks."""
    PYTEST = "pytest"
    UNITTEST = "unittest"
    NOSE2 = "nose2"
    TOX = "tox"
    CUSTOM = "custom"


class CoverageType(Enum):
    """Types of coverage analysis."""
    LINE = "line"
    BRANCH = "branch"
    STATEMENT = "statement"
    FUNCTION = "function"


@dataclass
class TestLocation:
    """Location information for a test."""
    file_path: str
    line_number: Optional[int] = None
    function_name: Optional[str] = None
    class_name: Optional[str] = None
    module_name: Optional[str] = None


@dataclass
class TestMetadata:
    """Metadata associated with a test."""
    tags: List[str] = field(default_factory=list)
    markers: List[str] = field(default_factory=list)
    priority: str = "normal"  # low, normal, high, critical
    estimated_duration: Optional[float] = None
    dependencies: List[str] = field(default_factory=list)
    timeout: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 2


@dataclass
class TestCase:
    """Individual test case representation."""
    id: str
    name: str
    location: TestLocation
    metadata: TestMetadata
    framework: TestFramework
    status: TestStatus = TestStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    error_message: Optional[str] = None
    traceback: Optional[str] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'name': self.name,
            'location': {
                'file_path': self.location.file_path,
                'line_number': self.location.line_number,
                'function_name': self.location.function_name,
                'class_name': self.location.class_name,
                'module_name': self.location.module_name
            },
            'metadata': {
                'tags': self.metadata.tags,
                'markers': self.metadata.markers,
                'priority': self.metadata.priority,
                'estimated_duration': self.metadata.estimated_duration,
                'dependencies': self.metadata.dependencies,
                'timeout': self.metadata.timeout,
                'retry_count': self.metadata.retry_count,
                'max_retries': self.metadata.max_retries
            },
            'framework': self.framework.value,
            'status': self.status.value,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'duration': self.duration,
            'error_message': self.error_message,
            'traceback': self.traceback,
            'stdout': self.stdout,
            'stderr': self.stderr
        }


@dataclass
class CoverageData:
    """Code coverage information."""
    covered_lines: int
    total_lines: int
    coverage_percentage: float
    missing_lines: List[int] = field(default_factory=list)
    excluded_lines: List[int] = field(default_factory=list)
    branch_coverage: Optional[float] = None
    function_coverage: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'covered_lines': self.covered_lines,
            'total_lines': self.total_lines,
            'coverage_percentage': self.coverage_percentage,
            'missing_lines': self.missing_lines,
            'excluded_lines': self.excluded_lines,
            'branch_coverage': self.branch_coverage,
            'function_coverage': self.function_coverage
        }


@dataclass
class PerformanceMetrics:
    """Performance metrics for test execution."""
    execution_time: float
    memory_usage_mb: Optional[float] = None
    cpu_usage_percent: Optional[float] = None
    peak_memory_mb: Optional[float] = None
    memory_allocations: Optional[int] = None
    gc_collections: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'execution_time': self.execution_time,
            'memory_usage_mb': self.memory_usage_mb,
            'cpu_usage_percent': self.cpu_usage_percent,
            'peak_memory_mb': self.peak_memory_mb,
            'memory_allocations': self.memory_allocations,
            'gc_collections': self.gc_collections
        }


@dataclass
class TestSuite:
    """Collection of related test cases."""
    name: str
    test_cases: List[TestCase] = field(default_factory=list)
    setup_fixtures: List[str] = field(default_factory=list)
    teardown_fixtures: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def total_tests(self) -> int:
        """Total number of tests in suite."""
        return len(self.test_cases)
    
    @property
    def passed_tests(self) -> int:
        """Number of passed tests."""
        return len([t for t in self.test_cases if t.status == TestStatus.PASSED])
    
    @property
    def failed_tests(self) -> int:
        """Number of failed tests."""
        return len([t for t in self.test_cases if t.status == TestStatus.FAILED])
    
    @property
    def success_rate(self) -> float:
        """Success rate percentage."""
        if self.total_tests == 0:
            return 0.0
        return (self.passed_tests / self.total_tests) * 100


@dataclass
class TestExecutionResult:
    """Comprehensive test execution results."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_duration: Optional[float] = None
    
    # Test results
    test_suites: List[TestSuite] = field(default_factory=list)
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    error_tests: int = 0
    
    # Coverage
    overall_coverage: Optional[CoverageData] = None
    file_coverage: Dict[str, CoverageData] = field(default_factory=dict)
    
    # Performance
    performance_metrics: Optional[PerformanceMetrics] = None
    slow_tests: List[TestCase] = field(default_factory=list)
    
    # Configuration
    framework: TestFramework = TestFramework.PYTEST
    configuration: Dict[str, Any] = field(default_factory=dict)
    
    # Additional analysis
    flaky_tests: List[TestCase] = field(default_factory=list)
    new_failures: List[TestCase] = field(default_factory=list)
    fixed_tests: List[TestCase] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        """Overall success rate percentage."""
        if self.total_tests == 0:
            return 0.0
        return (self.passed_tests / self.total_tests) * 100
    
    @property
    def is_success(self) -> bool:
        """Whether the test run was successful."""
        return self.failed_tests == 0 and self.error_tests == 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'session_id': self.session_id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'total_duration': self.total_duration,
            'test_suites': [
                {
                    'name': suite.name,
                    'test_cases': [test.to_dict() for test in suite.test_cases],
                    'setup_fixtures': suite.setup_fixtures,
                    'teardown_fixtures': suite.teardown_fixtures,
                    'metadata': suite.metadata
                }
                for suite in self.test_suites
            ],
            'total_tests': self.total_tests,
            'passed_tests': self.passed_tests,
            'failed_tests': self.failed_tests,
            'skipped_tests': self.skipped_tests,
            'error_tests': self.error_tests,
            'success_rate': self.success_rate,
            'is_success': self.is_success,
            'overall_coverage': self.overall_coverage.to_dict() if self.overall_coverage else None,
            'file_coverage': {
                file_path: coverage.to_dict() 
                for file_path, coverage in self.file_coverage.items()
            },
            'performance_metrics': self.performance_metrics.to_dict() if self.performance_metrics else None,
            'slow_tests': [test.to_dict() for test in self.slow_tests],
            'framework': self.framework.value,
            'configuration': self.configuration,
            'flaky_tests': [test.to_dict() for test in self.flaky_tests],
            'new_failures': [test.to_dict() for test in self.new_failures],
            'fixed_tests': [test.to_dict() for test in self.fixed_tests]
        }


@dataclass
class TestFilter:
    """Filtering options for test execution."""
    patterns: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    markers: List[str] = field(default_factory=list)
    files: List[str] = field(default_factory=list)
    directories: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    exclude_tags: List[str] = field(default_factory=list)
    max_duration: Optional[float] = None
    min_duration: Optional[float] = None
    priority: Optional[str] = None
    failed_only: bool = False
    changed_only: bool = False


@dataclass
class TestExecutionConfig:
    """Configuration for test execution."""
    # Execution settings
    parallel: bool = True
    max_workers: Optional[int] = None
    timeout: Optional[float] = None
    retry_failed: bool = True
    max_retries: int = 2
    
    # Coverage settings
    coverage_enabled: bool = True
    coverage_threshold: Optional[float] = None
    branch_coverage: bool = True
    
    # Performance settings
    profile_performance: bool = False
    memory_profiling: bool = False
    benchmark_mode: bool = False
    
    # Reporting settings
    output_formats: List[str] = field(default_factory=lambda: ["terminal", "json"])
    output_directory: Optional[str] = None
    verbose: bool = False
    
    # Framework settings
    framework: Optional[TestFramework] = None
    framework_args: List[str] = field(default_factory=list)
    
    # Watch mode
    watch_mode: bool = False
    watch_patterns: List[str] = field(default_factory=list)
    
    # Caching
    use_cache: bool = True
    incremental: bool = False


@dataclass
class AIAnalysisResult:
    """AI-powered test failure analysis."""
    test_case_id: str
    failure_category: str  # syntax_error, assertion_error, runtime_error, etc.
    confidence_score: float  # 0.0 to 1.0
    suggested_fixes: List[str]
    related_issues: List[str]
    code_snippets: List[str]
    documentation_links: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'test_case_id': self.test_case_id,
            'failure_category': self.failure_category,
            'confidence_score': self.confidence_score,
            'suggested_fixes': self.suggested_fixes,
            'related_issues': self.related_issues,
            'code_snippets': self.code_snippets,
            'documentation_links': self.documentation_links
        }


@dataclass
class WatchSession:
    """File watching session for continuous testing."""
    session_id: str
    start_time: datetime
    watch_patterns: List[str]
    watched_files: List[str] = field(default_factory=list)
    test_runs: List[str] = field(default_factory=list)  # session IDs
    is_active: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'session_id': self.session_id,
            'start_time': self.start_time.isoformat(),
            'watch_patterns': self.watch_patterns,
            'watched_files': self.watched_files,
            'test_runs': self.test_runs,
            'is_active': self.is_active
        }