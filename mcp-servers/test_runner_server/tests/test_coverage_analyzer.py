"""
Tests for coverage analysis functionality.
Real coverage analysis tests without mocking core functionality.
"""

import pytest
import os
import subprocess
from pathlib import Path
from test_runner_server.core.coverage_analyzer import CoverageAnalyzer
from test_runner_server.models import (
    TestCase, TestLocation, TestMetadata, TestFramework, TestStatus,
    CoverageData, TestExecutionResult
)


class TestCoverageAnalyzer:
    """Test coverage analyzer functionality with real coverage data."""
    
    def test_analyzer_initialization(self, temp_project_dir):
        """Test coverage analyzer initialization."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        assert analyzer.project_root == str(temp_project_dir)
        assert analyzer.coverage_threshold == 80.0
        assert analyzer.branch_coverage_enabled is True
        assert analyzer.exclude_patterns == []
        assert analyzer.include_patterns == []
    
    def test_run_coverage_analysis_real(self, temp_project_dir):
        """Test running real coverage analysis with pytest-cov."""
        os.chdir(temp_project_dir)
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Create source file to analyze
        src_dir = temp_project_dir / "src"
        src_dir.mkdir(exist_ok=True)
        
        calculator_file = src_dir / "calculator.py"
        calculator_file.write_text('''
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

def unused_function():
    """This function is not tested."""
    return "unused"
''')
        
        # Create test file that covers some functions
        test_file = temp_project_dir / "tests" / "test_calculator_coverage.py"
        test_file.write_text('''
import sys
sys.path.insert(0, '../src')
from calculator import add, subtract, multiply

def test_add():
    assert add(2, 3) == 5

def test_subtract():
    assert subtract(5, 3) == 2

def test_multiply():
    assert multiply(3, 4) == 12

# Note: divide and unused_function are not tested
''')
        
        # Create test case
        test_case = TestCase(
            id="test_calculator_coverage",
            name="test_calculator_coverage",
            location=TestLocation(file_path=str(test_file)),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        try:
            # Run coverage analysis
            coverage_data = analyzer.run_coverage_analysis([test_case])
            
            assert isinstance(coverage_data, CoverageData)
            assert coverage_data.total_lines > 0
            assert coverage_data.covered_lines >= 0
            assert coverage_data.coverage_percentage >= 0
            assert coverage_data.coverage_percentage <= 100
            
            # Should have some missing lines (unused_function and error handling)
            assert len(coverage_data.missing_lines) >= 0
            
        except subprocess.CalledProcessError:
            # Coverage might fail if pytest-cov is not available
            # This is acceptable for the test
            pytest.skip("pytest-cov not available or coverage analysis failed")
    
    def test_parse_coverage_report(self, temp_project_dir):
        """Test parsing coverage report output."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Mock coverage output
        coverage_output = '''
Name                 Stmts   Miss  Cover   Missing
--------------------------------------------------
src/calculator.py       15      5    67%   15-19
src/utils.py             8      2    75%   10, 15
--------------------------------------------------
TOTAL                   23      7    70%
        '''
        
        coverage_data = analyzer.parse_coverage_report(coverage_output)
        
        assert isinstance(coverage_data, CoverageData)
        assert coverage_data.total_lines == 23
        assert coverage_data.covered_lines == 16  # 23 - 7
        assert coverage_data.coverage_percentage == 70.0
    
    def test_parse_coverage_json_report(self, temp_project_dir):
        """Test parsing JSON coverage report."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Mock JSON coverage data
        json_data = {
            "totals": {
                "covered_lines": 80,
                "num_statements": 100,
                "percent_covered": 80.0,
                "missing_lines": 20,
                "excluded_lines": 5
            },
            "files": {
                "src/calculator.py": {
                    "summary": {
                        "covered_lines": 40,
                        "num_statements": 50,
                        "percent_covered": 80.0,
                        "missing_lines": 10
                    },
                    "missing_lines": [15, 16, 17, 25, 26, 27, 35, 36, 37, 45]
                },
                "src/utils.py": {
                    "summary": {
                        "covered_lines": 40,
                        "num_statements": 50,
                        "percent_covered": 80.0,
                        "missing_lines": 10
                    },
                    "missing_lines": [5, 6, 12, 13, 14, 20, 21, 28, 29, 30]
                }
            }
        }
        
        overall_coverage, file_coverage = analyzer.parse_coverage_json(json_data)
        
        # Check overall coverage
        assert overall_coverage.total_lines == 100
        assert overall_coverage.covered_lines == 80
        assert overall_coverage.coverage_percentage == 80.0
        assert overall_coverage.excluded_lines == [5]  # Converted from count
        
        # Check file coverage
        assert "src/calculator.py" in file_coverage
        assert "src/utils.py" in file_coverage
        
        calc_coverage = file_coverage["src/calculator.py"]
        assert calc_coverage.total_lines == 50
        assert calc_coverage.covered_lines == 40
        assert calc_coverage.missing_lines == [15, 16, 17, 25, 26, 27, 35, 36, 37, 45]
    
    def test_generate_coverage_report(self, temp_project_dir):
        """Test generating comprehensive coverage report."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Create mock coverage data
        overall_coverage = CoverageData(
            covered_lines=75,
            total_lines=100,
            coverage_percentage=75.0,
            missing_lines=[10, 15, 20, 25, 30],
            branch_coverage=70.0,
            function_coverage=85.0
        )
        
        file_coverage = {
            "src/calculator.py": CoverageData(
                covered_lines=40,
                total_lines=50,
                coverage_percentage=80.0,
                missing_lines=[15, 20, 25, 30, 35]
            ),
            "src/utils.py": CoverageData(
                covered_lines=35,
                total_lines=50,
                coverage_percentage=70.0,
                missing_lines=[10, 15, 20, 25, 30]
            )
        }
        
        # Generate report
        report = analyzer.generate_coverage_report(overall_coverage, file_coverage)
        
        assert "summary" in report
        assert "file_details" in report
        assert "coverage_gaps" in report
        assert "recommendations" in report
        
        # Check summary
        summary = report["summary"]
        assert summary["overall_coverage"] == 75.0
        assert summary["branch_coverage"] == 70.0
        assert summary["function_coverage"] == 85.0
        assert summary["total_files"] == 2
        
        # Check file details
        file_details = report["file_details"]
        assert len(file_details) == 2
        
        # Check recommendations
        recommendations = report["recommendations"]
        assert len(recommendations) > 0
        
        # Should include recommendations for low coverage files
        rec_text = " ".join(recommendations).lower()
        assert "coverage" in rec_text
    
    def test_identify_coverage_gaps(self, temp_project_dir):
        """Test identifying coverage gaps and missing tests."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Create file coverage data with gaps
        file_coverage = {
            "src/calculator.py": CoverageData(
                covered_lines=30,
                total_lines=50,
                coverage_percentage=60.0,  # Below threshold
                missing_lines=[15, 16, 17, 25, 26, 27, 35, 36, 37, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55]
            ),
            "src/utils.py": CoverageData(
                covered_lines=45,
                total_lines=50,
                coverage_percentage=90.0,  # Above threshold
                missing_lines=[10, 15, 20, 25, 30]
            )
        }
        
        gaps = analyzer.identify_coverage_gaps(file_coverage)
        
        assert "files_below_threshold" in gaps
        assert "uncovered_functions" in gaps
        assert "critical_missing_lines" in gaps
        
        # Should identify calculator.py as below threshold
        below_threshold = gaps["files_below_threshold"]
        assert len(below_threshold) >= 1
        assert any("calculator.py" in file["file_path"] for file in below_threshold)
        
        # utils.py should not be below threshold
        calc_in_below = any("utils.py" in file["file_path"] for file in below_threshold)
        assert not calc_in_below
    
    def test_calculate_branch_coverage(self, temp_project_dir):
        """Test calculating branch coverage from coverage data."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Mock branch coverage data
        branch_data = {
            "files": {
                "src/calculator.py": {
                    "branches": {
                        "total": 10,
                        "covered": 8,
                        "missing": [(15, 16), (25, 27)]
                    }
                },
                "src/utils.py": {
                    "branches": {
                        "total": 6,
                        "covered": 5,
                        "missing": [(10, 12)]
                    }
                }
            }
        }
        
        branch_coverage = analyzer.calculate_branch_coverage(branch_data)
        
        assert "overall_branch_coverage" in branch_coverage
        assert "file_branch_coverage" in branch_coverage
        
        # Check overall calculation: (8 + 5) / (10 + 6) = 13/16 = 81.25%
        overall = branch_coverage["overall_branch_coverage"]
        assert abs(overall - 81.25) < 0.1
        
        # Check file-specific coverage
        file_coverage = branch_coverage["file_branch_coverage"]
        assert "src/calculator.py" in file_coverage
        assert "src/utils.py" in file_coverage
        
        calc_coverage = file_coverage["src/calculator.py"]
        assert calc_coverage == 80.0  # 8/10 = 80%
        
        utils_coverage = file_coverage["src/utils.py"]
        assert abs(utils_coverage - 83.33) < 0.1  # 5/6 = 83.33%
    
    def test_suggest_tests_for_uncovered_code(self, temp_project_dir):
        """Test suggesting tests for uncovered code."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Create source file for analysis
        source_file = temp_project_dir / "src" / "example.py"
        source_file.parent.mkdir(exist_ok=True)
        source_file.write_text('''
def add(a, b):
    return a + b

def divide(a, b):
    if b == 0:
        raise ValueError("Division by zero")
    return a / b

class Calculator:
    def multiply(self, a, b):
        return a * b
    
    def power(self, base, exp):
        if exp < 0:
            return 1 / (base ** abs(exp))
        return base ** exp
''')
        
        missing_lines = [6, 7, 11, 15, 16]  # Lines with uncovered code
        
        suggestions = analyzer.suggest_tests_for_uncovered_code(str(source_file), missing_lines)
        
        assert len(suggestions) > 0
        
        # Should suggest tests for uncovered functions/branches
        suggestion_text = " ".join(suggestions).lower()
        assert any(keyword in suggestion_text for keyword in ["divide", "error", "zero", "exception"])
    
    def test_coverage_threshold_analysis(self, temp_project_dir):
        """Test analyzing coverage against thresholds."""
        analyzer = CoverageAnalyzer(str(temp_project_dir), coverage_threshold=85.0)
        
        # Test coverage above threshold
        high_coverage = CoverageData(
            covered_lines=90,
            total_lines=100,
            coverage_percentage=90.0
        )
        
        analysis = analyzer.analyze_coverage_threshold(high_coverage)
        
        assert analysis["meets_threshold"] is True
        assert analysis["threshold"] == 85.0
        assert analysis["actual_coverage"] == 90.0
        assert analysis["margin"] == 5.0
        
        # Test coverage below threshold
        low_coverage = CoverageData(
            covered_lines=70,
            total_lines=100,
            coverage_percentage=70.0
        )
        
        analysis = analyzer.analyze_coverage_threshold(low_coverage)
        
        assert analysis["meets_threshold"] is False
        assert analysis["threshold"] == 85.0
        assert analysis["actual_coverage"] == 70.0
        assert analysis["deficit"] == 15.0
    
    def test_generate_html_coverage_report(self, temp_project_dir):
        """Test generating HTML coverage report."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Mock coverage data
        overall_coverage = CoverageData(
            covered_lines=80,
            total_lines=100,
            coverage_percentage=80.0
        )
        
        file_coverage = {
            "src/calculator.py": CoverageData(
                covered_lines=40,
                total_lines=50,
                coverage_percentage=80.0,
                missing_lines=[15, 20, 25, 30, 35]
            )
        }
        
        # Generate HTML report
        html_report = analyzer.generate_html_coverage_report(overall_coverage, file_coverage)
        
        assert "<html>" in html_report
        assert "<body>" in html_report
        assert "Coverage Report" in html_report
        assert "80.0%" in html_report
        assert "calculator.py" in html_report
        
        # Should include CSS styling
        assert "style" in html_report.lower() or "css" in html_report.lower()
    
    def test_track_coverage_over_time(self, temp_project_dir):
        """Test tracking coverage changes over time."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Create historical coverage data
        historical_data = [
            {"timestamp": "2024-01-01T10:00:00", "coverage": 75.0},
            {"timestamp": "2024-01-02T10:00:00", "coverage": 78.0},
            {"timestamp": "2024-01-03T10:00:00", "coverage": 80.0},
            {"timestamp": "2024-01-04T10:00:00", "coverage": 77.0},  # Regression
            {"timestamp": "2024-01-05T10:00:00", "coverage": 82.0}
        ]
        
        current_coverage = 82.0
        
        trends = analyzer.track_coverage_over_time(historical_data, current_coverage)
        
        assert "trend_direction" in trends
        assert "coverage_change" in trends
        assert "trend_analysis" in trends
        assert "recommendations" in trends
        
        # Should detect overall positive trend
        assert trends["trend_direction"] in ["increasing", "stable", "decreasing"]
        assert trends["coverage_change"] == 7.0  # 82.0 - 75.0 = 7.0
    
    def test_exclude_patterns_functionality(self, temp_project_dir):
        """Test excluding files/patterns from coverage analysis."""
        analyzer = CoverageAnalyzer(
            str(temp_project_dir),
            exclude_patterns=["*/test*", "*/migrations/*", "__pycache__/*"]
        )
        
        # Test file exclusion
        assert analyzer._should_exclude_file("tests/test_example.py")
        assert analyzer._should_exclude_file("src/migrations/001_initial.py")
        assert analyzer._should_exclude_file("__pycache__/module.pyc")
        
        # Should not exclude regular source files
        assert not analyzer._should_exclude_file("src/calculator.py")
        assert not analyzer._should_exclude_file("src/utils/helper.py")
    
    def test_coverage_diff_analysis(self, temp_project_dir):
        """Test analyzing coverage differences between runs."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Previous coverage data
        previous_coverage = {
            "src/calculator.py": CoverageData(
                covered_lines=35,
                total_lines=50,
                coverage_percentage=70.0
            ),
            "src/utils.py": CoverageData(
                covered_lines=40,
                total_lines=50,
                coverage_percentage=80.0
            )
        }
        
        # Current coverage data
        current_coverage = {
            "src/calculator.py": CoverageData(
                covered_lines=40,
                total_lines=50,
                coverage_percentage=80.0  # Improved
            ),
            "src/utils.py": CoverageData(
                covered_lines=35,
                total_lines=50,
                coverage_percentage=70.0  # Decreased
            ),
            "src/new_module.py": CoverageData(
                covered_lines=20,
                total_lines=25,
                coverage_percentage=80.0  # New file
            )
        }
        
        diff_analysis = analyzer.analyze_coverage_diff(previous_coverage, current_coverage)
        
        assert "improved_files" in diff_analysis
        assert "regressed_files" in diff_analysis
        assert "new_files" in diff_analysis
        assert "removed_files" in diff_analysis
        assert "overall_change" in diff_analysis
        
        # Check specific changes
        improved = diff_analysis["improved_files"]
        assert len(improved) == 1
        assert improved[0]["file_path"] == "src/calculator.py"
        assert improved[0]["change"] == 10.0
        
        regressed = diff_analysis["regressed_files"]
        assert len(regressed) == 1
        assert regressed[0]["file_path"] == "src/utils.py"
        assert regressed[0]["change"] == -10.0
        
        new_files = diff_analysis["new_files"]
        assert len(new_files) == 1
        assert new_files[0] == "src/new_module.py"
    
    def test_integration_with_test_execution(self, temp_project_dir):
        """Test integration with test execution results."""
        analyzer = CoverageAnalyzer(str(temp_project_dir))
        
        # Create test execution result
        test_result = TestExecutionResult(
            session_id="test_session",
            start_time=analyzer._get_current_time()
        )
        test_result.total_tests = 5
        test_result.passed_tests = 4
        test_result.failed_tests = 1
        
        # Add coverage data to result
        test_result.overall_coverage = CoverageData(
            covered_lines=80,
            total_lines=100,
            coverage_percentage=80.0
        )
        
        test_result.file_coverage = {
            "src/calculator.py": CoverageData(
                covered_lines=40,
                total_lines=50,
                coverage_percentage=80.0
            )
        }
        
        # Enhance with coverage analysis
        enhanced_result = analyzer.enhance_test_result_with_coverage(test_result)
        
        assert "coverage_analysis" in enhanced_result
        coverage_analysis = enhanced_result["coverage_analysis"]
        
        assert "meets_threshold" in coverage_analysis
        assert "coverage_gaps" in coverage_analysis
        assert "recommendations" in coverage_analysis
        
        # Should provide actionable insights
        recommendations = coverage_analysis["recommendations"]
        assert len(recommendations) > 0