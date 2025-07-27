"""
Tests for failure analysis functionality.
Real analysis tests without mocking core functionality.
"""

import pytest
import os
from datetime import datetime
from pathlib import Path
from test_runner_server.core.failure_analyzer import FailureAnalyzer
from test_runner_server.models import (
    TestCase, TestLocation, TestMetadata, TestFramework, TestStatus,
    AIAnalysisResult
)


class TestFailureAnalyzer:
    """Test failure analyzer functionality with real test cases."""
    
    def test_analyzer_initialization(self):
        """Test failure analyzer initialization."""
        analyzer = FailureAnalyzer()
        
        assert analyzer.failure_patterns is not None
        assert len(analyzer.failure_patterns) > 0
        
        # Check that patterns include common failure types
        pattern_types = [pattern["category"] for pattern in analyzer.failure_patterns]
        assert "assertion_error" in pattern_types
        assert "import_error" in pattern_types
        assert "type_error" in pattern_types
    
    def test_analyze_assertion_error(self, temp_project_dir):
        """Test analyzing assertion error failures."""
        analyzer = FailureAnalyzer()
        
        # Create test case with assertion error
        test_case = TestCase(
            id="test_assertion_failure",
            name="test_assertion_failure",
            location=TestLocation(file_path=str(temp_project_dir / "test_assertion.py")),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Simulate assertion error
        test_case.status = TestStatus.FAILED
        test_case.error_message = "assert False"
        test_case.traceback = """
test_assertion.py:10: in test_assertion_failure
    assert 2 + 2 == 5
E   assert 4 == 5
E    +  where 4 = (2 + 2)
        """
        test_case.stdout = "test_assertion.py::test_assertion_failure FAILED"
        test_case.stderr = ""
        
        # Analyze failure
        analysis = analyzer.analyze_failure(test_case)
        
        assert isinstance(analysis, AIAnalysisResult)
        assert analysis.test_case_id == "test_assertion_failure"
        assert analysis.failure_category == "assertion_error"
        assert analysis.confidence_score > 0.8
        assert len(analysis.suggested_fixes) > 0
        
        # Check suggestions are reasonable
        fixes_text = " ".join(analysis.suggested_fixes).lower()
        assert any(keyword in fixes_text for keyword in ["assert", "expect", "value", "comparison"])
    
    def test_analyze_import_error(self, temp_project_dir):
        """Test analyzing import error failures."""
        analyzer = FailureAnalyzer()
        
        test_case = TestCase(
            id="test_import_failure",
            name="test_import_failure", 
            location=TestLocation(file_path=str(temp_project_dir / "test_import.py")),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Simulate import error
        test_case.status = TestStatus.ERROR
        test_case.error_message = "ModuleNotFoundError: No module named 'nonexistent_module'"
        test_case.traceback = """
test_import.py:1: in <module>
    import nonexistent_module
E   ModuleNotFoundError: No module named 'nonexistent_module'
        """
        
        analysis = analyzer.analyze_failure(test_case)
        
        assert analysis.failure_category == "import_error"
        assert analysis.confidence_score > 0.8
        
        # Should suggest import-related fixes
        fixes_text = " ".join(analysis.suggested_fixes).lower()
        assert any(keyword in fixes_text for keyword in ["install", "import", "module", "dependency"])
    
    def test_analyze_type_error(self, temp_project_dir):
        """Test analyzing type error failures."""
        analyzer = FailureAnalyzer()
        
        test_case = TestCase(
            id="test_type_failure",
            name="test_type_failure",
            location=TestLocation(file_path=str(temp_project_dir / "test_type.py")),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Simulate type error
        test_case.status = TestStatus.FAILED
        test_case.error_message = "TypeError: unsupported operand type(s) for +: 'int' and 'str'"
        test_case.traceback = """
test_type.py:5: in test_type_failure
    result = 1 + "2"
E   TypeError: unsupported operand type(s) for +: 'int' and 'str'
        """
        
        analysis = analyzer.analyze_failure(test_case)
        
        assert analysis.failure_category == "type_error" 
        assert analysis.confidence_score > 0.8
        
        # Should suggest type-related fixes
        fixes_text = " ".join(analysis.suggested_fixes).lower()
        assert any(keyword in fixes_text for keyword in ["type", "convert", "cast", "str", "int"])
    
    def test_analyze_timeout_error(self, temp_project_dir):
        """Test analyzing timeout failures."""
        analyzer = FailureAnalyzer()
        
        test_case = TestCase(
            id="test_timeout_failure",
            name="test_timeout_failure",
            location=TestLocation(file_path=str(temp_project_dir / "test_timeout.py")),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Simulate timeout
        test_case.status = TestStatus.TIMEOUT
        test_case.error_message = "Test execution timed out after 30 seconds"
        test_case.duration = 30.5
        
        analysis = analyzer.analyze_failure(test_case)
        
        assert analysis.failure_category == "timeout_error"
        assert analysis.confidence_score > 0.9  # Timeout is easy to detect
        
        # Should suggest timeout-related fixes
        fixes_text = " ".join(analysis.suggested_fixes).lower()
        assert any(keyword in fixes_text for keyword in ["timeout", "optimize", "performance", "slow"])
    
    def test_analyze_unknown_error(self, temp_project_dir):
        """Test analyzing unknown/generic error."""
        analyzer = FailureAnalyzer()
        
        test_case = TestCase(
            id="test_unknown_failure",
            name="test_unknown_failure",
            location=TestLocation(file_path=str(temp_project_dir / "test_unknown.py")),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Simulate unknown error
        test_case.status = TestStatus.ERROR
        test_case.error_message = "Some unusual error that doesn't match patterns"
        test_case.traceback = "Traceback without clear pattern"
        
        analysis = analyzer.analyze_failure(test_case)
        
        # Should fall back to generic analysis
        assert analysis.failure_category in ["unknown_error", "generic_error"]
        assert 0.3 <= analysis.confidence_score <= 0.7  # Lower confidence for unknown
        assert len(analysis.suggested_fixes) > 0
    
    def test_analyze_multiple_failures(self, temp_project_dir):
        """Test analyzing multiple failures for pattern detection."""
        analyzer = FailureAnalyzer()
        
        # Create multiple test cases with similar failures
        test_cases = []
        for i in range(3):
            test_case = TestCase(
                id=f"test_similar_failure_{i}",
                name=f"test_similar_failure_{i}",
                location=TestLocation(file_path=str(temp_project_dir / f"test_similar_{i}.py")),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_case.status = TestStatus.FAILED
            test_case.error_message = "assert False"
            test_case.traceback = f"test_similar_{i}.py:10: AssertionError"
            test_cases.append(test_case)
        
        # Analyze all failures
        analyses = [analyzer.analyze_failure(test_case) for test_case in test_cases]
        
        # All should be categorized as assertion errors
        for analysis in analyses:
            assert analysis.failure_category == "assertion_error"
            assert analysis.confidence_score > 0.8
        
        # Should detect similar patterns
        common_patterns = analyzer.detect_failure_patterns(test_cases)
        assert len(common_patterns) > 0
        assert common_patterns[0]["category"] == "assertion_error"
        assert common_patterns[0]["count"] == 3
    
    def test_generate_failure_report(self, temp_project_dir):
        """Test generating comprehensive failure report."""
        analyzer = FailureAnalyzer()
        
        # Create test cases with different failure types
        test_cases = []
        
        # Assertion error
        test1 = TestCase(
            id="test_assert", name="test_assert",
            location=TestLocation(file_path=str(temp_project_dir / "test1.py")),
            metadata=TestMetadata(), framework=TestFramework.PYTEST
        )
        test1.status = TestStatus.FAILED
        test1.error_message = "assert False"
        test_cases.append(test1)
        
        # Import error
        test2 = TestCase(
            id="test_import", name="test_import",
            location=TestLocation(file_path=str(temp_project_dir / "test2.py")),
            metadata=TestMetadata(), framework=TestFramework.PYTEST
        )
        test2.status = TestStatus.ERROR
        test2.error_message = "ModuleNotFoundError: No module named 'missing'"
        test_cases.append(test2)
        
        # Generate report
        report = analyzer.generate_failure_report(test_cases)
        
        assert "summary" in report
        assert "failure_patterns" in report
        assert "recommendations" in report
        assert "detailed_analyses" in report
        
        # Check summary
        summary = report["summary"]
        assert summary["total_failures"] == 2
        assert summary["unique_categories"] >= 2
        
        # Check patterns
        patterns = report["failure_patterns"]
        assert len(patterns) >= 2
        
        # Check detailed analyses
        analyses = report["detailed_analyses"]
        assert len(analyses) == 2
        assert all("test_case_id" in analysis for analysis in analyses)
    
    def test_get_similar_failures(self, temp_project_dir):
        """Test finding similar failures."""
        analyzer = FailureAnalyzer()
        
        # Create test cases with similar and different failures
        similar_test1 = TestCase(
            id="similar_1", name="similar_1",
            location=TestLocation(file_path=str(temp_project_dir / "test1.py")),
            metadata=TestMetadata(), framework=TestFramework.PYTEST
        )
        similar_test1.status = TestStatus.FAILED
        similar_test1.error_message = "assert 1 == 2"
        
        similar_test2 = TestCase(
            id="similar_2", name="similar_2",
            location=TestLocation(file_path=str(temp_project_dir / "test2.py")),
            metadata=TestMetadata(), framework=TestFramework.PYTEST
        )
        similar_test2.status = TestStatus.FAILED
        similar_test2.error_message = "assert 3 == 4"
        
        different_test = TestCase(
            id="different", name="different",
            location=TestLocation(file_path=str(temp_project_dir / "test3.py")),
            metadata=TestMetadata(), framework=TestFramework.PYTEST
        )
        different_test.status = TestStatus.ERROR
        different_test.error_message = "ImportError: Cannot import module"
        
        all_tests = [similar_test1, similar_test2, different_test]
        
        # Find similar failures to similar_test1
        similar_failures = analyzer.get_similar_failures(similar_test1, all_tests)
        
        # Should find similar_test2 but not different_test
        similar_ids = [test.id for test in similar_failures]
        assert "similar_2" in similar_ids
        assert "different" not in similar_ids
    
    def test_extract_code_context(self, temp_project_dir):
        """Test extracting code context from failures."""
        analyzer = FailureAnalyzer()
        
        # Create actual test file with content
        test_file = temp_project_dir / "test_context.py"
        test_file.write_text('''
def test_context_example():
    """Test that should fail for context extraction."""
    x = 5
    y = 10
    result = x + y
    assert result == 20  # This will fail
    
def helper_function():
    return "helper"
''')
        
        test_case = TestCase(
            id="test_context_example",
            name="test_context_example",
            location=TestLocation(
                file_path=str(test_file),
                function_name="test_context_example",
                line_number=7
            ),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        test_case.status = TestStatus.FAILED
        test_case.error_message = "assert 15 == 20"
        
        # Extract code context
        context = analyzer.extract_code_context(test_case)
        
        assert "code_snippets" in context
        assert "relevant_functions" in context
        assert "variables" in context
        
        # Should extract the failing line and surrounding context
        code_snippets = context["code_snippets"]
        assert len(code_snippets) > 0
        assert any("assert result == 20" in snippet for snippet in code_snippets)
    
    def test_suggest_fixes_for_category(self):
        """Test generating fix suggestions for different failure categories."""
        analyzer = FailureAnalyzer()
        
        # Test assertion error suggestions
        assert_fixes = analyzer.suggest_fixes_for_category("assertion_error", "assert 1 == 2")
        assert len(assert_fixes) > 0
        assert any("expected" in fix.lower() or "actual" in fix.lower() for fix in assert_fixes)
        
        # Test import error suggestions
        import_fixes = analyzer.suggest_fixes_for_category("import_error", "ModuleNotFoundError: No module named 'foo'")
        assert len(import_fixes) > 0
        assert any("install" in fix.lower() or "dependency" in fix.lower() for fix in import_fixes)
        
        # Test type error suggestions
        type_fixes = analyzer.suggest_fixes_for_category("type_error", "TypeError: unsupported operand")
        assert len(type_fixes) > 0
        assert any("type" in fix.lower() or "convert" in fix.lower() for fix in type_fixes)
    
    def test_calculate_failure_trends(self, temp_project_dir):
        """Test calculating failure trends over time."""
        analyzer = FailureAnalyzer()
        
        # Create test cases with timestamps
        test_cases = []
        for i in range(5):
            test_case = TestCase(
                id=f"test_trend_{i}",
                name=f"test_trend_{i}",
                location=TestLocation(file_path=str(temp_project_dir / f"test_{i}.py")),
                metadata=TestMetadata(),
                framework=TestFramework.PYTEST
            )
            test_case.status = TestStatus.FAILED
            test_case.error_message = "assert False"
            test_case.start_time = datetime.now()
            test_cases.append(test_case)
        
        # Calculate trends
        trends = analyzer.calculate_failure_trends(test_cases)
        
        assert "total_failures" in trends
        assert "failure_rate" in trends
        assert "categories_over_time" in trends
        assert "most_common_failures" in trends
        
        # Check basic calculations
        assert trends["total_failures"] == 5
        assert "assertion_error" in trends["most_common_failures"]
    
    def test_analyze_failure_with_real_traceback(self, temp_project_dir):
        """Test analyzing failure with realistic Python traceback."""
        analyzer = FailureAnalyzer()
        
        test_case = TestCase(
            id="test_real_traceback",
            name="test_real_traceback",
            location=TestLocation(file_path=str(temp_project_dir / "test_real.py")),
            metadata=TestMetadata(),
            framework=TestFramework.PYTEST
        )
        
        # Real-looking traceback
        test_case.status = TestStatus.FAILED
        test_case.error_message = "IndexError: list index out of range"
        test_case.traceback = '''
Traceback (most recent call last):
  File "test_real.py", line 15, in test_real_traceback
    result = my_list[5]
IndexError: list index out of range
        '''
        
        analysis = analyzer.analyze_failure(test_case)
        
        assert analysis.failure_category == "index_error"
        assert analysis.confidence_score > 0.8
        
        # Should extract relevant code snippets
        assert len(analysis.code_snippets) > 0
        assert any("my_list[5]" in snippet for snippet in analysis.code_snippets)
        
        # Should suggest index-related fixes
        fixes_text = " ".join(analysis.suggested_fixes).lower()
        assert any(keyword in fixes_text for keyword in ["index", "range", "bounds", "length"])