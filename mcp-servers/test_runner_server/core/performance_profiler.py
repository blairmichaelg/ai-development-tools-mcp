"""
Performance Profiler - Advanced test performance monitoring and benchmarking
"""

import time
import psutil
import threading
import tracemalloc
import gc
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
import logging
import json
from pathlib import Path
import subprocess
import sys

from ..models import PerformanceMetrics, TestCase, TestExecutionResult


class PerformanceProfiler:
    """Advanced performance profiling for test execution."""
    
    def __init__(self, enable_detailed_profiling: bool = False, logger: Optional[logging.Logger] = None):
        self.enable_detailed_profiling = enable_detailed_profiling
        self.logger = logger or logging.getLogger(__name__)
        
        # Profiling state
        self.is_profiling = False
        self.profile_data: Dict[str, Any] = {}
        self.memory_snapshots: List[Dict[str, Any]] = []
        self.cpu_samples: List[float] = []
        
        # Monitoring thread
        self.monitor_thread: Optional[threading.Thread] = None
        self.monitor_stop_event = threading.Event()
        
        # Profiling tools availability
        self.has_line_profiler = self._check_line_profiler()
        self.has_memory_profiler = self._check_memory_profiler()
        self.has_py_spy = self._check_py_spy()
        
        # Performance thresholds
        self.slow_test_threshold = 5.0  # seconds
        self.memory_warning_threshold = 500  # MB
        self.cpu_warning_threshold = 80  # percent
        
        # Results directory
        self.profile_dir = Path('.performance-profiles')
        self.profile_dir.mkdir(exist_ok=True)
    
    def _check_line_profiler(self) -> bool:
        """Check if line_profiler is available."""
        try:
            import line_profiler
            return True
        except ImportError:
            return False
    
    def _check_memory_profiler(self) -> bool:
        """Check if memory_profiler is available."""
        try:
            import memory_profiler
            return True
        except ImportError:
            return False
    
    def _check_py_spy(self) -> bool:
        """Check if py-spy is available."""
        try:
            result = subprocess.run(['py-spy', '--version'], 
                                   capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def start_profiling(self, test_case: TestCase):
        """Start profiling for a test case."""
        self.is_profiling = True
        self.profile_data = {
            'test_id': test_case.id,
            'start_time': datetime.now().isoformat(),
            'memory_snapshots': [],
            'cpu_samples': [],
            'gc_stats': []
        }
        
        # Start memory tracking
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        tracemalloc.start()
        
        # Start monitoring thread
        self.monitor_stop_event.clear()
        self.monitor_thread = threading.Thread(
            target=self._monitor_resources,
            args=(test_case,),
            daemon=True
        )
        self.monitor_thread.start()
        
        self.logger.debug(f"Started profiling for test: {test_case.name}")
    
    def stop_profiling(self, test_case: TestCase) -> PerformanceMetrics:
        """Stop profiling and return performance metrics."""
        if not self.is_profiling:
            return PerformanceMetrics(execution_time=0.0)
        
        # Stop monitoring
        self.monitor_stop_event.set()
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=2.0)
        
        # Get final memory snapshot
        if tracemalloc.is_tracing():
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            self.profile_data['final_memory'] = {
                'current_mb': current / 1024 / 1024,
                'peak_mb': peak / 1024 / 1024
            }
        
        # Calculate metrics
        metrics = self._calculate_performance_metrics()
        
        # Save detailed profile if enabled
        if self.enable_detailed_profiling:
            self._save_detailed_profile(test_case)
        
        self.is_profiling = False
        
        self.logger.debug(f"Stopped profiling for test: {test_case.name}")
        
        return metrics
    
    def _monitor_resources(self, test_case: TestCase):
        """Monitor system resources during test execution."""
        process = psutil.Process()
        start_time = time.time()
        
        while not self.monitor_stop_event.is_set():
            try:
                # CPU usage
                cpu_percent = process.cpu_percent()
                self.profile_data['cpu_samples'].append({
                    'timestamp': time.time() - start_time,
                    'cpu_percent': cpu_percent
                })
                
                # Memory usage
                memory_info = process.memory_info()
                memory_mb = memory_info.rss / 1024 / 1024
                
                self.profile_data['memory_snapshots'].append({
                    'timestamp': time.time() - start_time,
                    'memory_mb': memory_mb,
                    'memory_percent': process.memory_percent()
                })
                
                # GC stats
                gc_stats = gc.get_stats()
                if gc_stats:
                    self.profile_data['gc_stats'].append({
                        'timestamp': time.time() - start_time,
                        'collections': sum(stat['collections'] for stat in gc_stats),
                        'collected': sum(stat['collected'] for stat in gc_stats),
                        'uncollectable': sum(stat['uncollectable'] for stat in gc_stats)
                    })
                
                # Check for warnings
                if memory_mb > self.memory_warning_threshold:
                    self.logger.warning(f"High memory usage in test {test_case.name}: {memory_mb:.1f}MB")
                
                if cpu_percent > self.cpu_warning_threshold:
                    self.logger.warning(f"High CPU usage in test {test_case.name}: {cpu_percent:.1f}%")
                
                # Sample every 0.1 seconds
                time.sleep(0.1)
                
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Process might have ended
                break
            except Exception as e:
                self.logger.error(f"Error monitoring resources: {e}")
                break
    
    def _calculate_performance_metrics(self) -> PerformanceMetrics:
        """Calculate performance metrics from collected data."""
        
        # Execution time
        start_time = datetime.fromisoformat(self.profile_data['start_time'])
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Memory metrics
        memory_snapshots = self.profile_data.get('memory_snapshots', [])
        peak_memory = 0.0
        avg_memory = 0.0
        
        if memory_snapshots:
            memory_values = [snap['memory_mb'] for snap in memory_snapshots]
            peak_memory = max(memory_values)
            avg_memory = sum(memory_values) / len(memory_values)
        
        # CPU metrics
        cpu_samples = self.profile_data.get('cpu_samples', [])
        avg_cpu = 0.0
        
        if cpu_samples:
            cpu_values = [sample['cpu_percent'] for sample in cpu_samples]
            avg_cpu = sum(cpu_values) / len(cpu_values)
        
        # GC metrics
        gc_stats = self.profile_data.get('gc_stats', [])
        gc_collections = 0
        
        if gc_stats and len(gc_stats) > 1:
            # Calculate total collections during test
            first_stats = gc_stats[0]
            last_stats = gc_stats[-1]
            gc_collections = last_stats.get('collections', 0) - first_stats.get('collections', 0)
        
        # Memory allocations (from tracemalloc if available)
        memory_allocations = None
        final_memory = self.profile_data.get('final_memory', {})
        
        if final_memory:
            # Use peak memory as approximation for allocations
            memory_allocations = int(final_memory.get('peak_mb', 0) * 1024 * 1024)
        
        return PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=avg_memory,
            cpu_usage_percent=avg_cpu,
            peak_memory_mb=peak_memory,
            memory_allocations=memory_allocations,
            gc_collections=gc_collections
        )
    
    def _save_detailed_profile(self, test_case: TestCase):
        """Save detailed profiling data to file."""
        profile_file = self.profile_dir / f"{test_case.id.replace(':', '_')}_profile.json"
        
        # Add test metadata to profile data
        detailed_profile = {
            'test_case': {
                'id': test_case.id,
                'name': test_case.name,
                'file_path': test_case.location.file_path,
                'function_name': test_case.location.function_name
            },
            'profiling_data': self.profile_data,
            'system_info': self._get_system_info(),
            'profiling_tools': {
                'line_profiler': self.has_line_profiler,
                'memory_profiler': self.has_memory_profiler,
                'py_spy': self.has_py_spy
            }
        }
        
        try:
            with open(profile_file, 'w') as f:
                json.dump(detailed_profile, f, indent=2, default=str)
            
            self.logger.debug(f"Saved detailed profile to: {profile_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save profile data: {e}")
    
    def _get_system_info(self) -> Dict[str, Any]:
        """Get system information for profiling context."""
        return {
            'cpu_count': psutil.cpu_count(),
            'cpu_freq': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
            'memory_total': psutil.virtual_memory().total,
            'memory_available': psutil.virtual_memory().available,
            'python_version': sys.version,
            'platform': sys.platform
        }
    
    def profile_test_suite(self, result: TestExecutionResult) -> TestExecutionResult:
        """Add performance analysis to test execution result."""
        
        # Identify slow tests
        slow_tests = []
        for suite in result.test_suites:
            for test in suite.test_cases:
                if test.duration and test.duration > self.slow_test_threshold:
                    slow_tests.append(test)
        
        # Sort by duration
        slow_tests.sort(key=lambda t: t.duration or 0, reverse=True)
        result.slow_tests = slow_tests
        
        # Calculate overall performance metrics
        total_execution_time = sum(
            test.duration or 0 
            for suite in result.test_suites 
            for test in suite.test_cases
        )
        
        avg_test_duration = 0.0
        total_tests = sum(len(suite.test_cases) for suite in result.test_suites)
        if total_tests > 0:
            avg_test_duration = total_execution_time / total_tests
        
        # Add performance summary to result
        result.performance_metrics = PerformanceMetrics(
            execution_time=result.total_duration or 0,
            memory_usage_mb=None,  # Would need system-wide monitoring
            cpu_usage_percent=None,
            peak_memory_mb=None
        )
        
        # Generate performance report
        self._generate_performance_report(result)
        
        return result
    
    def _generate_performance_report(self, result: TestExecutionResult):
        """Generate comprehensive performance report."""
        report_file = self.profile_dir / f"performance_report_{result.session_id}.json"
        
        # Analyze performance patterns
        performance_analysis = self._analyze_performance_patterns(result)
        
        report_data = {
            'session_id': result.session_id,
            'timestamp': datetime.now().isoformat(),
            'execution_summary': {
                'total_duration': result.total_duration,
                'total_tests': result.total_tests,
                'slow_tests_count': len(result.slow_tests),
                'average_test_duration': (result.total_duration / result.total_tests) if result.total_tests > 0 else 0
            },
            'slow_tests': [
                {
                    'name': test.name,
                    'duration': test.duration,
                    'file_path': test.location.file_path
                }
                for test in result.slow_tests[:10]  # Top 10 slow tests
            ],
            'performance_analysis': performance_analysis,
            'recommendations': self._generate_performance_recommendations(result)
        }
        
        try:
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            self.logger.info(f"Performance report saved to: {report_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save performance report: {e}")
    
    def _analyze_performance_patterns(self, result: TestExecutionResult) -> Dict[str, Any]:
        """Analyze performance patterns in test execution."""
        analysis = {
            'duration_distribution': {},
            'file_performance': {},
            'performance_categories': {
                'fast': 0,    # < 1s
                'medium': 0,  # 1-5s
                'slow': 0,    # 5-30s
                'very_slow': 0 # > 30s
            }
        }
        
        # Analyze duration distribution
        durations = []
        file_durations = {}
        
        for suite in result.test_suites:
            file_path = suite.name
            file_durations[file_path] = []
            
            for test in suite.test_cases:
                duration = test.duration or 0
                durations.append(duration)
                file_durations[file_path].append(duration)
                
                # Categorize performance
                if duration < 1.0:
                    analysis['performance_categories']['fast'] += 1
                elif duration < 5.0:
                    analysis['performance_categories']['medium'] += 1
                elif duration < 30.0:
                    analysis['performance_categories']['slow'] += 1
                else:
                    analysis['performance_categories']['very_slow'] += 1
        
        # Duration statistics
        if durations:
            analysis['duration_distribution'] = {
                'min': min(durations),
                'max': max(durations),
                'mean': sum(durations) / len(durations),
                'median': sorted(durations)[len(durations) // 2],
                'total': sum(durations)
            }
        
        # File performance analysis
        for file_path, file_durs in file_durations.items():
            if file_durs:
                analysis['file_performance'][file_path] = {
                    'total_duration': sum(file_durs),
                    'avg_duration': sum(file_durs) / len(file_durs),
                    'test_count': len(file_durs),
                    'slowest_test': max(file_durs)
                }
        
        return analysis
    
    def _generate_performance_recommendations(self, result: TestExecutionResult) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []
        
        # Check for slow tests
        if len(result.slow_tests) > 0:
            recommendations.append(
                f"Consider optimizing {len(result.slow_tests)} slow tests "
                f"(>{self.slow_test_threshold}s execution time)"
            )
        
        # Check for very slow tests
        very_slow_tests = [t for t in result.slow_tests if (t.duration or 0) > 30]
        if very_slow_tests:
            recommendations.append(
                f"Investigate {len(very_slow_tests)} very slow tests (>30s) - "
                "consider breaking into smaller tests or using fixtures"
            )
        
        # Check parallel execution potential
        if result.total_tests > 10 and result.total_duration and result.total_duration > 60:
            recommendations.append(
                "Consider enabling parallel test execution to reduce total runtime"
            )
        
        # Check for test distribution
        if result.test_suites:
            largest_suite = max(result.test_suites, key=lambda s: len(s.test_cases))
            if len(largest_suite.test_cases) > 50:
                recommendations.append(
                    f"Consider splitting large test file '{largest_suite.name}' "
                    f"({len(largest_suite.test_cases)} tests) into smaller modules"
                )
        
        return recommendations
    
    def run_benchmark(self, test_case: TestCase, iterations: int = 5) -> Dict[str, Any]:
        """Run benchmarking analysis on a specific test."""
        benchmark_results = {
            'test_id': test_case.id,
            'iterations': iterations,
            'execution_times': [],
            'memory_usage': [],
            'statistics': {}
        }
        
        self.logger.info(f"Running benchmark for {test_case.name} ({iterations} iterations)")
        
        for i in range(iterations):
            # Start profiling
            self.start_profiling(test_case)
            
            # This would need integration with actual test execution
            # For now, simulate benchmark timing
            start_time = time.time()
            time.sleep(0.01)  # Simulate test execution
            end_time = time.time()
            
            execution_time = end_time - start_time
            
            # Stop profiling
            metrics = self.stop_profiling(test_case)
            
            benchmark_results['execution_times'].append(execution_time)
            benchmark_results['memory_usage'].append(metrics.memory_usage_mb or 0)
        
        # Calculate statistics
        execution_times = benchmark_results['execution_times']
        benchmark_results['statistics'] = {
            'min_time': min(execution_times),
            'max_time': max(execution_times),
            'mean_time': sum(execution_times) / len(execution_times),
            'std_dev': self._calculate_std_dev(execution_times),
            'coefficient_of_variation': self._calculate_cv(execution_times)
        }
        
        return benchmark_results
    
    def _calculate_std_dev(self, values: List[float]) -> float:
        """Calculate standard deviation."""
        if len(values) < 2:
            return 0.0
        
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
        return variance ** 0.5
    
    def _calculate_cv(self, values: List[float]) -> float:
        """Calculate coefficient of variation."""
        if not values:
            return 0.0
        
        mean = sum(values) / len(values)
        if mean == 0:
            return 0.0
        
        std_dev = self._calculate_std_dev(values)
        return (std_dev / mean) * 100