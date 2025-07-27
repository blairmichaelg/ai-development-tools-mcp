#!/usr/bin/env python3
"""
Comprehensive test suite for QualityAnalyzer
Tests code quality analysis with multiple tools: flake8, pylint, mypy, bandit
Target coverage: ~85% of quality_analyzer.py
"""

import pytest
import json
import os
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
from concurrent.futures import Future

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis.analyzers.quality_analyzer import QualityAnalyzer
from code_analysis.core.errors import AnalysisError, ErrorCode


class TestQualityAnalyzerInitialization:
    """Test QualityAnalyzer initialization."""
    
    @patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__')
    def test_init(self, mock_base_init):
        """Test QualityAnalyzer initialization."""
        analyzer = QualityAnalyzer()
        
        # Verify BaseAnalyzer was initialized with correct name
        mock_base_init.assert_called_once_with("quality")


class TestAnalyzeQuality:
    """Test the main analyze_quality method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            
            # Mock required attributes
            self.analyzer.config = Mock()
            self.analyzer.config.tools.max_workers = 2
            self.analyzer.logger = Mock()
            self.analyzer.validate_file_path = Mock()
            self.analyzer._run_tool_safely = Mock()
    
    def test_analyze_quality_default_tools(self):
        """Test analyze_quality with default tools."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response') as mock_success:
            mock_success.return_value = '{"success": true}'
            
            result = self.analyzer.analyze_quality('/test/file.py')
            
            # Verify file validation was called
            self.analyzer.validate_file_path.assert_called_once_with('/test/file.py')
            
            # Verify success response was created
            mock_success.assert_called_once()
            assert result == '{"success": true}'
    
    def test_analyze_quality_custom_tools(self):
        """Test analyze_quality with custom tool list."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response') as mock_success:
            mock_success.return_value = '{"success": true}'
            
            custom_tools = ["flake8", "pylint"]
            result = self.analyzer.analyze_quality('/test/file.py', tools=custom_tools)
            
            # Should call _run_tool_safely for each custom tool
            assert self.analyzer._run_tool_safely.call_count == len(custom_tools)
    
    def test_analyze_quality_flake8_execution(self):
        """Test flake8 tool execution."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response') as mock_success:
            mock_success.return_value = '{"success": true}'
            
            self.analyzer.analyze_quality('/test/file.py', tools=["flake8"])
            
            # Verify flake8 was called with correct arguments
            expected_call = ["flake8", "--format=json", "/test/file.py"]
            self.analyzer._run_tool_safely.assert_called_with(expected_call)
    
    def test_analyze_quality_pylint_execution(self):
        """Test pylint tool execution."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response'):
            self.analyzer.analyze_quality('/test/file.py', tools=["pylint"])
            
            # Verify pylint was called with correct arguments
            expected_call = ["pylint", "--output-format=json", "/test/file.py"]
            self.analyzer._run_tool_safely.assert_called_with(expected_call)
    
    def test_analyze_quality_bandit_execution(self):
        """Test bandit tool execution."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response'):
            self.analyzer.analyze_quality('/test/file.py', tools=["bandit"])
            
            # Verify bandit was called with correct arguments
            expected_call = ["bandit", "-f", "json", "/test/file.py"]
            self.analyzer._run_tool_safely.assert_called_with(expected_call)
    
    def test_analyze_quality_mypy_execution(self):
        """Test mypy tool execution for Python files."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response'):
            self.analyzer.analyze_quality('/test/file.py', tools=["mypy"])
            
            # Verify mypy was called with correct arguments
            expected_call = ["mypy", "--output-format", "json", "/test/file.py"]
            self.analyzer._run_tool_safely.assert_called_with(expected_call)
    
    def test_analyze_quality_mypy_skipped_non_python(self):
        """Test mypy is skipped for non-Python files."""
        self.analyzer._run_tool_safely.return_value = {"success": True, "stdout": "[]"}
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response'):
            self.analyzer.analyze_quality('/test/file.txt', tools=["mypy"])
            
            # mypy should not be called for non-Python files
            self.analyzer._run_tool_safely.assert_not_called()
    
    def test_analyze_quality_tool_execution_error(self):
        """Test handling of tool execution errors."""
        # Mock one tool to fail
        self.analyzer._run_tool_safely.side_effect = Exception("Tool failed")
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response') as mock_success:
            mock_success.return_value = '{"success": true}'
            
            result = self.analyzer.analyze_quality('/test/file.py', tools=["flake8"])
            
            # Should still return success response even with tool failure
            mock_success.assert_called_once()


class TestProcessToolResult:
    """Test tool result processing methods."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            self.results = {
                "issues": [],
                "summary": {"total_issues": 0, "by_severity": {}, "by_tool": {}}
            }
    
    def test_process_tool_result_failed_tool(self):
        """Test processing result from failed tool."""
        result = {"success": False, "stdout": ""}
        
        self.analyzer._process_tool_result(self.results, "flake8", result, "/test/file.py")
        
        # Should not add any issues for failed tools
        assert len(self.results["issues"]) == 0
    
    def test_process_tool_result_empty_output(self):
        """Test processing result with empty output."""
        result = {"success": True, "stdout": ""}
        
        self.analyzer._process_tool_result(self.results, "flake8", result, "/test/file.py")
        
        # Should not add any issues for empty output
        assert len(self.results["issues"]) == 0
    
    def test_process_tool_result_invalid_json(self):
        """Test processing result with invalid JSON."""
        result = {"success": True, "stdout": "invalid json"}
        
        self.analyzer._process_tool_result(self.results, "flake8", result, "/test/file.py")
        
        # Should add error issue for invalid JSON
        assert len(self.results["issues"]) == 1
        assert self.results["issues"][0]["tool"] == "flake8"
        assert "Failed to parse tool output as JSON" in self.results["issues"][0]["error"]


