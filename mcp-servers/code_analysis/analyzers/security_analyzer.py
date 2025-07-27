"""
Security Analyzer - Code security vulnerability analysis.

Extracted from analyze_security_issues function in tools.py to reduce complexity.
"""

import json
import re
from typing import Dict, Any, List
from .base_analyzer import BaseAnalyzer
from ..core.cache import cache
from ..core.errors import handle_error, create_success_response


class SecurityAnalyzer(BaseAnalyzer):
    """Analyze code for security vulnerabilities using bandit and custom checks."""
    
    def __init__(self):
        super().__init__("security")
    
    @handle_error
    @cache(ttl=3600)  # Cache for 1 hour
    def analyze_security_issues(self, file_path: str) -> str:
        """
        Analyze code for security vulnerabilities using bandit and custom checks.
        
        Args:
            file_path: Path to Python file to analyze
            
        Returns:
            JSON string with security analysis results
        """
        self.validate_file_path(file_path)
        
        security_results = {
            "file": file_path,
            "security_issues": [],
            "summary": {
                "total_issues": 0,
                "high_severity": 0,
                "medium_severity": 0,
                "low_severity": 0
            }
        }
        
        try:
            # Run bandit security analysis
            result = self._run_tool_safely(["python", "-m", "bandit", "-f", "json", file_path])
            
            if result["success"] and result["stdout"]:
                try:
                    bandit_data = json.loads(result["stdout"])
                    for issue in bandit_data.get("results", []):
                        severity = issue.get("issue_severity", "medium").lower()
                        security_results["security_issues"].append({
                            "tool": "bandit",
                            "test_id": issue.get("test_id"),
                            "test_name": issue.get("test_name"),
                            "line": issue.get("line_number"),
                            "code": issue.get("code"),
                            "message": issue.get("issue_text"),
                            "severity": severity,
                            "confidence": issue.get("issue_confidence", "medium").lower()
                        })
                        
                        # Update summary
                        security_results["summary"]["total_issues"] += 1
                        if severity == "high":
                            security_results["summary"]["high_severity"] += 1
                        elif severity == "medium":
                            security_results["summary"]["medium_severity"] += 1
                        else:
                            security_results["summary"]["low_severity"] += 1
                            
                except json.JSONDecodeError:
                    security_results["security_issues"].append({
                        "error": "Could not parse bandit output"
                    })
            
            # Add custom security checks
            code = self._read_file_safely(file_path)
            custom_issues = self._check_custom_security_patterns(code)
            security_results["security_issues"].extend(custom_issues)
            
            # Update summary with custom issues
            for issue in custom_issues:
                security_results["summary"]["total_issues"] += 1
                severity = issue.get("severity", "medium")
                if severity == "high":
                    security_results["summary"]["high_severity"] += 1
                elif severity == "medium":
                    security_results["summary"]["medium_severity"] += 1
                else:
                    security_results["summary"]["low_severity"] += 1
            
            self.logger.info(f"Security analysis completed",
                           file_path=file_path,
                           total_issues=security_results["summary"]["total_issues"],
                           high_issues=security_results["summary"]["high_severity"])
            
            return create_success_response(security_results, "Security analysis completed successfully")
            
        except Exception as e:
            return json.dumps({"error": f"Security analysis failed: {str(e)}"})
    
    def _check_custom_security_patterns(self, code: str) -> List[Dict[str, Any]]:
        """Check for common security anti-patterns."""
        issues = []
        lines = code.split('\n')
        
        patterns = [
            (r'eval\s*\(', "Use of eval() can be dangerous", "high"),
            (r'exec\s*\(', "Use of exec() can be dangerous", "high"), 
            (r'subprocess\.call\s*\(.*shell\s*=\s*True', "Shell injection risk", "high"),
            (r'password\s*=\s*["\']', "Hardcoded password detected", "medium"),
            (r'api_key\s*=\s*["\']', "Hardcoded API key detected", "medium"),
            (r'pickle\.loads?\s*\(', "Pickle deserialization can be unsafe", "medium"),
            (r'yaml\.load\s*\(', "Use yaml.safe_load() instead", "medium"),
            (r'random\.random\s*\(', "Use secrets module for cryptographic operations", "low")
        ]
        
        for i, line in enumerate(lines, 1):
            for pattern, message, severity in patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    issues.append({
                        "tool": "custom_security_check",
                        "line": i,
                        "message": message,
                        "severity": severity,
                        "code": line.strip()
                    })
        
        return issues