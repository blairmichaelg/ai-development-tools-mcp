"""
Coverage Analyzer - Comprehensive code coverage analysis and reporting
"""

import subprocess
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import logging
import re
import datetime
import os
import glob
import fnmatch

from ..models import CoverageData, TestExecutionResult, TestCase


class CoverageAnalyzer:
    """Advanced code coverage analysis with multiple reporting formats."""
    
    def __init__(self, source_paths: List[str], logger: Optional[logging.Logger] = None, 
                 coverage_threshold: float = 80.0, branch_coverage_enabled: bool = True,
                 exclude_patterns: Optional[List[str]] = None):
        self.source_paths = source_paths if isinstance(source_paths, list) else [source_paths]
        # Handle case where source_paths is a single string passed as a list
        if len(self.source_paths) == 1 and isinstance(self.source_paths[0], str) and os.path.exists(self.source_paths[0]) and os.path.isdir(self.source_paths[0]):
             self.project_root = self.source_paths[0]
        else:
             self.project_root = os.getcwd()

        self.logger = logger or logging.getLogger(__name__)
        self.coverage_threshold = coverage_threshold
        self.branch_coverage_enabled = branch_coverage_enabled
        self.exclude_patterns = exclude_patterns or []
        self.include_patterns = []
        
        # Coverage configuration
        self.coverage_config = {
            'branch': True,
            'source': source_paths,
            'omit': [
                '*/tests/*',
                '*/test/*',
                '*/.venv/*',
                '*/venv/*',
                '*/__pycache__/*',
                '*/site-packages/*'
            ],
            'include': ['*.py'],
            'exclude_lines': [
                'pragma: no cover',
                'def __repr__',
                'if self.debug:',
                'if settings.DEBUG',
                'raise AssertionError',
                'raise NotImplementedError',
                'if 0:',
                'if False:',
                'if __name__ == .__main__.:'
            ]
        }
        
        # Output paths
        self.coverage_dir = Path('.coverage-reports')
        self.coverage_dir.mkdir(exist_ok=True)
        
    def analyze_coverage(
        self, 
        test_command: List[str],
        result: TestExecutionResult
    ) -> TestExecutionResult:
        """Run coverage analysis on test execution."""
        
        self.logger.info("Starting coverage analysis")
        
        try:
            # Run tests with coverage
            coverage_data = self._run_coverage_analysis(test_command)
            
            # Process coverage results
            overall_coverage = self._calculate_overall_coverage(coverage_data)
            file_coverage = self._calculate_file_coverage(coverage_data)
            
            # Update result object
            result.overall_coverage = overall_coverage
            result.file_coverage = file_coverage
            
            # Generate reports
            self._generate_coverage_reports(coverage_data)
            
            self.logger.info(f"Coverage analysis complete: {overall_coverage.coverage_percentage:.1f}%")
            
        except Exception as e:
            self.logger.error(f"Coverage analysis failed: {e}")
            # Don't fail the entire test run if coverage fails
            
        return result
    
    def _run_coverage_analysis(self, test_command: List[str]) -> Dict[str, Any]:
        """Execute tests with coverage measurement."""
        
        # Create coverage configuration file
        self._create_coverage_config()
        
        # Modify test command to include coverage
        coverage_command = self._build_coverage_command(test_command)
        
        self.logger.debug(f"Running coverage command: {' '.join(coverage_command)}")
        
        try:
            # Run tests with coverage
            result = subprocess.run(
                coverage_command,
                cwd=Path.cwd(),
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            # Generate coverage data
            self._generate_coverage_data()
            
            # Parse coverage results
            return self._parse_coverage_results()
            
        except subprocess.TimeoutExpired:
            self.logger.error("Coverage analysis timed out")
            raise
        except Exception as e:
            self.logger.error(f"Coverage execution failed: {e}")
            raise
    
    def _create_coverage_config(self):
        """Create coverage configuration file."""
        config_content = """
[run]
branch = True
source = {sources}
omit = {omit}

[report]
exclude_lines =
{exclude_lines}

[html]
directory = {html_dir}

[xml]
output = {xml_file}

[json]
output = {json_file}
""".format(
            sources='\n    '.join(self.source_paths),
            omit='\n    '.join(self.coverage_config['omit']),
            exclude_lines='\n    '.join(self.coverage_config['exclude_lines']),
            html_dir=self.coverage_dir / 'html',
            xml_file=self.coverage_dir / 'coverage.xml',
            json_file=self.coverage_dir / 'coverage.json'
        )
        
        config_path = Path('.coveragerc')
        with open(config_path, 'w') as f:
            f.write(config_content)
    
    def _build_coverage_command(self, test_command: List[str]) -> List[str]:
        """Build coverage command based on test framework."""
        
        # Detect if pytest is being used
        if 'pytest' in test_command[0] or any('pytest' in arg for arg in test_command):
            # Use pytest-cov plugin
            coverage_command = test_command + [
                '--cov=' + ','.join(self.source_paths),
                '--cov-branch',
                '--cov-report=term-missing',
                '--cov-report=html:' + str(self.coverage_dir / 'html'),
                '--cov-report=xml:' + str(self.coverage_dir / 'coverage.xml'),
                '--cov-report=json:' + str(self.coverage_dir / 'coverage.json')
            ]
        else:
            # Use coverage.py directly
            coverage_command = [
                'coverage', 'run', '--rcfile=.coveragerc'
            ] + test_command
        
        return coverage_command
    
    def _generate_coverage_data(self):
        """Generate coverage reports in multiple formats."""
        try:
            # Generate XML report
            subprocess.run([
                'coverage', 'xml', 
                '-o', str(self.coverage_dir / 'coverage.xml')
            ], check=True, capture_output=True)
            
            # Generate HTML report
            subprocess.run([
                'coverage', 'html', 
                '-d', str(self.coverage_dir / 'html')
            ], check=True, capture_output=True)
            
            # Generate JSON report
            subprocess.run([
                'coverage', 'json', 
                '-o', str(self.coverage_dir / 'coverage.json')
            ], check=True, capture_output=True)
            
        except subprocess.CalledProcessError as e:
            self.logger.warning(f"Failed to generate some coverage reports: {e}")
    
    def _parse_coverage_results(self) -> Dict[str, Any]:
        """Parse coverage results from generated files."""
        coverage_data = {}
        
        # Try to load JSON report first
        json_path = self.coverage_dir / 'coverage.json'
        if json_path.exists():
            try:
                with open(json_path, 'r') as f:
                    coverage_data = json.load(f)
                return coverage_data
            except Exception as e:
                self.logger.warning(f"Failed to parse JSON coverage: {e}")
        
        # Fallback to XML parsing
        xml_path = self.coverage_dir / 'coverage.xml'
        if xml_path.exists():
            try:
                coverage_data = self._parse_xml_coverage(xml_path)
                return coverage_data
            except Exception as e:
                self.logger.warning(f"Failed to parse XML coverage: {e}")
        
        # Last resort: parse terminal output
        return self._parse_terminal_coverage()
    
    def _parse_xml_coverage(self, xml_path: Path) -> Dict[str, Any]:
        """Parse coverage data from XML report."""
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        coverage_data = {
            'meta': {},
            'files': {},
            'totals': {}
        }
        
        # Parse overall coverage
        coverage_elem = root.find('.//coverage')
        if coverage_elem is not None:
            coverage_data['totals'] = {
                'covered_lines': int(coverage_elem.get('lines-covered', 0)),
                'num_statements': int(coverage_elem.get('lines-valid', 0)),
                'percent_covered': float(coverage_elem.get('line-rate', 0)) * 100,
                'covered_branches': int(coverage_elem.get('branches-covered', 0)),
                'num_branches': int(coverage_elem.get('branches-valid', 0)),
                'percent_covered_display': f"{float(coverage_elem.get('line-rate', 0)) * 100:.1f}%"
            }
        
        # Parse file-level coverage
        for package in root.findall('.//package'):
            for class_elem in package.findall('.//class'):
                filename = class_elem.get('filename', '')
                
                if filename:
                    lines_elem = class_elem.find('lines')
                    covered_lines = []
                    missing_lines = []
                    
                    if lines_elem is not None:
                        for line in lines_elem.findall('line'):
                            line_num = int(line.get('number', 0))
                            hits = int(line.get('hits', 0))
                            
                            if hits > 0:
                                covered_lines.append(line_num)
                            else:
                                missing_lines.append(line_num)
                    
                    coverage_data['files'][filename] = {
                        'covered_lines': len(covered_lines),
                        'num_statements': len(covered_lines) + len(missing_lines),
                        'missing_lines': missing_lines,
                        'covered_lines_list': covered_lines
                    }
        
        return coverage_data
    
    def _parse_terminal_coverage(self) -> Dict[str, Any]:
        """Parse coverage from terminal output as fallback."""
        # This is a simplified fallback - in a real implementation,
        # you would parse the actual terminal output from coverage run
        return {
            'totals': {
                'covered_lines': 0,
                'num_statements': 0,
                'percent_covered': 0.0
            },
            'files': {}
        }
    
    def _calculate_overall_coverage(self, coverage_data: Dict[str, Any]) -> CoverageData:
        """Calculate overall coverage statistics."""
        totals = coverage_data.get('totals', {})
        
        covered_lines = totals.get('covered_lines', 0)
        total_lines = totals.get('num_statements', 0)
        
        if total_lines > 0:
            coverage_percentage = (covered_lines / total_lines) * 100
        else:
            coverage_percentage = 0.0
        
        branch_coverage = None
        if 'covered_branches' in totals and 'num_branches' in totals:
            covered_branches = totals['covered_branches']
            total_branches = totals['num_branches']
            if total_branches > 0:
                branch_coverage = (covered_branches / total_branches) * 100
        
        return CoverageData(
            covered_lines=covered_lines,
            total_lines=total_lines,
            coverage_percentage=coverage_percentage,
            branch_coverage=branch_coverage
        )
    
    def _calculate_file_coverage(self, coverage_data: Dict[str, Any]) -> Dict[str, CoverageData]:
        """Calculate per-file coverage statistics."""
        file_coverage = {}
        
        files_data = coverage_data.get('files', {})
        
        for file_path, file_data in files_data.items():
            covered_lines = file_data.get('covered_lines', 0)
            total_lines = file_data.get('num_statements', 0)
            missing_lines = file_data.get('missing_lines', [])
            
            if total_lines > 0:
                coverage_percentage = (covered_lines / total_lines) * 100
            else:
                coverage_percentage = 0.0
            
            file_coverage[file_path] = CoverageData(
                covered_lines=covered_lines,
                total_lines=total_lines,
                coverage_percentage=coverage_percentage,
                missing_lines=missing_lines
            )
        
        return file_coverage
    
    def _generate_coverage_reports(self, coverage_data: Dict[str, Any]):
        """Generate additional coverage analysis reports."""
        
        # Generate coverage summary
        self._generate_coverage_summary(coverage_data)
        
        # Generate detailed file analysis
        self._generate_file_analysis(coverage_data)
        
        # Generate coverage trends (if historical data available)
        self._generate_coverage_trends()
    
    def _generate_coverage_summary(self, coverage_data: Dict[str, Any]):
        """Generate a text summary of coverage results."""
        summary_path = self.coverage_dir / 'summary.txt'
        
        totals = coverage_data.get('totals', {})
        files_data = coverage_data.get('files', {})
        
        with open(summary_path, 'w') as f:
            f.write("Code Coverage Summary\n")
            f.write("=" * 50 + "\n\n")
            
            # Overall stats
            f.write(f"Overall Coverage: {totals.get('percent_covered', 0):.1f}%\n")
            f.write(f"Lines Covered: {totals.get('covered_lines', 0)}\n")
            f.write(f"Total Lines: {totals.get('num_statements', 0)}\n")
            
            if 'covered_branches' in totals:
                branch_pct = (totals['covered_branches'] / max(totals['num_branches'], 1)) * 100
                f.write(f"Branch Coverage: {branch_pct:.1f}%\n")
            
            f.write("\n")
            
            # File-by-file breakdown
            f.write("File Coverage Breakdown:\n")
            f.write("-" * 30 + "\n")
            
            for file_path, file_data in files_data.items():
                total_lines = file_data.get('num_statements', 0)
                if total_lines > 0:
                    covered = file_data.get('covered_lines', 0)
                    pct = (covered / total_lines) * 100
                    f.write(f"{file_path}: {pct:.1f}% ({covered}/{total_lines})\n")
    
    def _generate_file_analysis(self, coverage_data: Dict[str, Any]):
        """Generate detailed analysis of each file's coverage."""
        analysis_path = self.coverage_dir / 'file_analysis.json'
        
        files_data = coverage_data.get('files', {})
        analysis = {}
        
        for file_path, file_data in files_data.items():
            missing_lines = file_data.get('missing_lines', [])
            
            # Group missing lines into ranges
            missing_ranges = self._group_line_ranges(missing_lines)
            
            analysis[file_path] = {
                'coverage_percentage': (file_data.get('covered_lines', 0) / 
                                      max(file_data.get('num_statements', 1), 1)) * 100,
                'missing_line_count': len(missing_lines),
                'missing_line_ranges': missing_ranges,
                'largest_uncovered_block': max(missing_ranges, key=len) if missing_ranges else [],
                'needs_attention': len(missing_lines) > 10  # Flag files with many missing lines
            }
        
        with open(analysis_path, 'w') as f:
            json.dump(analysis, f, indent=2)
    
    def _group_line_ranges(self, line_numbers: List[int]) -> List[List[int]]:
        """Group consecutive line numbers into ranges."""
        if not line_numbers:
            return []
        
        sorted_lines = sorted(line_numbers)
        ranges = []
        current_range = [sorted_lines[0]]
        
        for i in range(1, len(sorted_lines)):
            if sorted_lines[i] == sorted_lines[i-1] + 1:
                # Consecutive line
                current_range.append(sorted_lines[i])
            else:
                # Gap found, start new range
                ranges.append(current_range)
                current_range = [sorted_lines[i]]
        
        ranges.append(current_range)
        return ranges
    
    def _generate_coverage_trends(self):
        """Generate coverage trend analysis (placeholder for future enhancement)."""
        # This would track coverage over time and generate trend reports
        # For now, just create a placeholder file
        trends_path = self.coverage_dir / 'trends.json'
        
        trend_data = {
            'timestamp': '2025-01-27T00:00:00',
            'coverage_history': [],
            'note': 'Coverage trend tracking not yet implemented'
        }
        
        with open(trends_path, 'w') as f:
            json.dump(trend_data, f, indent=2)

    def run_coverage_analysis(self, test_cases: List[TestCase]) -> CoverageData:
        """Run coverage analysis on specific test cases."""
        # For this implementation, we'll build a command that runs these tests
        # In a real scenario, we might need more complex logic to target specific tests
        test_files = list(set(tc.location.file_path for tc in test_cases if tc.location and tc.location.file_path))
        
        if not test_files:
            return CoverageData(0, 0, 0.0)
            
        cmd = ["pytest"] + test_files
        self._run_coverage_analysis(cmd)
        
        # Parse results
        results = self._parse_coverage_results()
        return self._calculate_overall_coverage(results)

    def parse_coverage_report(self, report_output: str) -> CoverageData:
        """Parse coverage report output from string."""
        # This is a simplified parser for specific text output format
        lines = report_output.strip().split('\n')
        total_line = next((line for line in lines if line.strip().startswith('TOTAL')), None)
        
        if total_line:
            parts = total_line.split()
            # Format: TOTAL Stmts Miss Cover
            if len(parts) >= 4:
                try:
                    stmts = int(parts[1])
                    miss = int(parts[2])
                    cover_str = parts[3].replace('%', '')
                    cover = float(cover_str)
                    return CoverageData(
                        covered_lines=stmts-miss,
                        total_lines=stmts,
                        coverage_percentage=cover
                    )
                except ValueError:
                    pass
                    
        return CoverageData(0, 0, 0.0)

    def parse_coverage_json(self, json_data: Dict[str, Any]) -> Tuple[CoverageData, Dict[str, CoverageData]]:
        """Parse JSON coverage report."""
        totals = json_data.get('totals', {})
        files = json_data.get('files', {})
        
        overall = CoverageData(
            covered_lines=totals.get('covered_lines', 0),
            total_lines=totals.get('num_statements', 0),
            coverage_percentage=totals.get('percent_covered', 0.0),
            excluded_lines=[totals.get('excluded_lines', 0)] if 'excluded_lines' in totals else []
        )
        
        file_coverage = {}
        for path, data in files.items():
            summary = data.get('summary', {})
            file_coverage[path] = CoverageData(
                covered_lines=summary.get('covered_lines', 0),
                total_lines=summary.get('num_statements', 0),
                coverage_percentage=summary.get('percent_covered', 0.0),
                missing_lines=data.get('missing_lines', [])
            )
            
        return overall, file_coverage

    def generate_coverage_report(self, overall_coverage: CoverageData, file_coverage: Dict[str, CoverageData]) -> Dict[str, Any]:
        """Generate comprehensive coverage report."""
        summary = {
            "overall_coverage": overall_coverage.coverage_percentage,
            "branch_coverage": overall_coverage.branch_coverage or 0.0,
            "function_coverage": overall_coverage.function_coverage or 0.0,
            "total_files": len(file_coverage)
        }
        
        file_details = {}
        for path, data in file_coverage.items():
            file_details[path] = {
                "coverage": data.coverage_percentage,
                "missing_lines": data.missing_lines
            }
            
        recommendations = []
        if overall_coverage.coverage_percentage < self.coverage_threshold:
            recommendations.append(f"Overall coverage ({overall_coverage.coverage_percentage}%) is below threshold ({self.coverage_threshold}%). Increase test coverage.")
        
        for path, data in file_coverage.items():
            if data.coverage_percentage < self.coverage_threshold:
                recommendations.append(f"File {path} has low coverage ({data.coverage_percentage}%). Add more tests.")
                
        return {
            "summary": summary,
            "file_details": file_details,
            "coverage_gaps": self.identify_coverage_gaps(file_coverage),
            "recommendations": recommendations
        }

    def identify_coverage_gaps(self, file_coverage: Dict[str, CoverageData]) -> Dict[str, Any]:
        """Identify coverage gaps and missing tests."""
        files_below_threshold = []
        critical_missing_lines = []
        
        for path, data in file_coverage.items():
            if data.coverage_percentage < self.coverage_threshold:
                files_below_threshold.append({
                    "file_path": path,
                    "coverage": data.coverage_percentage,
                    "missing_lines": data.missing_lines
                })
                
            if data.missing_lines:
                critical_missing_lines.extend([(path, line) for line in data.missing_lines])

        return {
            "files_below_threshold": files_below_threshold,
            "uncovered_functions": [], # Placeholder requiring AST analysis
            "critical_missing_lines": critical_missing_lines
        }

    def calculate_branch_coverage(self, branch_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate branch coverage from coverage data."""
        files = branch_data.get("files", {})
        file_branch_coverage = {}
        total_branches = 0
        total_covered = 0
        
        for path, data in files.items():
            branches = data.get("branches", {})
            t = branches.get("total", 0)
            c = branches.get("covered", 0)
            total_branches += t
            total_covered += c
            
            if t > 0:
                file_branch_coverage[path] = (c / t) * 100
            else:
                file_branch_coverage[path] = 100.0 if t==0 else 0.0
                
        overall = (total_covered / total_branches * 100) if total_branches > 0 else 0.0
        
        return {
            "overall_branch_coverage": overall,
            "file_branch_coverage": file_branch_coverage
        }
        
    def suggest_tests_for_uncovered_code(self, file_path: str, missing_lines: List[int]) -> List[str]:
        """Suggest tests for uncovered code."""
        # Simple heuristic suggestions based on file content content matching could be better with AST
        suggestions = []
        try:
            with open(file_path, 'r') as f:
                content = f.readlines()
                
            for line_num in missing_lines:
                idx = line_num - 1
                if 0 <= idx < len(content):
                    line = content[idx].strip()
                    if "def " in line:
                         func_name = line.split("def ")[1].split("(")[0]
                         suggestions.append(f"Create test for function '{func_name}'")
                    elif "if " in line:
                         suggestions.append(f"Add test case to cover condition at line {line_num}: '{line}'")
                    elif "raise " in line:
                         suggestions.append(f"Add test case to verify exception at line {line_num}: '{line}'")
                         
            if not suggestions:
                 suggestions.append(f"Add tests covering lines {missing_lines} in {file_path}")

        except Exception as e:
            self.logger.warning(f"Could not read file {file_path} for suggestions: {e}")
            suggestions.append(f"Review missing lines in {file_path}")
            
        return suggestions

    def analyze_coverage_threshold(self, coverage_data: CoverageData) -> Dict[str, Any]:
        """Analyze coverage against thresholds."""
        meets = coverage_data.coverage_percentage >= self.coverage_threshold
        result = {
            "meets_threshold": meets,
            "threshold": self.coverage_threshold,
            "actual_coverage": coverage_data.coverage_percentage
        }
        
        if meets:
            result["margin"] = coverage_data.coverage_percentage - self.coverage_threshold
        else:
            result["deficit"] = self.coverage_threshold - coverage_data.coverage_percentage
            
        return result
        
    def generate_html_coverage_report(self, overall: CoverageData, file_coverage: Dict[str, CoverageData]) -> str:
        """Generate HTML coverage report."""
        # Simple HTML generation
        rows = []
        for path, data in file_coverage.items():
            rows.append(f"<tr><td>{path}</td><td>{data.coverage_percentage:.1f}%</td></tr>")
            
        html = f"""
        <html>
        <head><style>body {{ font-family: sans-serif; }}</style></head>
        <body>
            <h1>Coverage Report</h1>
            <p>Overall Coverage: {overall.coverage_percentage:.1f}%</p>
            <table>
                <tr><th>File</th><th>Coverage</th></tr>
                {''.join(rows)}
            </table>
        </body>
        </html>
        """
        return html

    def track_coverage_over_time(self, historical_data: List[Dict[str, Any]], current_coverage: float) -> Dict[str, Any]:
        """Track coverage changes over time."""
        if not historical_data:
             return {"trend_direction": "stable", "coverage_change": 0.0, "trend_analysis": "No history", "recommendations": []}
             
        start_coverage = historical_data[0]["coverage"]
        change = current_coverage - start_coverage
        
        direction = "stable"
        if change > 0.1: direction = "increasing"
        elif change < -0.1: direction = "decreasing"
        
        return {
            "trend_direction": direction,
            "coverage_change": change,
            "trend_analysis": f"Coverage {direction} by {abs(change):.1f}%",
            "recommendations": []
        }

    def _should_exclude_file(self, file_path: str) -> bool:
        """Check if file should be excluded from coverage."""
        if not self.exclude_patterns:
            return False
            
        for pattern in self.exclude_patterns:
            if fnmatch.fnmatch(file_path, pattern):
                return True
        return False
        
    def analyze_coverage_diff(self, previous: Dict[str, CoverageData], current: Dict[str, CoverageData]) -> Dict[str, Any]:
        """Analyze coverage differences between runs."""
        improved = []
        regressed = []
        new_files = []
        removed = []
        
        all_files = set(previous.keys()) | set(current.keys())
        
        for f in all_files:
            if f in previous and f in current:
                diff = current[f].coverage_percentage - previous[f].coverage_percentage
                if diff > 0.01:
                    improved.append({"file_path": f, "change": diff})
                elif diff < -0.01:
                    regressed.append({"file_path": f, "change": diff})
            elif f in current:
                new_files.append(f)
            else:
                removed.append(f)
                
        return {
            "improved_files": improved,
            "regressed_files": regressed,
            "new_files": new_files,
            "removed_files": removed,
            "overall_change": 0.0 # Placeholder
        }

    def _get_current_time(self) -> str:
        """Get current timestamp."""
        return datetime.datetime.now().isoformat()

    def enhance_test_result_with_coverage(self, result: TestExecutionResult) -> Dict[str, Any]:
        """Enhance test result with coverage analysis."""
        analysis = {}
        if result.overall_coverage:
            analysis = self.analyze_coverage_threshold(result.overall_coverage)
            
        gaps = {}
        if result.file_coverage:
            gaps = self.identify_coverage_gaps(result.file_coverage)
            
        enhanced = {
            "coverage_analysis": {
                **analysis,
                "coverage_gaps": gaps,
                "recommendations": ["Review coverage gaps"]
            }
        }
        return enhanced
        
    def get_coverage_paths(self) -> Dict[str, str]:
        """Get paths to generated coverage reports."""
        return {
            'html_report': str(self.coverage_dir / 'html' / 'index.html'),
            'xml_report': str(self.coverage_dir / 'coverage.xml'),
            'json_report': str(self.coverage_dir / 'coverage.json'),
            'summary_report': str(self.coverage_dir / 'summary.txt'),
            'analysis_report': str(self.coverage_dir / 'file_analysis.json')
        }