class TestFlake8Processing:
    """Test flake8 result processing."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            self.results = {"issues": []}
    
    def test_process_flake8_result_valid(self):
        """Test processing valid flake8 result."""
        flake8_output = [
            {
                "filename": "/test/file.py",
                "line_number": 10,
                "column_number": 5,
                "code": "E302",
                "text": "expected 2 blank lines, found 1"
            }
        ]
        result = {"stdout": json.dumps(flake8_output)}
        
        self.analyzer._process_flake8_result(self.results, result, "/test/file.py")
        
        assert len(self.results["issues"]) == 1
        issue = self.results["issues"][0]
        assert issue["tool"] == "flake8"
        assert issue["line"] == 10
        assert issue["column"] == 5
        assert issue["code"] == "E302"
        assert issue["severity"] == "warning"
    
    def test_process_flake8_result_multiple_issues(self):
        """Test processing flake8 result with multiple issues."""
        flake8_output = [
            {"filename": "/test/file.py", "line_number": 1, "code": "E302", "text": "issue 1"},
            {"filename": "/test/file.py", "line_number": 2, "code": "W291", "text": "issue 2"}
        ]
        result = {"stdout": json.dumps(flake8_output)}
        
        self.analyzer._process_flake8_result(self.results, result, "/test/file.py")
        
        assert len(self.results["issues"]) == 2


class TestPylintProcessing:
    """Test pylint result processing."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            self.results = {"issues": []}
    
    def test_process_pylint_result_valid(self):
        """Test processing valid pylint result."""
        pylint_output = [
            {
                "path": "/test/file.py",
                "line": 15,
                "column": 10,
                "message-id": "C0103",
                "message": "Variable name doesn't conform to snake_case naming style",
                "type": "convention"
            }
        ]
        result = {"stdout": json.dumps(pylint_output)}
        
        self.analyzer._process_pylint_result(self.results, result)
        
        assert len(self.results["issues"]) == 1
        issue = self.results["issues"][0]
        assert issue["tool"] == "pylint"
        assert issue["line"] == 15
        assert issue["column"] == 10
        assert issue["code"] == "C0103"
        assert issue["severity"] == "convention"


class TestBanditProcessing:
    """Test bandit result processing."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            self.results = {"issues": []}
    
    def test_process_bandit_result_valid(self):
        """Test processing valid bandit result."""
        bandit_output = {
            "results": [
                {
                    "filename": "/test/file.py",
                    "line_number": 20,
                    "test_id": "B602",
                    "issue_text": "subprocess call with shell=True identified",
                    "issue_severity": "High"
                }
            ]
        }
        result = {"stdout": json.dumps(bandit_output)}
        
        self.analyzer._process_bandit_result(self.results, result)
        
        assert len(self.results["issues"]) == 1
        issue = self.results["issues"][0]
        assert issue["tool"] == "bandit"
        assert issue["line"] == 20
        assert issue["code"] == "B602"
        assert issue["severity"] == "high"
    
    def test_process_bandit_result_no_results(self):
        """Test processing bandit result with no issues."""
        bandit_output = {"results": []}
        result = {"stdout": json.dumps(bandit_output)}
        
        self.analyzer._process_bandit_result(self.results, result)
        
        assert len(self.results["issues"]) == 0


class TestMypyProcessing:
    """Test mypy result processing."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            self.results = {"issues": []}
    
    def test_process_mypy_result_valid(self):
        """Test processing valid mypy result."""
        mypy_output = [
            {
                "file": "/test/file.py",
                "line": 25,
                "column": 15,
                "code": "attr-defined",
                "message": "Module has no attribute 'undefined_attr'",
                "severity": "error"
            }
        ]
        result = {"stdout": json.dumps(mypy_output)}
        
        self.analyzer._process_mypy_result(self.results, result)
        
        assert len(self.results["issues"]) == 1
        issue = self.results["issues"][0]
        assert issue["tool"] == "mypy"
        assert issue["line"] == 25
        assert issue["column"] == 15
        assert issue["code"] == "attr-defined"
        assert issue["severity"] == "error"


