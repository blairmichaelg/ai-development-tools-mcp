"""
Cache Manager - Test result caching and incremental testing
"""

import json
import hashlib
import pickle
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List, Set
import logging

from ..models import TestCase, TestExecutionResult, TestStatus


class CacheManager:
    """Intelligent caching for test results and incremental testing."""
    
    def __init__(self, cache_dir: str = ".pytest_cache/test-runner-2", cache_duration_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.cache_duration = timedelta(hours=cache_duration_hours)
        self.logger = logging.getLogger(__name__)
        
        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Cache files
        self.test_results_cache = self.cache_dir / "test_results.json"
        self.file_hashes_cache = self.cache_dir / "file_hashes.json"
        self.coverage_cache = self.cache_dir / "coverage_data.json"
        self.metadata_cache = self.cache_dir / "cache_metadata.json"
        
        # In-memory caches
        self._test_results: Dict[str, Dict[str, Any]] = {}
        self._file_hashes: Dict[str, str] = {}
        self._coverage_data: Dict[str, Any] = {}
        self._cache_metadata: Dict[str, Any] = {}
        
        self.load_caches()
    
    def load_caches(self):
        """Load all cache data from disk."""
        try:
            # Load test results
            if self.test_results_cache.exists():
                with open(self.test_results_cache, 'r') as f:
                    self._test_results = json.load(f)
            
            # Load file hashes
            if self.file_hashes_cache.exists():
                with open(self.file_hashes_cache, 'r') as f:
                    self._file_hashes = json.load(f)
            
            # Load coverage data
            if self.coverage_cache.exists():
                with open(self.coverage_cache, 'r') as f:
                    self._coverage_data = json.load(f)
            
            # Load metadata
            if self.metadata_cache.exists():
                with open(self.metadata_cache, 'r') as f:
                    self._cache_metadata = json.load(f)
            
            self.logger.debug("Cache data loaded successfully")
            
        except Exception as e:
            self.logger.warning(f"Failed to load cache data: {e}")
            self._initialize_empty_caches()
    
    def _initialize_empty_caches(self):
        """Initialize empty cache structures."""
        self._test_results = {}
        self._file_hashes = {}
        self._coverage_data = {}
        self._cache_metadata = {
            'last_updated': datetime.now().isoformat(),
            'cache_version': '2.0.0'
        }
    
    def save_caches(self):
        """Save all cache data to disk."""
        try:
            # Update metadata
            self._cache_metadata['last_updated'] = datetime.now().isoformat()
            
            # Save test results
            with open(self.test_results_cache, 'w') as f:
                json.dump(self._test_results, f, indent=2)
            
            # Save file hashes
            with open(self.file_hashes_cache, 'w') as f:
                json.dump(self._file_hashes, f, indent=2)
            
            # Save coverage data
            with open(self.coverage_cache, 'w') as f:
                json.dump(self._coverage_data, f, indent=2)
            
            # Save metadata
            with open(self.metadata_cache, 'w') as f:
                json.dump(self._cache_metadata, f, indent=2)
            
            self.logger.debug("Cache data saved successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to save cache data: {e}")
    
    def get_file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file content."""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            return hashlib.sha256(content).hexdigest()
        except Exception as e:
            self.logger.warning(f"Failed to hash file {file_path}: {e}")
            return ""
    
    def has_file_changed(self, file_path: str) -> bool:
        """Check if file has changed since last cache."""
        current_hash = self.get_file_hash(file_path)
        cached_hash = self._file_hashes.get(file_path, "")
        return current_hash != cached_hash
    
    def update_file_hash(self, file_path: str):
        """Update cached hash for file."""
        self._file_hashes[file_path] = self.get_file_hash(file_path)
    
    def get_changed_files(self, file_paths: List[str]) -> Set[str]:
        """Get list of files that have changed since last run."""
        changed_files = set()
        
        for file_path in file_paths:
            if self.has_file_changed(file_path):
                changed_files.add(file_path)
        
        return changed_files
    
    def cache_test_result(self, test_case: TestCase):
        """Cache result of a single test case."""
        test_id = test_case.id
        
        # Create cache entry
        cache_entry = {
            'status': test_case.status.value,
            'duration': test_case.duration,
            'error_message': test_case.error_message,
            'file_hash': self.get_file_hash(test_case.location.file_path),
            'cached_at': datetime.now().isoformat()
        }
        
        self._test_results[test_id] = cache_entry
        
        # Update file hash
        self.update_file_hash(test_case.location.file_path)
    
    def get_cached_test_result(self, test_case: TestCase) -> Optional[Dict[str, Any]]:
        """Get cached result for test case if valid."""
        test_id = test_case.id
        
        if test_id not in self._test_results:
            return None
        
        cached_result = self._test_results[test_id]
        
        # Check if cache is still valid
        if not self._is_cache_valid(cached_result, test_case):
            return None
        
        return cached_result
    
    def _is_cache_valid(self, cached_result: Dict[str, Any], test_case: TestCase) -> bool:
        """Check if cached result is still valid."""
        # Check age
        try:
            cached_at = datetime.fromisoformat(cached_result['cached_at'])
            if datetime.now() - cached_at > self.cache_duration:
                return False
        except (KeyError, ValueError):
            return False
        
        # Check file hash
        current_hash = self.get_file_hash(test_case.location.file_path)
        cached_hash = cached_result.get('file_hash', '')
        
        if current_hash != cached_hash:
            return False
        
        return True
    
    def get_tests_to_run(self, all_tests: List[TestCase], run_all: bool = False) -> List[TestCase]:
        """Determine which tests need to run based on changes and cache."""
        if run_all:
            return all_tests
        
        tests_to_run = []
        
        for test_case in all_tests:
            cached_result = self.get_cached_test_result(test_case)
            
            if cached_result is None:
                # No valid cache, need to run
                tests_to_run.append(test_case)
            elif cached_result['status'] in [TestStatus.FAILED.value, TestStatus.ERROR.value]:
                # Failed tests should be retried
                tests_to_run.append(test_case)
            else:
                # Test passed and cache is valid, can skip
                self.logger.debug(f"Skipping cached test: {test_case.name}")
        
        return tests_to_run
    
    def apply_cached_results(self, test_cases: List[TestCase]) -> List[TestCase]:
        """Apply cached results to test cases that don't need to run."""
        for test_case in test_cases:
            cached_result = self.get_cached_test_result(test_case)
            
            if cached_result and cached_result['status'] == TestStatus.PASSED.value:
                # Apply cached result
                test_case.status = TestStatus.PASSED
                test_case.duration = cached_result.get('duration')
                test_case.start_time = datetime.now()
                test_case.end_time = datetime.now()
        
        return test_cases
    
    def cache_execution_result(self, result: TestExecutionResult):
        """Cache execution result metadata."""
        # Cache individual test results
        for suite in result.test_suites:
            for test_case in suite.test_cases:
                self.cache_test_result(test_case)
        
        # Cache coverage data
        if result.overall_coverage:
            self._coverage_data[result.session_id] = {
                'coverage': result.overall_coverage.to_dict(),
                'file_coverage': {
                    path: cov.to_dict() 
                    for path, cov in result.file_coverage.items()
                },
                'cached_at': datetime.now().isoformat()
            }
        
        # Save to disk
        self.save_caches()
    
    def get_recent_results(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent test execution results."""
        recent_results = []
        
        # Sort by cached_at timestamp
        sorted_results = sorted(
            self._test_results.items(),
            key=lambda x: x[1].get('cached_at', ''),
            reverse=True
        )
        
        for test_id, result in sorted_results[:limit]:
            recent_results.append({
                'test_id': test_id,
                **result
            })
        
        return recent_results
    
    def get_flaky_tests(self, threshold: int = 3) -> List[Dict[str, Any]]:
        """Identify tests that have been failing/passing inconsistently."""
        # This would require tracking test history over multiple runs
        # For now, return empty list - would be enhanced in future versions
        return []
    
    def clear_cache(self, older_than_hours: Optional[int] = None):
        """Clear cache entries, optionally only those older than specified hours."""
        if older_than_hours is None:
            # Clear all
            self._test_results.clear()
            self._file_hashes.clear()
            self._coverage_data.clear()
            self.logger.info("Cleared all cache data")
        else:
            # Clear old entries
            cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
            
            # Filter test results
            filtered_results = {}
            for test_id, result in self._test_results.items():
                try:
                    cached_at = datetime.fromisoformat(result['cached_at'])
                    if cached_at >= cutoff_time:
                        filtered_results[test_id] = result
                except (KeyError, ValueError):
                    pass
            
            removed_count = len(self._test_results) - len(filtered_results)
            self._test_results = filtered_results
            
            self.logger.info(f"Removed {removed_count} old cache entries")
        
        self.save_caches()
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get cache usage statistics."""
        total_tests = len(self._test_results)
        total_files = len(self._file_hashes)
        
        # Calculate cache hit potential
        valid_cached_tests = 0
        for test_id, result in self._test_results.items():
            try:
                cached_at = datetime.fromisoformat(result['cached_at'])
                if datetime.now() - cached_at <= self.cache_duration:
                    valid_cached_tests += 1
            except (KeyError, ValueError):
                pass
        
        return {
            'total_cached_tests': total_tests,
            'valid_cached_tests': valid_cached_tests,
            'total_tracked_files': total_files,
            'cache_hit_rate': (valid_cached_tests / total_tests * 100) if total_tests > 0 else 0,
            'cache_size_mb': self._get_cache_size_mb(),
            'last_updated': self._cache_metadata.get('last_updated'),
            'cache_version': self._cache_metadata.get('cache_version')
        }
    
    def _get_cache_size_mb(self) -> float:
        """Calculate total cache size in MB."""
        total_size = 0
        
        for cache_file in [self.test_results_cache, self.file_hashes_cache, 
                          self.coverage_cache, self.metadata_cache]:
            if cache_file.exists():
                total_size += cache_file.stat().st_size
        
        return total_size / (1024 * 1024)  # Convert to MB