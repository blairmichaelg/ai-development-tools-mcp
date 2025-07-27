#!/usr/bin/env python3
"""
Comprehensive test suite for SecurityAnalyzer
Tests security vulnerability analysis including bandit integration and custom checks
Target coverage: ~90% of security_analyzer.py (54 statements)
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis.analyzers.security_analyzer import SecurityAnalyzer


class TestSecurityAnalyzerInitialization:
    """Test SecurityAnalyzer initialization."""
    
    @patch('code_analysis.analyzers.security_analyzer.BaseAnalyzer.__init__')
    def test_init(self, mock_base_init):
        """Test SecurityAnalyzer initialization."""
        mock_base_init.return_value = None
        analyzer = SecurityAnalyzer()
        
        # Verify BaseAnalyzer was initialized with "security" name
        mock_base_init.assert_called_once_with("security")


class TestAnalyzeSecurityIssues:
    """Test the main analyze_security_issues method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.security_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = SecurityAnalyzer()
            
            # Mock required attributes
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
            self.analyzer._run_tool_safely = Mock()
            self.analyzer.logger = Mock()
    
    @patch('code_analysis.analyzers.security_analyzer.create_success_response')
    def test_analyze_security_issues_no_issues(self, mock_success_response):
        """Test analyze_security_issues with code that has no security issues."""
        clean_code = '''
def calculate_sum(a, b):
    """Calculate sum of two numbers."""
    return a + b

def greet(name):
    return f"Hello, {name}!"
'''
        self.analyzer._read_file_safely.return_value = clean_code
        self.analyzer._run_tool_safely.return_value = {
            "success": True,
            "stdout": '{"results": []}'
        }
        mock_success_response.return_value = json.dumps({"success": True})
        
        result = self.analyzer.analyze_security_issues('/test/clean.py')
        
        # Verify file validation was called
        self.analyzer.validate_file_path.assert_called_once_with('/test/clean.py')
        
        # Verify bandit was called
        self.analyzer._run_tool_safely.assert_called_once_with(["bandit", "-f", "json", '/test/clean.py'])
        
        # Verify success response was created
        mock_success_response.assert_called_once()
        call_args = mock_success_response.call_args[0]
        security_results = call_args[0]
        
        assert security_results['file'] == '/test/clean.py'
        assert security_results['security_issues'] == []
        assert security_results['summary']['total_issues'] == 0
        assert security_results['summary']['high_severity'] == 0
    
    @patch('code_analysis.analyzers.security_analyzer.create_success_response')
    def test_analyze_security_issues_with_bandit_results(self, mock_success_response):
        """Test analyze_security_issues with bandit finding issues."""
        test_code = 'import os'
        bandit_output = {
            "results": [
                {
                    "test_id": "B102",
                    "test_name": "exec_used",
                    "line_number": 5,
                    "code": "exec(user_input)",
                    "issue_text": "Use of exec detected",
                    "issue_severity": "High",
                    "issue_confidence": "High"
                },
                {
                    "test_id": "B301",
                    "test_name": "pickle_load",
                    "line_number": 10,
                    "code": "pickle.load(file)",
                    "issue_text": "Pickle usage detected",
                    "issue_severity": "Medium",
                    "issue_confidence": "Medium"
                }
            ]
        }
        
        self.analyzer._read_file_safely.return_value = test_code
        self.analyzer._run_tool_safely.return_value = {
            "success": True,
            "stdout": json.dumps(bandit_output)
        }
        mock_success_response.return_value = json.dumps({"success": True})
        
        result = self.analyzer.analyze_security_issues('/test/vulnerable.py')
        
        # Verify bandit results were processed
        mock_success_response.assert_called_once()
        call_args = mock_success_response.call_args[0]
        security_results = call_args[0]
        
        assert len(security_results['security_issues']) >= 2  # At least bandit issues
        
        # Check first bandit issue
        bandit_issues = [issue for issue in security_results['security_issues'] if issue.get('tool') == 'bandit']
        assert len(bandit_issues) == 2
        
        high_issue = next(issue for issue in bandit_issues if issue['severity'] == 'high')
        assert high_issue['test_id'] == 'B102'
        assert high_issue['line'] == 5
        assert high_issue['message'] == 'Use of exec detected'
        
        # Check summary counts
        assert security_results['summary']['total_issues'] >= 2
        assert security_results['summary']['high_severity'] >= 1
        assert security_results['summary']['medium_severity'] >= 1
    
    @patch('code_analysis.analyzers.security_analyzer.create_success_response')
    def test_analyze_security_issues_bandit_json_error(self, mock_success_response):
        """Test analyze_security_issues when bandit returns invalid JSON."""
        test_code = 'import os'
        
        self.analyzer._read_file_safely.return_value = test_code
        self.analyzer._run_tool_safely.return_value = {
            "success": True,
            "stdout": "invalid json output"
        }
        mock_success_response.return_value = json.dumps({"success": True})
        
        result = self.analyzer.analyze_security_issues('/test/file.py')
        
        # Verify error handling for invalid JSON
        mock_success_response.assert_called_once()
        call_args = mock_success_response.call_args[0]
        security_results = call_args[0]
        
        # Should have an error issue for JSON parsing failure
        error_issues = [issue for issue in security_results['security_issues'] if 'error' in issue]
        assert len(error_issues) == 1
        assert 'Could not parse bandit output' in error_issues[0]['error']
    
    @patch('code_analysis.analyzers.security_analyzer.create_success_response')
    def test_analyze_security_issues_bandit_failure(self, mock_success_response):
        """Test analyze_security_issues when bandit command fails."""
        test_code = 'import os'
        
        self.analyzer._read_file_safely.return_value = test_code
        self.analyzer._run_tool_safely.return_value = {
            "success": False,
            "error": "Bandit command failed"
        }
        mock_success_response.return_value = json.dumps({"success": True})
        
        result = self.analyzer.analyze_security_issues('/test/file.py')
        
        # Should still complete analysis with custom checks
        mock_success_response.assert_called_once()
        call_args = mock_success_response.call_args[0]
        security_results = call_args[0]
        
        # Should have security results structure
        assert 'security_issues' in security_results
        assert 'summary' in security_results
    
    def test_analyze_security_issues_exception_handling(self):
        """Test analyze_security_issues when an exception occurs."""
        self.analyzer._run_tool_safely.side_effect = Exception("Tool execution failed")
        
        result = self.analyzer.analyze_security_issues('/test/file.py')
        
        # Should return error JSON
        error_result = json.loads(result)
        assert 'error' in error_result
        assert 'Security analysis failed' in error_result['error']