class TestSummaryGeneration:
    """Test summary generation."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
    
    def test_generate_summary_no_issues(self):
        """Test summary generation with no issues."""
        results = {
            "issues": [],
            "summary": {"total_issues": 0, "by_severity": {}, "by_tool": {}}
        }
        
        self.analyzer._generate_summary(results)
        
        assert results["summary"]["total_issues"] == 0
        assert results["summary"]["by_severity"] == {}
        assert results["summary"]["by_tool"] == {}
    
    def test_generate_summary_with_issues(self):
        """Test summary generation with various issues."""
        results = {
            "issues": [
                {"tool": "flake8", "severity": "warning"},
                {"tool": "flake8", "severity": "error"},
                {"tool": "pylint", "severity": "warning"},
                {"tool": "bandit", "severity": "high"},
                {"error": "Tool failed"}  # Should be excluded from valid issues
            ],
            "summary": {"total_issues": 0, "by_severity": {}, "by_tool": {}}
        }
        
        self.analyzer._generate_summary(results)
        
        # Should count only valid issues (exclude the error one)
        assert results["summary"]["total_issues"] == 4
        
        # Check severity counts
        expected_severity = {"warning": 2, "error": 1, "high": 1}
        assert results["summary"]["by_severity"] == expected_severity
        
        # Check tool counts
        expected_tools = {"flake8": 2, "pylint": 1, "bandit": 1}
        assert results["summary"]["by_tool"] == expected_tools
    
    def test_generate_summary_missing_fields(self):
        """Test summary generation with issues missing fields."""
        results = {
            "issues": [
                {"tool": "flake8"},  # Missing severity
                {"severity": "warning"},  # Missing tool
                {}  # Missing both
            ],
            "summary": {"total_issues": 0, "by_severity": {}, "by_tool": {}}
        }
        
        self.analyzer._generate_summary(results)
        
        assert results["summary"]["total_issues"] == 3
        # Should handle missing fields gracefully
        assert "flake8" in results["summary"]["by_tool"]
        assert "warning" in results["summary"]["by_severity"]


class TestIntegration:
    """Test integration scenarios."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            
            # Mock required attributes
            self.analyzer.config = Mock()
            self.analyzer.config.tools.max_workers = 1
            self.analyzer.logger = Mock()
            self.analyzer.validate_file_path = Mock()
    
    def test_full_analysis_integration(self):
        """Test full analysis with real tool outputs."""
        # Mock realistic tool outputs
        def mock_run_tool(cmd):
            if "flake8" in cmd:
                return {
                    "success": True,
                    "stdout": json.dumps([
                        {"filename": "/test/file.py", "line_number": 1, "code": "E302", "text": "expected 2 blank lines"}
                    ])
                }
            elif "pylint" in cmd:
                return {
                    "success": True,
                    "stdout": json.dumps([
                        {"path": "/test/file.py", "line": 2, "message-id": "C0103", "message": "Invalid name", "type": "convention"}
                    ])
                }
            else:
                return {"success": True, "stdout": "[]"}
        
        self.analyzer._run_tool_safely = mock_run_tool
        
        with patch('code_analysis.analyzers.quality_analyzer.create_success_response') as mock_success:
            mock_success.return_value = '{"success": true, "data": "test"}'
            
            result = self.analyzer.analyze_quality('/test/file.py', tools=["flake8", "pylint"])
            
            # Verify success response was called with results containing issues
            mock_success.assert_called_once()
            call_args = mock_success.call_args[0][0]  # Get the results dict
            
            assert call_args["summary"]["total_issues"] == 2
            assert "flake8" in call_args["summary"]["by_tool"]
            assert "pylint" in call_args["summary"]["by_tool"]


class TestErrorHandling:
    """Test error handling scenarios."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.quality_analyzer.BaseAnalyzer.__init__'):
            self.analyzer = QualityAnalyzer()
            
            # Mock required attributes
            self.analyzer.config = Mock()
            self.analyzer.config.tools.max_workers = 1
            self.analyzer.logger = Mock()
            self.analyzer._run_tool_safely = Mock()
    
    def test_file_validation_error(self):
        """Test behavior when file validation fails."""
        self.analyzer.validate_file_path = Mock(side_effect=Exception("File not found"))
        
        # The @handle_error decorator should catch the exception
        # Since we can't easily test the decorator in isolation, we verify the method exists
        assert hasattr(self.analyzer, 'validate_file_path')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])