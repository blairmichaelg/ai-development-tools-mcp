"""
Quality Analyzer - Comprehensive code quality analysis using multiple tools.

Extracted from analyze_code_quality function in tools.py to reduce complexity.
"""

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Any, List, Optional
from .base_analyzer import BaseAnalyzer
from ..core.cache import cache
from ..core.errors import handle_error, AnalysisError, ErrorCode, create_success_response


class QualityAnalyzer(BaseAnalyzer):
    """Comprehensive code quality analysis using multiple tools."""
    
    def __init__(self):
        super().__init__("quality")
    
    @handle_error
    @cache(ttl=1800)  # Cache for 30 minutes
    def analyze_quality(self, file_path: str, tools: Optional[List[str]] = None) -> str:
        """
        Comprehensive code quality analysis using multiple tools.
        
        Args:
            file_path: Path to Python file to analyze
            tools: List of tools to use (flake8, pylint, mypy, bandit)
        
        Returns:
            JSON string with quality analysis results
        """
        self.validate_file_path(file_path)
        
        if tools is None:
            tools = ["flake8", "pylint", "mypy", "bandit"]
        
        results = {
            "file": file_path,
            "tools_used": tools,
            "issues": [],
            "summary": {
                "total_issues": 0,
                "by_severity": {},
                "by_tool": {}
            }
        }
        
        # Run tools sequentially to avoid threading issues in MCP context
        self.logger.info(f"Starting quality analysis with {len(tools)} tools", 
                        file_path=file_path, tools=tools)
        
        for tool in tools:
            try:
                if tool == "flake8":
                    result = self._run_tool_safely(
                        ["python", "-m", "flake8", "--format=json", file_path]
                    )
                elif tool == "pylint":
                    result = self._run_tool_safely(
                        ["python", "-m", "pylint", "--output-format=json", file_path]
                    )
                elif tool == "bandit":
                    result = self._run_tool_safely(
                        ["python", "-m", "bandit", "-f", "json", file_path]
                    )
                elif tool == "mypy" and file_path.endswith('.py'):
                    result = self._run_tool_safely(
                        ["python", "-m", "mypy", "--output-format", "json", file_path]
                    )
                else:
                    continue
                
                self._process_tool_result(results, tool, result, file_path)
            except Exception as e:
                results["issues"].append({
                    "tool": tool,
                    "error": f"Tool execution failed: {str(e)}"
                })
        
        # Generate summary
        self._generate_summary(results)
        
        self.logger.info(f"Quality analysis completed", 
                        file_path=file_path,
                        total_issues=results["summary"]["total_issues"],
                        tools_used=len(tools))
        
        return create_success_response(results, "Quality analysis completed successfully")
    
    def _process_tool_result(self, results: Dict[str, Any], tool: str, result: Dict[str, Any], file_path: str) -> None:
        """Process result from a specific tool."""
        # Don't return early for non-zero exit codes - many tools return 1 when they find issues
        if not result["stdout"]:
            return
        
        try:
            if tool == "flake8":
                self._process_flake8_result(results, result, file_path)
            elif tool == "pylint":
                self._process_pylint_result(results, result)
            elif tool == "bandit":
                self._process_bandit_result(results, result)
            elif tool == "mypy":
                self._process_mypy_result(results, result)
        except json.JSONDecodeError:
            results["issues"].append({
                "tool": tool,
                "error": "Failed to parse tool output as JSON"
            })
    
    def _process_flake8_result(self, results: Dict[str, Any], result: Dict[str, Any], file_path: str) -> None:
        """Process flake8 JSON output."""
        data = json.loads(result["stdout"])
        # flake8 JSON format: {"filename": [{"code": "E302", "line_number": 4, ...}, ...]}
        for filename, issues in data.items():
            for item in issues:
                results["issues"].append({
                    "tool": "flake8",
                    "file": item.get("filename", file_path),
                    "line": item.get("line_number"),
                    "column": item.get("column_number"), 
                    "code": item.get("code"),
                    "message": item.get("text"),
                    "severity": "warning"
                })
    
    def _process_pylint_result(self, results: Dict[str, Any], result: Dict[str, Any]) -> None:
        """Process pylint JSON output."""
        data = json.loads(result["stdout"])
        for item in data:
            results["issues"].append({
                "tool": "pylint",
                "file": item.get("path"),
                "line": item.get("line"),
                "column": item.get("column"),
                "code": item.get("message-id"),
                "message": item.get("message"),
                "severity": item.get("type", "info").lower()
            })
    
    def _process_bandit_result(self, results: Dict[str, Any], result: Dict[str, Any]) -> None:
        """Process bandit JSON output."""
        data = json.loads(result["stdout"])
        for issue in data.get("results", []):
            results["issues"].append({
                "tool": "bandit",
                "file": issue.get("filename"),
                "line": issue.get("line_number"),
                "code": issue.get("test_id"),
                "message": issue.get("issue_text"),
                "severity": issue.get("issue_severity", "medium").lower()
            })
    
    def _process_mypy_result(self, results: Dict[str, Any], result: Dict[str, Any]) -> None:
        """Process mypy JSON output."""
        data = json.loads(result["stdout"])
        for item in data:
            results["issues"].append({
                "tool": "mypy",
                "file": item.get("file"),
                "line": item.get("line"),
                "column": item.get("column"),
                "code": item.get("code"),
                "message": item.get("message"),
                "severity": item.get("severity", "error").lower()
            })
    
    def _generate_summary(self, results: Dict[str, Any]) -> None:
        """Generate summary statistics."""
        valid_issues = [i for i in results["issues"] if "error" not in i]
        results["summary"]["total_issues"] = len(valid_issues)
        
        # Count by severity
        severity_counts = {}
        tool_counts = {}
        
        for issue in valid_issues:
            if "severity" in issue:
                severity = issue["severity"]
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
            
            if "tool" in issue:
                tool = issue["tool"]
                tool_counts[tool] = tool_counts.get(tool, 0) + 1
        
        results["summary"]["by_severity"] = severity_counts
        results["summary"]["by_tool"] = tool_counts