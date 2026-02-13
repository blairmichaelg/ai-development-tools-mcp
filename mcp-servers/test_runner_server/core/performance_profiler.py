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
import contextlib

from ..models import PerformanceMetrics, TestCase, TestExecutionResult, TestFramework


class PerformanceProfiler:
    """Advanced performance profiling for test execution."""
    
    def __init__(self, enable_detailed_profiling: bool = False, detailed_profiling: bool = None, logger: Optional[logging.Logger] = None, **kwargs):
        self.enable_detailed_profiling = enable_detailed_profiling if detailed_profiling is None else detailed_profiling
        self.detailed_profiling = self.enable_detailed_profiling
        self.logger = logger or logging.getLogger(__name__)
        
        # Profiling configuration
        self.benchmark_iterations = kwargs.get('benchmark_iterations', 3)
        self.memory_threshold_mb = kwargs.get('memory_threshold_mb', 100.0)
        self.execution_threshold_seconds = kwargs.get('execution_threshold_seconds', 1.0)
        self.active_profiles = {}
        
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
        
        profile_data = {
            'test_id': test_case.id,
            'start_time': datetime.now().isoformat(),
            'memory_snapshots': [],
            'cpu_samples': [],
            'gc_stats': []
        }
        self.active_profiles[test_case.id] = profile_data
        
        # Start memory tracking
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        tracemalloc.start()
        
        # Start monitoring thread
        self.monitor_stop_event.clear()
        if self.monitor_thread is None or not self.monitor_thread.is_alive():
            self.monitor_thread = threading.Thread(
                target=self._monitor_resources,
                daemon=True
            )
            self.monitor_thread.start()
        
        self.logger.debug(f"Started profiling for test: {test_case.name}")

    def get_current_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def get_current_cpu_time(self) -> float:
        """Get current CPU time in seconds."""
        process = psutil.Process()
        times = process.cpu_times()
        return times.user + times.system

    @contextlib.contextmanager
    def profile_context(self, test_id: str):
        """Context manager for profiling a block of code."""
        # Create a dummy test case for the context
        dummy_test = TestCase(
            id=test_id,
            name=test_id,
            location=None, # type: ignore
            metadata=None, # type: ignore
            framework=TestFramework.PYTEST
        )
        
        class ProfileResult:
             def __init__(self):
                 self.execution_time = 0.0
                 self.memory_usage_mb = 0.0
        
        result = ProfileResult()
        
        self.start_profiling(dummy_test)
        try:
            yield result
        finally:
            metrics = self.stop_profiling(dummy_test)
            result.execution_time = metrics.execution_time
            result.memory_usage_mb = metrics.memory_usage_mb

    def profile_test_execution(self, test_case: TestCase, func: Callable) -> PerformanceMetrics:
        """Profile execution of a test function."""
        self.start_profiling(test_case)
        try:
            func()
        finally:
            metrics = self.stop_profiling(test_case)
        return metrics

    def benchmark_test_execution(self, test_case: TestCase, func: Callable) -> Dict[str, Any]:
        """Benchmark test execution."""
        benchmark_results = {
            'iterations': self.benchmark_iterations,
            'execution_times': [],
            'metrics_per_iteration': []
        }
        
        for _ in range(self.benchmark_iterations):
            metrics = self.profile_test_execution(test_case, func)
            benchmark_results['execution_times'].append(metrics.execution_time)
            benchmark_results['metrics_per_iteration'].append(metrics)
            
        execution_times = benchmark_results['execution_times']
        benchmark_results.update({
             'average_time': sum(execution_times) / len(execution_times),
             'min_time': min(execution_times),
             'max_time': max(execution_times),
             'std_deviation': self._calculate_std_dev(execution_times)
        })
        return benchmark_results

    def profile_memory_allocations(self, func: Callable) -> Dict[str, Any]:
        """Profile memory allocations."""
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        tracemalloc.start()
        
        start_mem = self.get_current_memory_usage()
        try:
            func()
        finally:
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
        return {
            "total_allocations": current,
            "peak_memory": peak,
            "allocation_timeline": [] 
        }

    def compare_performance_metrics(self, baseline: PerformanceMetrics, current: PerformanceMetrics) -> Dict[str, float]:
        """Compare two performance metrics."""
        def calc_change(base, curr):
            if not base: return 0.0
            return ((curr - base) / base) * 100.0
            
        return {
            "execution_time_change": calc_change(baseline.execution_time, current.execution_time),
            "memory_usage_change": calc_change(baseline.memory_usage_mb, current.memory_usage_mb),
            "cpu_usage_change": calc_change(baseline.cpu_usage_percent, current.cpu_usage_percent),
            "overall_performance_change": 0.0
        }

    def get_system_performance_info(self) -> Dict[str, Any]:
        info = self._get_system_info()
        info.update({
            "memory_total_gb": info["memory_total"] / (1024**3),
            "memory_available_gb": info["memory_available"] / (1024**3),
            "memory_used_percent": psutil.virtual_memory().percent,
            "cpu_usage_percent": psutil.cpu_percent()
        })
        return info

    def track_gc_performance(self, func: Callable) -> Dict[str, Any]:
        gc.collect()
        start_stats = gc.get_stats()
        start_time = time.time()
        
        func()
        
        end_time = time.time()
        end_stats = gc.get_stats()
        
        return {
            "gc_collections_before": sum(s['collections'] for s in start_stats),
            "gc_collections_after": sum(s['collections'] for s in end_stats),
            "gc_time": end_time - start_time, 
            "objects_collected": sum(s['collected'] for s in end_stats) - sum(s['collected'] for s in start_stats)
        }

    def profile_io_performance(self, func: Callable) -> Dict[str, Any]:
        start_time = time.time()
        func()
        end_time = time.time()
        
        try:
            io_counters = psutil.Process().io_counters()
            io_ops = io_counters.read_count + io_counters.write_count
        except:
            io_ops = 0
            
        return {
            "execution_time": end_time - start_time,
            "io_operations": io_ops 
        }

    def analyze_performance_bottlenecks(self, metrics: PerformanceMetrics) -> List[Dict[str, Any]]:
        bottlenecks = []
        if metrics.execution_time > self.execution_threshold_seconds:
            bottlenecks.append({"type": "slow_execution", "severity": "high", "description": "Slow", "recommendations": []})
        if metrics.memory_usage_mb and metrics.memory_usage_mb > self.memory_threshold_mb:
            bottlenecks.append({"type": "high_memory_usage", "severity": "medium", "description": "High Mem", "recommendations": []})
        if metrics.cpu_usage_percent and metrics.cpu_usage_percent > 80:
             bottlenecks.append({"type": "high_cpu_usage", "severity": "medium", "description": "High CPU", "recommendations": []})
        return bottlenecks
        
    def detect_performance_issues(self, metrics: PerformanceMetrics) -> List[Dict[str, Any]]:
        return self.analyze_performance_bottlenecks(metrics)

    def get_performance_statistics(self, metrics_list: List[PerformanceMetrics]) -> Dict[str, Any]:
        if not metrics_list: return {}
        
        exec_times = [m.execution_time for m in metrics_list]
        
        return {
            "count": len(metrics_list),
            "execution_time": {
                "min": min(exec_times),
                "max": max(exec_times),
                "mean": sum(exec_times) / len(exec_times),
                "median": sorted(exec_times)[len(exec_times)//2],
                "std_dev": self._calculate_std_dev(exec_times)
            },
            "memory_usage": {},
            "cpu_usage": {}
        }
    
    def stop_profiling(self, test_case: TestCase) -> PerformanceMetrics:
        """Stop profiling and return performance metrics."""
        if not self.is_profiling:
            return PerformanceMetrics(execution_time=0.0)
            
        profile_data = self.active_profiles.get(test_case.id)
        if not profile_data:
             self.logger.warning(f"No active profile found for test {test_case.id}")
             return PerformanceMetrics(execution_time=0.0)
        
        # Stop monitoring (only if no other profiles active? or just let it run?)
        # For simplicity, if this is the last one, stop thread? 
        # But thread checks active_profiles empty.
        
        # Get final memory snapshot
        if tracemalloc.is_tracing():
            current, peak = tracemalloc.get_traced_memory()
            # Don't stop tracing if others need it? Tracing is global.
            # If multiple tests run in parallel, stopping tracing affects all.
            # This implementation assumes sequential start/stop for now regarding tracemalloc stop.
            # Or just snapshot.
            
            profile_data['final_memory'] = {
                'current_mb': current / 1024 / 1024,
                'peak_mb': peak / 1024 / 1024
            }
        
        # Calculate metrics
        metrics = self._calculate_performance_metrics(profile_data)
        
        # Save detailed profile if enabled
        if self.enable_detailed_profiling:
            self._save_detailed_profile(test_case, profile_data)
        
        # Remove from active profiles
        if test_case.id in self.active_profiles:
            del self.active_profiles[test_case.id]
            
        if not self.active_profiles:
            self.is_profiling = False
            if tracemalloc.is_tracing():
                tracemalloc.stop()
        
        self.logger.debug(f"Stopped profiling for test: {test_case.name}")
        
        return metrics
    
    def _monitor_resources(self):
        """Monitor system resources during test execution."""
        process = psutil.Process()
        start_time_ref = time.time()
        
        while not self.monitor_stop_event.is_set():
            if not self.active_profiles:
                time.sleep(0.1)
                continue
                
            try:
                # CPU usage
                cpu_percent = process.cpu_percent()
                # Memory usage
                memory_info = process.memory_info()
                memory_mb = memory_info.rss / 1024 / 1024
                memory_percent = process.memory_percent()
                # GC stats
                gc_stats = gc.get_stats()
                
                timestamp = time.time()
                
                # Update all active profiles
                for profile in self.active_profiles.values():
                    # Calculate relative time for this profile
                    profile_start = datetime.fromisoformat(profile['start_time']).timestamp()
                    rel_time = timestamp - profile_start
                    
                    profile['cpu_samples'].append({
                        'timestamp': rel_time,
                        'cpu_percent': cpu_percent
                    })
                    
                    profile['memory_snapshots'].append({
                        'timestamp': rel_time,
                        'memory_mb': memory_mb,
                        'memory_percent': memory_percent
                    })
                    
                    if gc_stats:
                        profile['gc_stats'].append({
                            'timestamp': rel_time,
                            'collections': sum(stat['collections'] for stat in gc_stats),
                            'collected': sum(stat['collected'] for stat in gc_stats),
                            'uncollectable': sum(stat['uncollectable'] for stat in gc_stats)
                        })
                
                # Sample every 0.1 seconds
                time.sleep(0.1)
                
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Process might have ended
                break
            except Exception as e:
                self.logger.error(f"Error monitoring resources: {e}")
                break
    
    def _calculate_performance_metrics(self, profile_data: Dict[str, Any]) -> PerformanceMetrics:
        """Calculate performance metrics from collected data."""
        
        # Execution time
        start_time = datetime.fromisoformat(profile_data['start_time'])
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Memory metrics
        memory_snapshots = profile_data.get('memory_snapshots', [])
        peak_memory = 0.0
        avg_memory = 0.0
        
        if memory_snapshots:
            memory_values = [snap['memory_mb'] for snap in memory_snapshots]
            peak_memory = max(memory_values)
            avg_memory = sum(memory_values) / len(memory_values)
        
        # CPU metrics
        cpu_samples = profile_data.get('cpu_samples', [])
        avg_cpu = 0.0
        
        if cpu_samples:
            cpu_values = [sample['cpu_percent'] for sample in cpu_samples]
            avg_cpu = sum(cpu_values) / len(cpu_values)
        
        # GC metrics
        gc_stats = profile_data.get('gc_stats', [])
        gc_collections = 0
        
        if gc_stats and len(gc_stats) > 1:
            # Calculate total collections during test
            first_stats = gc_stats[0]
            last_stats = gc_stats[-1]
            gc_collections = last_stats.get('collections', 0) - first_stats.get('collections', 0)
        
        # Memory allocations (from tracemalloc if available)
        memory_allocations = None
        final_memory = profile_data.get('final_memory', {})
        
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
    
    def _save_detailed_profile(self, test_case: TestCase, profile_data: Dict[str, Any]):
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
            'profiling_data': profile_data,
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
    
    def generate_performance_report(self, test_cases: List[TestCase], metrics_list: List[PerformanceMetrics]) -> Dict[str, Any]:
        """Generate performance report from list of tests and metrics."""
        # Create a dummy result to reuse internal logic or just build it manually since arguments differ
        # Use simple manual build to match test expectations
        
        # Calculate summary
        total_tests = len(test_cases)
        total_execution_time = sum(m.execution_time for m in metrics_list)
        total_memory = sum(m.memory_usage_mb or 0 for m in metrics_list)
        
        # Identify slow tests
        slow_tests = []
        for tc, m in zip(test_cases, metrics_list):
            if m.execution_time > self.execution_threshold_seconds:
                 slow_tests.append({
                     "name": tc.name,
                     "execution_time": m.execution_time
                 })
        slow_tests.sort(key=lambda x: x["execution_time"], reverse=True)

        return {
            "summary": {
                "total_tests": total_tests,
                "average_execution_time": total_execution_time / total_tests if total_tests else 0,
                "total_execution_time": total_execution_time,
                "average_memory_usage": total_memory / total_tests if total_tests else 0
            },
            "slowest_tests": slow_tests,
            "memory_intensive_tests": [], # Placeholder
            "performance_trends": {}, # Placeholder
            "recommendations": [] # Placeholder
        }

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