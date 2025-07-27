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

from ..models import CoverageData, TestExecutionResult, TestCase


class CoverageAnalyzer:
    """Advanced code coverage analysis with multiple reporting formats."""
    
    def __init__(self, source_paths: List[str], logger: Optional[logging.Logger] = None):
        self.source_paths = source_paths
        self.logger = logger or logging.getLogger(__name__)
        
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
    
    def get_coverage_paths(self) -> Dict[str, str]:
        """Get paths to generated coverage reports."""
        return {
            'html_report': str(self.coverage_dir / 'html' / 'index.html'),
            'xml_report': str(self.coverage_dir / 'coverage.xml'),
            'json_report': str(self.coverage_dir / 'coverage.json'),
            'summary_report': str(self.coverage_dir / 'summary.txt'),
            'analysis_report': str(self.coverage_dir / 'file_analysis.json')
        }