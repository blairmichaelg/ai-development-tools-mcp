"""
Failure Analyzer - Intelligent test failure analysis with AI-powered suggestions
"""

import re
import ast
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import logging
from datetime import datetime

from ..models import TestCase, TestStatus, AIAnalysisResult


class FailureAnalyzer:
    """Intelligent analysis of test failures with actionable suggestions."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        
        # Failure pattern matching
        self.failure_patterns = {
            'assertion_error': [
                r'AssertionError',
                r'assert .+ == .+',
                r'Expected .+ but got .+',
                r'assert .+ is .+'
            ],
            'attribute_error': [
                r'AttributeError',
                r"'.*' object has no attribute '.*'",
                r"module '.*' has no attribute '.*'"
            ],
            'import_error': [
                r'ImportError',
                r'ModuleNotFoundError',
                r"No module named '.*'",
                r'cannot import name'
            ],
            'type_error': [
                r'TypeError',
                r'takes .* positional arguments? but .* were? given',
                r"'.*' object is not callable",
                r"unsupported operand type"
            ],
            'value_error': [
                r'ValueError',
                r'invalid literal',
                r'could not convert',
                r'not enough values to unpack'
            ],
            'key_error': [
                r'KeyError',
                r"'.*'$"  # Key name at end of line
            ],
            'index_error': [
                r'IndexError',
                r'list index out of range',
                r'string index out of range'
            ],
            'name_error': [
                r'NameError',
                r"name '.*' is not defined"
            ],
            'syntax_error': [
                r'SyntaxError',
                r'invalid syntax',
                r'unexpected EOF',
                r'unmatched'
            ],
            'indentation_error': [
                r'IndentationError',
                r'unindent does not match',
                r'expected an indented block'
            ],
            'timeout_error': [
                r'TimeoutError',
                r'timeout',
                r'timed out'
            ],
            'connection_error': [
                r'ConnectionError',
                r'connection refused',
                r'connection timeout',
                r'network unreachable'
            ],
            'file_error': [
                r'FileNotFoundError',
                r'PermissionError',
                r'IsADirectoryError',
                r'No such file or directory'
            ]
        }
        
        # Common solutions for each failure type
        self.failure_solutions = {
            'assertion_error': [
                "Verify the expected vs actual values in the assertion",
                "Check if test data has changed or test logic needs updating",
                "Ensure the function under test returns the expected type/format",
                "Consider using more specific assertion methods (assertAlmostEqual, assertIn, etc.)"
            ],
            'attribute_error': [
                "Check if the object is properly initialized before accessing attributes",
                "Verify the attribute name spelling and case sensitivity",
                "Ensure the module/class has been imported correctly",
                "Check if the attribute exists in the current version of the library"
            ],
            'import_error': [
                "Verify the module is installed: pip install <module_name>",
                "Check if the module path is correct in PYTHONPATH",
                "Ensure the module file exists and has proper __init__.py",
                "Check for circular imports or dependency conflicts"
            ],
            'type_error': [
                "Check function signature and argument types",
                "Verify the number of arguments passed to the function",
                "Ensure variables are of the expected type before operations",
                "Check if the object supports the operation being performed"
            ],
            'value_error': [
                "Validate input data format and range",
                "Check for empty or malformed data",
                "Ensure string-to-number conversions use valid formats",
                "Verify unpacking operations match the number of values"
            ],
            'key_error': [
                "Check if the key exists in the dictionary before accessing",
                "Use dict.get() with default values instead of direct access",
                "Verify the key name matches exactly (case-sensitive)",
                "Ensure the dictionary is properly populated before access"
            ],
            'index_error': [
                "Check list/string length before accessing indices",
                "Use try-except blocks for index access",
                "Verify the data structure contains expected number of elements",
                "Consider using enumerate() for safer iteration"
            ],
            'name_error': [
                "Check variable name spelling and scope",
                "Ensure the variable is defined before use",
                "Verify imports are correct and complete",
                "Check if the variable is in the correct namespace"
            ],
            'syntax_error': [
                "Check for missing parentheses, brackets, or quotes",
                "Verify proper indentation",
                "Ensure all control structures are properly closed",
                "Check for typos in keywords and operators"
            ],
            'indentation_error': [
                "Use consistent indentation (spaces or tabs, not both)",
                "Ensure proper indentation after colons (:)",
                "Check that all blocks are properly indented",
                "Verify no mixing of tabs and spaces"
            ],
            'timeout_error': [
                "Increase timeout values if operation is legitimately slow",
                "Optimize the code to run faster",
                "Check for infinite loops or blocking operations",
                "Consider using async/await for I/O operations"
            ],
            'connection_error': [
                "Check network connectivity and server availability",
                "Verify URLs and connection parameters",
                "Add retry logic with exponential backoff",
                "Use mock objects for tests that don't require real connections"
            ],
            'file_error': [
                "Verify file path exists and is accessible",
                "Check file permissions and ownership",
                "Ensure directories exist before file operations",
                "Use proper file handling with context managers"
            ]
        }
        
        # Analysis history for pattern learning
        self.analysis_history: List[Dict[str, Any]] = []
        self.analysis_file = Path('.test-analysis-history.json')
        self.load_analysis_history()
    
    def analyze_failure(self, test_case: TestCase) -> Optional[AIAnalysisResult]:
        """Analyze a failed test and provide intelligent suggestions."""
        
        if test_case.status not in [TestStatus.FAILED, TestStatus.ERROR]:
            return None
        
        self.logger.debug(f"Analyzing failure for test: {test_case.name}")
        
        # Extract failure information
        error_message = test_case.error_message or ""
        traceback = test_case.traceback or ""
        
        # Classify failure type
        failure_category = self._classify_failure(error_message, traceback)
        
        # Generate specific suggestions
        suggestions = self._generate_suggestions(failure_category, error_message, traceback, test_case)
        
        # Find related issues from history
        related_issues = self._find_related_issues(error_message, test_case)
        
        # Extract relevant code snippets
        code_snippets = self._extract_code_snippets(test_case, traceback)
        
        # Generate documentation links
        doc_links = self._generate_documentation_links(failure_category, error_message)
        
        # Calculate confidence score
        confidence_score = self._calculate_confidence_score(failure_category, error_message, traceback)
        
        analysis_result = AIAnalysisResult(
            test_case_id=test_case.id,
            failure_category=failure_category,
            confidence_score=confidence_score,
            suggested_fixes=suggestions,
            related_issues=related_issues,
            code_snippets=code_snippets,
            documentation_links=doc_links
        )
        
        # Store analysis for learning
        self._store_analysis(analysis_result, test_case)
        
        return analysis_result
    
    def _classify_failure(self, error_message: str, traceback: str) -> str:
        """Classify the type of test failure."""
        
        combined_text = error_message.lower() + " " + traceback.lower()
        
        # Check each failure pattern
        for category, patterns in self.failure_patterns.items():
            for pattern in patterns:
                if re.search(pattern.lower(), combined_text):
                    return category
        
        # Default category for unclassified failures
        return 'unknown_error'
    
    def _generate_suggestions(
        self, 
        failure_category: str, 
        error_message: str, 
        traceback: str, 
        test_case: TestCase
    ) -> List[str]:
        """Generate specific suggestions based on failure analysis."""
        
        suggestions = []
        
        # Add general suggestions for the failure category
        base_suggestions = self.failure_solutions.get(failure_category, [])
        suggestions.extend(base_suggestions)
        
        # Add specific suggestions based on error message analysis
        specific_suggestions = self._analyze_specific_error(error_message, traceback, test_case)
        suggestions.extend(specific_suggestions)
        
        # Add code-context specific suggestions
        context_suggestions = self._analyze_code_context(test_case, traceback)
        suggestions.extend(context_suggestions)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_suggestions = []
        for suggestion in suggestions:
            if suggestion not in seen:
                seen.add(suggestion)
                unique_suggestions.append(suggestion)
        
        return unique_suggestions[:8]  # Limit to top 8 suggestions
    
    def _analyze_specific_error(self, error_message: str, traceback: str, test_case: TestCase) -> List[str]:
        """Analyze specific error message for targeted suggestions."""
        suggestions = []
        
        # Assertion-specific analysis
        if 'AssertionError' in error_message:
            if re.search(r'assert.*==.*', error_message):
                suggestions.append("Compare the actual output with expected - values might have changed")
            elif re.search(r'assert.*is not None', error_message):
                suggestions.append("The function returned None - check if it's missing a return statement")
            elif re.search(r'assert.*in.*', error_message):
                suggestions.append("Check if the expected item is present in the collection")
        
        # Import-specific analysis
        elif 'ImportError' in error_message or 'ModuleNotFoundError' in error_message:
            module_match = re.search(r"No module named '([^']+)'", error_message)
            if module_match:
                module_name = module_match.group(1)
                suggestions.append(f"Install missing module: pip install {module_name}")
        
        # Attribute-specific analysis
        elif 'AttributeError' in error_message:
            attr_match = re.search(r"'([^']+)' object has no attribute '([^']+)'", error_message)
            if attr_match:
                obj_type, attr_name = attr_match.groups()
                suggestions.append(f"Check if '{attr_name}' is the correct attribute name for {obj_type} objects")
        
        # Type-specific analysis
        elif 'TypeError' in error_message:
            if 'positional argument' in error_message:
                suggestions.append("Check function signature - incorrect number of arguments")
            elif 'not callable' in error_message:
                suggestions.append("Ensure you're calling a function, not accessing a property")
        
        # File-specific analysis
        elif 'FileNotFoundError' in error_message:
            file_match = re.search(r"'([^']+)'", error_message)
            if file_match:
                file_path = file_match.group(1)
                suggestions.append(f"Create missing file: {file_path} or fix the path")
        
        return suggestions
    
    def _analyze_code_context(self, test_case: TestCase, traceback: str) -> List[str]:
        """Analyze code context for additional suggestions."""
        suggestions = []
        
        try:
            # Read the test file
            file_path = Path(test_case.location.file_path)
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    source_code = f.read()
                
                # Parse the AST
                tree = ast.parse(source_code)
                
                # Find the test function
                test_function = self._find_test_function(tree, test_case.location.function_name)
                
                if test_function:
                    # Analyze test structure
                    context_suggestions = self._analyze_test_structure(test_function)
                    suggestions.extend(context_suggestions)
        
        except Exception as e:
            self.logger.debug(f"Could not analyze code context: {e}")
        
        return suggestions
    
    def _find_test_function(self, tree: ast.AST, function_name: str) -> Optional[ast.FunctionDef]:
        """Find the test function in the AST."""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == function_name:
                return node
        return None
    
    def _analyze_test_structure(self, test_function: ast.FunctionDef) -> List[str]:
        """Analyze test function structure for suggestions."""
        suggestions = []
        
        # Check for common test patterns
        has_setup = False
        has_assertions = False
        has_cleanup = False
        
        for node in ast.walk(test_function):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute):
                    if node.func.attr.startswith('assert'):
                        has_assertions = True
                    elif node.func.attr in ['setUp', 'setup_method']:
                        has_setup = True
                    elif node.func.attr in ['tearDown', 'teardown_method']:
                        has_cleanup = True
        
        # Generate suggestions based on structure
        if not has_assertions:
            suggestions.append("Test function appears to have no assertions - add assert statements")
        
        if not has_setup and len(test_function.body) > 5:
            suggestions.append("Consider adding setup method for complex test initialization")
        
        return suggestions
    
    def _find_related_issues(self, error_message: str, test_case: TestCase) -> List[str]:
        """Find related issues from analysis history."""
        related_issues = []
        
        # Simple similarity matching - could be enhanced with ML
        for historical_analysis in self.analysis_history[-50:]:  # Last 50 analyses
            if historical_analysis.get('error_message'):
                historical_error = historical_analysis['error_message'].lower()
                current_error = error_message.lower()
                
                # Check for similar error patterns
                if self._calculate_similarity(historical_error, current_error) > 0.7:
                    issue_info = f"Similar issue in {historical_analysis.get('test_name', 'unknown test')}"
                    if historical_analysis.get('resolution'):
                        issue_info += f": {historical_analysis['resolution']}"
                    related_issues.append(issue_info)
        
        return related_issues[:3]  # Top 3 related issues
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity (simple implementation)."""
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)
    
    def _extract_code_snippets(self, test_case: TestCase, traceback: str) -> List[str]:
        """Extract relevant code snippets from traceback."""
        snippets = []
        
        # Extract line numbers from traceback
        line_pattern = r'File "([^"]+)", line (\d+)'
        matches = re.findall(line_pattern, traceback)
        
        for file_path, line_num in matches:
            try:
                # Only show snippets from the test file itself
                if file_path == test_case.location.file_path:
                    snippet = self._get_code_snippet(file_path, int(line_num))
                    if snippet:
                        snippets.append(f"Line {line_num}: {snippet}")
            except Exception:
                continue
        
        return snippets[:3]  # Top 3 relevant snippets
    
    def _get_code_snippet(self, file_path: str, line_num: int, context_lines: int = 2) -> Optional[str]:
        """Get code snippet around a specific line."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            start_line = max(0, line_num - context_lines - 1)
            end_line = min(len(lines), line_num + context_lines)
            
            snippet_lines = lines[start_line:end_line]
            
            # Add line numbers
            numbered_lines = []
            for i, line in enumerate(snippet_lines):
                actual_line_num = start_line + i + 1
                prefix = ">>> " if actual_line_num == line_num else "    "
                numbered_lines.append(f"{prefix}{actual_line_num}: {line.rstrip()}")
            
            return "\n".join(numbered_lines)
            
        except Exception:
            return None
    
    def _generate_documentation_links(self, failure_category: str, error_message: str) -> List[str]:
        """Generate relevant documentation links."""
        links = []
        
        # Python documentation links based on error type
        python_docs_base = "https://docs.python.org/3"
        
        category_links = {
            'assertion_error': [
                f"{python_docs_base}/library/unittest.html#assert-methods",
                "https://pytest.org/en/stable/how.html#assert-rewriting"
            ],
            'import_error': [
                f"{python_docs_base}/tutorial/modules.html",
                f"{python_docs_base}/reference/import.html"
            ],
            'attribute_error': [
                f"{python_docs_base}/tutorial/classes.html#class-objects",
                f"{python_docs_base}/reference/datamodel.html#attribute-access"
            ],
            'type_error': [
                f"{python_docs_base}/library/functions.html",
                f"{python_docs_base}/reference/datamodel.html#emulating-callable-objects"
            ],
            'syntax_error': [
                f"{python_docs_base}/tutorial/errors.html#syntax-errors",
                f"{python_docs_base}/reference/lexical_analysis.html"
            ]
        }
        
        links.extend(category_links.get(failure_category, []))
        
        # Add pytest documentation for test-specific issues
        if 'test' in error_message.lower():
            links.append("https://pytest.org/en/stable/")
        
        return links[:3]  # Top 3 documentation links
    
    def _calculate_confidence_score(self, failure_category: str, error_message: str, traceback: str) -> float:
        """Calculate confidence score for the analysis."""
        confidence = 0.5  # Base confidence
        
        # Increase confidence for well-known error patterns
        if failure_category in self.failure_solutions:
            confidence += 0.3
        
        # Increase confidence if we have specific error message patterns
        if any(pattern in error_message.lower() for pattern in ['assert', 'import', 'attribute']):
            confidence += 0.2
        
        # Increase confidence if traceback is detailed
        if len(traceback.split('\n')) > 3:
            confidence += 0.1
        
        # Decrease confidence for unknown errors
        if failure_category == 'unknown_error':
            confidence -= 0.3
        
        return min(1.0, max(0.0, confidence))
    
    def _store_analysis(self, analysis_result: AIAnalysisResult, test_case: TestCase):
        """Store analysis result for future learning."""
        analysis_entry = {
            'timestamp': datetime.now().isoformat(),
            'test_name': test_case.name,
            'test_file': test_case.location.file_path,
            'failure_category': analysis_result.failure_category,
            'error_message': test_case.error_message,
            'confidence_score': analysis_result.confidence_score,
            'suggestions_count': len(analysis_result.suggested_fixes)
        }
        
        self.analysis_history.append(analysis_entry)
        
        # Keep only last 1000 entries
        if len(self.analysis_history) > 1000:
            self.analysis_history = self.analysis_history[-1000:]
        
        # Save to file
        self.save_analysis_history()
    
    def load_analysis_history(self):
        """Load analysis history from file."""
        try:
            if self.analysis_file.exists():
                with open(self.analysis_file, 'r') as f:
                    self.analysis_history = json.load(f)
        except Exception as e:
            self.logger.debug(f"Could not load analysis history: {e}")
            self.analysis_history = []
    
    def save_analysis_history(self):
        """Save analysis history to file."""
        try:
            with open(self.analysis_file, 'w') as f:
                json.dump(self.analysis_history, f, indent=2)
        except Exception as e:
            self.logger.error(f"Could not save analysis history: {e}")
    
    def get_failure_statistics(self) -> Dict[str, Any]:
        """Get statistics about failure patterns."""
        if not self.analysis_history:
            return {}
        
        # Count failures by category
        category_counts = {}
        confidence_scores = []
        
        for entry in self.analysis_history:
            category = entry.get('failure_category', 'unknown')
            category_counts[category] = category_counts.get(category, 0) + 1
            
            if 'confidence_score' in entry:
                confidence_scores.append(entry['confidence_score'])
        
        # Calculate statistics
        total_analyses = len(self.analysis_history)
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        return {
            'total_analyses': total_analyses,
            'failure_categories': category_counts,
            'average_confidence': avg_confidence,
            'most_common_failure': max(category_counts.items(), key=lambda x: x[1])[0] if category_counts else None
        }