class TestCustomSecurityChecks:
    """Test custom security pattern detection."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.security_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = SecurityAnalyzer()
    
    def test_check_custom_security_patterns_eval_exec(self):
        """Test detection of eval and exec usage."""
        dangerous_code = '''
user_input = input("Enter code: ")
eval(user_input)
exec(user_input)
result = eval("2 + 2")
'''
        issues = self.analyzer._check_custom_security_patterns(dangerous_code)
        
        # Should detect eval and exec usage
        eval_issues = [issue for issue in issues if 'eval()' in issue['message']]
        exec_issues = [issue for issue in issues if 'exec()' in issue['message']]
        
        assert len(eval_issues) == 2  # Two eval() calls
        assert len(exec_issues) == 1   # One exec() call
        
        # Check severity
        for issue in eval_issues + exec_issues:
            assert issue['severity'] == 'high'
            assert issue['tool'] == 'custom_security_check'
    
    def test_check_custom_security_patterns_subprocess_shell(self):
        """Test detection of subprocess shell injection risks."""
        shell_code = '''
import subprocess
subprocess.call("ls -la", shell=True)
subprocess.call(['ls', '-la'])  # Safe version
result = subprocess.call(user_command, shell=True)
'''
        issues = self.analyzer._check_custom_security_patterns(shell_code)
        
        # Should detect shell=True usage
        shell_issues = [issue for issue in issues if 'Shell injection' in issue['message']]
        assert len(shell_issues) == 2  # Two shell=True calls
        
        for issue in shell_issues:
            assert issue['severity'] == 'high'
    
    def test_check_custom_security_patterns_hardcoded_secrets(self):
        """Test detection of hardcoded passwords and API keys."""
        secret_code = '''
password = "secret123"
api_key = "sk-1234567890abcdef"
DATABASE_PASSWORD = "admin"
API_KEY = "token_abcdef"
safe_var = get_password_from_env()
'''
        issues = self.analyzer._check_custom_security_patterns(secret_code)
        
        # Should detect hardcoded secrets
        password_issues = [issue for issue in issues if 'password' in issue['message'].lower()]
        api_issues = [issue for issue in issues if 'api key' in issue['message'].lower()]
        
        assert len(password_issues) >= 1  # At least one password
        assert len(api_issues) >= 1      # At least one API key
        
        for issue in password_issues + api_issues:
            assert issue['severity'] == 'medium'
    
    def test_check_custom_security_patterns_pickle_yaml(self):
        """Test detection of unsafe pickle and yaml usage."""
        unsafe_code = '''
import pickle
import yaml

data = pickle.load(file)
config = yaml.load(config_file)
pickle.loads(data_bytes)
safe_config = yaml.safe_load(config_file)  # This is safe
'''
        issues = self.analyzer._check_custom_security_patterns(unsafe_code)
        
        # Should detect unsafe pickle and yaml usage
        pickle_issues = [issue for issue in issues if 'Pickle' in issue['message']]
        yaml_issues = [issue for issue in issues if 'yaml.safe_load' in issue['message']]
        
        assert len(pickle_issues) == 2  # pickle.load and pickle.loads
        assert len(yaml_issues) == 1    # yaml.load (not yaml.safe_load)
        
        for issue in pickle_issues + yaml_issues:
            assert issue['severity'] == 'medium'
    
    def test_check_custom_security_patterns_random_usage(self):
        """Test detection of insecure random usage."""
        random_code = '''
import random
key = random.random()
token = random.randint(1, 1000)
safe_random = secrets.token_hex(16)
'''
        issues = self.analyzer._check_custom_security_patterns(random_code)
        
        # Should detect random.random usage
        random_issues = [issue for issue in issues if 'secrets module' in issue['message']]
        assert len(random_issues) == 1
        
        for issue in random_issues:
            assert issue['severity'] == 'low'
    
    def test_check_custom_security_patterns_no_issues(self):
        """Test that safe code produces no security issues."""
        safe_code = '''
import secrets
import yaml
import os

def secure_function():
    token = secrets.token_hex(16)
    config = yaml.safe_load(config_file)
    result = os.listdir('.')  # Safe operation
    return token, config, result

def calculate_hash(data):
    return hashlib.sha256(data).hexdigest()
'''
        issues = self.analyzer._check_custom_security_patterns(safe_code)
        
        # Should detect no security issues
        assert len(issues) == 0
    
    def test_check_custom_security_patterns_line_numbers(self):
        """Test that line numbers are correctly assigned."""
        code_with_issues = '''line 1
eval("test")  # Line 2
line 3
exec("code")  # Line 4
line 5'''
        issues = self.analyzer._check_custom_security_patterns(code_with_issues)
        
        # Check line numbers
        eval_issue = next(issue for issue in issues if 'eval()' in issue['message'])
        exec_issue = next(issue for issue in issues if 'exec()' in issue['message'])
        
        assert eval_issue['line'] == 2
        assert exec_issue['line'] == 4


class TestIntegration:
    """Test integration scenarios."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.security_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = SecurityAnalyzer()
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
            self.analyzer._run_tool_safely = Mock()
            self.analyzer.logger = Mock()
    
    @patch('code_analysis.analyzers.security_analyzer.create_success_response')
    def test_full_security_analysis_integration(self, mock_success_response):
        """Test full security analysis with both bandit and custom checks."""
        vulnerable_code = '''
import subprocess
import pickle

password = "hardcoded_secret"
api_key = "sk-1234567890"

def dangerous_function(user_input):
    # Multiple security issues
    eval(user_input)  # High severity
    subprocess.call(user_input, shell=True)  # High severity
    data = pickle.load(open('file.pkl', 'rb'))  # Medium severity
    return data
'''
        
        # Mock bandit finding additional issues
        bandit_output = {
            "results": [
                {
                    "test_id": "B301",
                    "test_name": "pickle_load",
                    "line_number": 9,
                    "code": "pickle.load(open('file.pkl', 'rb'))",
                    "issue_text": "Pickle usage detected",
                    "issue_severity": "Medium",
                    "issue_confidence": "High"
                }
            ]
        }
        
        self.analyzer._read_file_safely.return_value = vulnerable_code
        self.analyzer._run_tool_safely.return_value = {
            "success": True,
            "stdout": json.dumps(bandit_output)
        }
        mock_success_response.return_value = json.dumps({"success": True})
        
        result = self.analyzer.analyze_security_issues('/test/vulnerable.py')
        
        # Verify comprehensive analysis
        mock_success_response.assert_called_once()
        call_args = mock_success_response.call_args[0]
        security_results = call_args[0]
        
        # Should have multiple issues from both bandit and custom checks
        issues = security_results['security_issues']
        assert len(issues) >= 5  # At least 5 security issues
        
        # Check for different types of issues
        bandit_issues = [issue for issue in issues if issue.get('tool') == 'bandit']
        custom_issues = [issue for issue in issues if issue.get('tool') == 'custom_security_check']
        
        assert len(bandit_issues) >= 1
        assert len(custom_issues) >= 4  # eval, subprocess, password, api_key
        
        # Check severity distribution
        summary = security_results['summary']
        assert summary['total_issues'] >= 5
        assert summary['high_severity'] >= 2  # eval and subprocess shell
        assert summary['medium_severity'] >= 2 # password, api_key, pickle
        
        # Verify logging was called
        self.analyzer.logger.info.assert_called()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])