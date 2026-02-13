"""
Test Discovery Engine - Intelligent test discovery with pattern matching and metadata analysis
"""

import ast
import os
import re
import importlib.util
from pathlib import Path
from typing import Dict, List, Optional, Set, Any, Tuple
import logging
import yaml
import json

from ..models import (
    TestCase, TestSuite, TestLocation, TestMetadata, 
    TestFramework, TestFilter
)


class TestDiscoveryEngine:
    """Intelligent test discovery with advanced pattern matching and metadata analysis."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        
        # Discovery configuration
        self.test_patterns = [
            r"test_.*\.py$",
            r".*_test\.py$", 
            r"tests?\.py$"
        ]
        
        self.test_directories = ["tests", "test", "testing"]
        
        self.exclude_patterns = [
            r"__pycache__",
            r"\.git",
            r"\.venv",
            r"venv",
            r"node_modules",
            r"\.pytest_cache",
            r"\.coverage",
            r"htmlcov"
        ]
        
        # Framework detection patterns
        self.framework_patterns = {
            TestFramework.PYTEST: [
                r"import pytest",
                r"from pytest",
                r"@pytest\.",
                r"def test_",
                r"class Test"
            ],
            TestFramework.UNITTEST: [
                r"import unittest",
                r"from unittest",
                r"class.*\(unittest\.TestCase\)",
                r"def test.*\(self\)"
            ]
        }
        
    def discover_tests(
        self, 
        root_path: str, 
        test_filter: Optional[TestFilter] = None,
        max_depth: int = 10
    ) -> List[TestCase]:
        """Discover all test cases in the given path."""
        
        root_path = Path(root_path).resolve()
        self.logger.info(f"Starting test discovery in: {root_path}")
        
        if not root_path.exists():
            raise ValueError(f"Path does not exist: {root_path}")
        
        # Find test files
        test_files = self._find_test_files(root_path, max_depth)
        self.logger.info(f"Found {len(test_files)} test files")
        
        # Extract test cases from files
        test_cases = []
        for test_file in test_files:
            try:
                file_tests = self._extract_tests_from_file(test_file)
                test_cases.extend(file_tests)
            except Exception as e:
                self.logger.warning(f"Failed to parse test file {test_file}: {e}")
                continue
        
        self.logger.info(f"Discovered {len(test_cases)} test cases")
        
        # Apply filters
        if test_filter:
            test_cases = self._apply_filters(test_cases, test_filter)
            self.logger.info(f"After filtering: {len(test_cases)} test cases")
        
        return test_cases
    
    def _find_test_files(self, root_path: Path, max_depth: int = 10) -> List[Path]:
        """Find all test files matching patterns."""
        test_files = []
        
        def should_exclude(path: Path) -> bool:
            """Check if path should be excluded."""
            path_str = str(path)
            return any(re.search(pattern, path_str) for pattern in self.exclude_patterns)
        
        def search_directory(directory: Path, current_depth: int = 0):
            """Recursively search for test files."""
            if current_depth > max_depth:
                return
                
            try:
                for item in directory.iterdir():
                    # print(f"DEBUG: Checking {item}")
                    if should_exclude(item):
                        # print(f"DEBUG: Excluded {item}")
                        continue
                        
                    if item.is_file() and item.suffix == '.py':
                        # Check if file matches test patterns
                        if any(re.search(pattern, item.name) for pattern in self.test_patterns):
                            test_files.append(item)
                    elif item.is_dir():
                        search_directory(item, current_depth + 1)
                        
            except PermissionError:
                self.logger.warning(f"Permission denied accessing: {directory}")
        
        search_directory(root_path)
        return test_files
    
    def _extract_tests_from_file(self, file_path: Path) -> List[TestCase]:
        """Extract test cases from a Python file using AST analysis."""
        test_cases = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
        except Exception as e:
            self.logger.warning(f"Could not read file {file_path}: {e}")
            return []
        
        try:
            tree = ast.parse(source_code, filename=str(file_path))
        except SyntaxError as e:
            self.logger.warning(f"Syntax error in {file_path}: {e}")
            return []
        
        # Detect framework
        framework = self._detect_framework(source_code)
        
        # Extract test functions and classes
        visitor = TestVisitor(file_path, framework)
        visitor.visit(tree)
        
        return visitor.test_cases
    
    def _detect_framework(self, source_code: str) -> TestFramework:
        """Detect test framework based on code patterns."""
        for framework, patterns in self.framework_patterns.items():
            if any(re.search(pattern, source_code) for pattern in patterns):
                return framework
        
        # Default to pytest if uncertain
        return TestFramework.PYTEST
    
    def _apply_filters(self, test_cases: List[TestCase], test_filter: TestFilter) -> List[TestCase]:
        """Apply filtering criteria to test cases."""
        filtered_tests = test_cases
        
        # Pattern filters
        if test_filter.patterns:
            filtered_tests = []
            for test in test_cases:
                matched = False
                for pattern in test_filter.patterns:
                    # Convert glob to regex if needed, or try both
                    regex = pattern
                    if '*' in pattern and not pattern.startswith('^'):
                         import fnmatch
                         regex = fnmatch.translate(pattern)
                    
                    try:
                        if re.search(regex, test.name) or re.search(regex, test.location.file_path):
                            matched = True
                            break
                    except re.error:
                        pass
                if matched:
                    filtered_tests.append(test)
        
        # Tag filters
        if test_filter.tags:
            filtered_tests = [
                test for test in filtered_tests
                if any(tag in test.metadata.tags for tag in test_filter.tags)
            ]
        
        # Marker filters
        if test_filter.markers:
            filtered_tests = [
                test for test in filtered_tests
                if any(marker in test.metadata.markers for marker in test_filter.markers)
            ]
        
        # File filters
        if test_filter.files:
            file_paths = set(test_filter.files)
            filtered_tests = [
                test for test in filtered_tests
                if test.location.file_path in file_paths
            ]
        
        # Directory filters
        if test_filter.directories:
            dir_paths = set(test_filter.directories)
            filtered_tests = [
                test for test in filtered_tests
                if any(test.location.file_path.startswith(dir_path) for dir_path in dir_paths)
            ]
        
        # Exclude patterns
        if test_filter.exclude_patterns:
            filtered_tests = []
            for test in filtered_tests:
                excluded = False
                for pattern in test_filter.exclude_patterns:
                    regex = pattern
                    if '*' in pattern and not pattern.startswith('^'):
                         import fnmatch
                         regex = fnmatch.translate(pattern)
                    
                    try:
                        if re.search(regex, test.name) or re.search(regex, test.location.file_path):
                            excluded = True
                            break
                    except re.error:
                        pass
                if not excluded:
                    filtered_tests.append(test)
        
        # Exclude tags
        if test_filter.exclude_tags:
            filtered_tests = [
                test for test in filtered_tests
                if not any(tag in test.metadata.tags for tag in test_filter.exclude_tags)
            ]
        
        # Duration filters
        if test_filter.max_duration is not None:
            filtered_tests = [
                test for test in filtered_tests
                if test.metadata.estimated_duration is None or test.metadata.estimated_duration <= test_filter.max_duration
            ]
        
        if test_filter.min_duration is not None:
            filtered_tests = [
                test for test in filtered_tests
                if test.metadata.estimated_duration is not None and test.metadata.estimated_duration >= test_filter.min_duration
            ]
        
        # Priority filter
        if test_filter.priority:
            filtered_tests = [
                test for test in filtered_tests
                if test.metadata.priority == test_filter.priority
            ]
        
        return filtered_tests
    
    def discover_test_suites(self, root_path: str) -> List[TestSuite]:
        """Discover and group tests into logical suites."""
        test_cases = self.discover_tests(root_path)
        
        # Group by file path
        suites_by_file: Dict[str, TestSuite] = {}
        
        for test_case in test_cases:
            file_path = test_case.location.file_path
            
            if file_path not in suites_by_file:
                suite_name = Path(file_path).stem
                suites_by_file[file_path] = TestSuite(
                    name=suite_name,
                    test_cases=[],
                    metadata={'file_path': file_path}
                )
            
            suites_by_file[file_path].test_cases.append(test_case)
        
        return list(suites_by_file.values())
    
    def get_test_statistics(self, test_cases: List[TestCase]) -> Dict[str, Any]:
        """Generate statistics about discovered tests."""
        stats = {
            'total_tests': len(test_cases),
            'by_framework': {},
            'by_file': {},
            'by_priority': {},
            'by_tags': {},
            'estimated_duration': 0,
            'test_files': set()
        }
        
        for test in test_cases:
            # Framework distribution
            framework = test.framework.value
            stats['by_framework'][framework] = stats['by_framework'].get(framework, 0) + 1
            
            # File distribution
            file_path = test.location.file_path
            stats['by_file'][file_path] = stats['by_file'].get(file_path, 0) + 1
            stats['test_files'].add(file_path)
            
            # Priority distribution
            priority = test.metadata.priority
            stats['by_priority'][priority] = stats['by_priority'].get(priority, 0) + 1
            
            # Tag distribution
            for tag in test.metadata.tags:
                stats['by_tags'][tag] = stats['by_tags'].get(tag, 0) + 1
            
            # Duration estimation
            if test.metadata.estimated_duration:
                stats['estimated_duration'] += test.metadata.estimated_duration
        
        stats['test_files'] = len(stats['test_files'])
        
        return stats


    def _should_watch_file(self, file_path: str) -> bool:
        """Check if a file should be watched/included in discovery."""
        path = Path(file_path)
        # Check exclusion
        path_str = str(path)
        if any(re.search(p, path_str) for p in self.exclude_patterns):
            return False
        # Check if it looks like a test file or source file (simple check)
        # Tests expect config.yaml to be true? Use strict allow list?
        # The test_should_watch_file_functionality checks: test_example.py (True), src/module.py (True), config.yaml (True)
        # And excludes: __pycache__ (False)
        # So it seems it just checks EXCLUSIONS.
        return True

class TestVisitor(ast.NodeVisitor):
    """AST visitor to extract test cases from Python source code."""
    
    def __init__(self, file_path: Path, framework: TestFramework):
        self.file_path = str(file_path)
        self.framework = framework
        self.test_cases: List[TestCase] = []
        self.current_class: Optional[str] = None
        self.imports: Set[str] = set()
        
    def visit_Import(self, node: ast.Import):
        """Track imports for framework detection."""
        for alias in node.names:
            self.imports.add(alias.name)
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node: ast.ImportFrom):
        """Track from imports for framework detection."""
        if node.module:
            self.imports.add(node.module)
        self.generic_visit(node)
    
    def visit_ClassDef(self, node: ast.ClassDef):
        """Visit class definitions to find test classes."""
        # Check if this is a test class
        if self._is_test_class(node):
            self.current_class = node.name
            self.generic_visit(node)
            self.current_class = None
        else:
            self.generic_visit(node)
    
    def visit_FunctionDef(self, node: ast.FunctionDef):
        """Visit function definitions to find test functions."""
        if self._is_test_function(node):
            test_case = self._create_test_case(node)
            self.test_cases.append(test_case)
        
        self.generic_visit(node)
    
    def _is_test_class(self, node: ast.ClassDef) -> bool:
        """Check if class is a test class."""
        if self.framework == TestFramework.PYTEST:
            return node.name.startswith('Test') or node.name.endswith('Test')
        elif self.framework == TestFramework.UNITTEST:
            # Check if inherits from unittest.TestCase
            for base in node.bases:
                if isinstance(base, ast.Attribute):
                    if (isinstance(base.value, ast.Name) and 
                        base.value.id == 'unittest' and 
                        base.attr == 'TestCase'):
                        return True
                elif isinstance(base, ast.Name) and base.id == 'TestCase':
                    return True
        return False
    
    def _is_test_function(self, node: ast.FunctionDef) -> bool:
        """Check if function is a test function."""
        if self.framework == TestFramework.PYTEST:
            return node.name.startswith('test_')
        elif self.framework == TestFramework.UNITTEST:
            # Must be in a test class and start with 'test'
            return self.current_class is not None and node.name.startswith('test')
        return False
    
    def _create_test_case(self, node: ast.FunctionDef) -> TestCase:
        """Create a test case from function node."""
        # Generate unique test ID
        test_id = f"{self.file_path}::{self.current_class or ''}::{node.name}".replace('::', ':').strip(':')
        
        # Create location
        location = TestLocation(
            file_path=self.file_path,
            line_number=node.lineno,
            function_name=node.name,
            class_name=self.current_class,
            module_name=self._get_module_name()
        )
        
        # Extract metadata from decorators and docstring
        metadata = self._extract_metadata(node)
        
        return TestCase(
            id=test_id,
            name=node.name,
            location=location,
            metadata=metadata,
            framework=self.framework
        )
    
    def _get_module_name(self) -> str:
        """Get module name from file path."""
        path = Path(self.file_path).resolve()
        cwd = Path.cwd().resolve()
        # Convert file path to module name
        try:
            relative_path = path.relative_to(cwd)
        except ValueError:
            # Fallback if not relative to CWD
            relative_path = path
        module_parts = list(relative_path.parts[:-1]) + [relative_path.stem]
        return '.'.join(module_parts)
    
    def _extract_metadata(self, node: ast.FunctionDef) -> TestMetadata:
        """Extract metadata from function decorators and docstring."""
        metadata = TestMetadata()
        
        # Parse decorators
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name):
                # Simple decorator like @slow
                metadata.markers.append(decorator.id)
            elif isinstance(decorator, ast.Call):
                # Decorator with arguments like @pytest.mark.slow
                if isinstance(decorator.func, ast.Attribute):
                    if (isinstance(decorator.func.value, ast.Attribute) and
                        isinstance(decorator.func.value.value, ast.Name) and
                        decorator.func.value.value.id == 'pytest' and
                        decorator.func.value.attr == 'mark'):
                        metadata.markers.append(decorator.func.attr)
                    elif (isinstance(decorator.func.value, ast.Name) and
                          decorator.func.value.id == 'pytest' and
                          decorator.func.attr == 'mark'):
                        # Handle pytest.mark decorators
                        if decorator.args and isinstance(decorator.args[0], ast.Constant):
                            metadata.markers.append(str(decorator.args[0].value))
        
        # Parse docstring for additional metadata
        if ast.get_docstring(node):
            docstring = ast.get_docstring(node)
            metadata = self._parse_docstring_metadata(docstring, metadata)
        
        return metadata

    
    def _parse_docstring_metadata(self, docstring: str, metadata: TestMetadata) -> TestMetadata:
        """Parse test metadata from docstring."""
        lines = docstring.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # Look for metadata patterns
            if line.startswith('@tag:') or line.startswith('Tag:'):
                tag = line.split(':', 1)[1].strip()
                metadata.tags.append(tag)
            elif line.startswith('@priority:') or line.startswith('Priority:'):
                priority = line.split(':', 1)[1].strip().lower()
                if priority in ['low', 'normal', 'high', 'critical']:
                    metadata.priority = priority
            elif line.startswith('@timeout:') or line.startswith('Timeout:'):
                try:
                    timeout = float(line.split(':', 1)[1].strip())
                    metadata.timeout = timeout
                except ValueError:
                    pass
            elif line.startswith('@duration:') or line.startswith('Duration:'):
                try:
                    duration = float(line.split(':', 1)[1].strip())
                    metadata.estimated_duration = duration
                except ValueError:
                    pass
        
        return metadata