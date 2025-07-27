"""
Watch Manager - File system monitoring for continuous testing
"""

import asyncio
import time
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Set
import logging
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileSystemEvent
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False

from ..models import WatchSession, TestCase, TestExecutionResult, TestFilter


class TestFileHandler(FileSystemEventHandler):
    """File system event handler for test-related file changes."""
    
    def __init__(self, watch_manager: 'WatchManager'):
        self.watch_manager = watch_manager
        self.logger = watch_manager.logger
        
    def on_modified(self, event: FileSystemEvent):
        """Handle file modification events."""
        if not event.is_directory:
            self.watch_manager.handle_file_change(event.src_path, 'modified')
    
    def on_created(self, event: FileSystemEvent):
        """Handle file creation events."""
        if not event.is_directory:
            self.watch_manager.handle_file_change(event.src_path, 'created')
    
    def on_deleted(self, event: FileSystemEvent):
        """Handle file deletion events."""
        if not event.is_directory:
            self.watch_manager.handle_file_change(event.src_path, 'deleted')
    
    def on_moved(self, event: FileSystemEvent):
        """Handle file move events."""
        if hasattr(event, 'dest_path') and not event.is_directory:
            self.watch_manager.handle_file_change(event.dest_path, 'moved')


class WatchManager:
    """Intelligent file watching for continuous test execution."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        
        # Watch configuration
        self.watch_patterns = [
            '*.py', '*.yaml', '*.yml', '*.json', '*.toml', '*.txt'
        ]
        self.ignore_patterns = [
            '__pycache__', '*.pyc', '.git', '.venv', 'venv', 
            '.pytest_cache', '.coverage', 'htmlcov', '*.log'
        ]
        
        # Watch state
        self.is_watching = False
        self.watch_sessions: Dict[str, WatchSession] = {}
        self.active_session: Optional[WatchSession] = None
        
        # File system monitoring
        self.observer: Optional[Observer] = None
        self.file_handler: Optional[TestFileHandler] = None
        
        # Change detection
        self.pending_changes: Set[str] = set()
        self.last_change_time: Optional[datetime] = None
        self.debounce_delay = 2.0  # seconds
        self.debounce_timer: Optional[threading.Timer] = None
        
        # Test execution integration
        self.test_executor: Optional[Callable] = None
        self.discovery_engine: Optional[Callable] = None
        
        # Watch statistics
        self.total_file_changes = 0
        self.total_test_runs = 0
        self.successful_runs = 0
        
        # Fallback polling for when watchdog is unavailable
        self.polling_thread: Optional[threading.Thread] = None
        self.polling_interval = 1.0  # seconds
        self.file_mtimes: Dict[str, float] = {}
    
    def start_watch_session(
        self,
        watch_paths: List[str],
        test_filter: Optional[TestFilter] = None,
        auto_run: bool = True,
        debounce_delay: float = 2.0
    ) -> WatchSession:
        """Start a new file watching session."""
        
        session_id = f"watch_{int(time.time())}"
        self.debounce_delay = debounce_delay
        
        # Create watch session
        session = WatchSession(
            session_id=session_id,
            start_time=datetime.now(),
            watch_patterns=self.watch_patterns.copy()
        )
        
        # Discover files to watch
        watched_files = self._discover_watchable_files(watch_paths)
        session.watched_files = watched_files
        
        self.watch_sessions[session_id] = session
        self.active_session = session
        
        # Start file system monitoring
        if WATCHDOG_AVAILABLE:
            self._start_watchdog_monitoring(watch_paths)
        else:
            self.logger.warning("Watchdog not available, using polling mode")
            self._start_polling_monitoring(watch_paths)
        
        self.is_watching = True
        
        self.logger.info(f"Started watch session {session_id} monitoring {len(watched_files)} files")
        
        return session
    
    def stop_watch_session(self, session_id: Optional[str] = None):
        """Stop file watching session."""
        
        if session_id:
            session = self.watch_sessions.get(session_id)
            if session:
                session.is_active = False
        else:
            # Stop active session
            if self.active_session:
                self.active_session.is_active = False
                session_id = self.active_session.session_id
        
        # Stop file system monitoring
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
        
        if self.polling_thread:
            self.is_watching = False
            self.polling_thread.join(timeout=2.0)
            self.polling_thread = None
        
        # Cancel pending debounce timer
        if self.debounce_timer:
            self.debounce_timer.cancel()
            self.debounce_timer = None
        
        self.is_watching = False
        self.active_session = None
        
        self.logger.info(f"Stopped watch session {session_id}")
    
    def _discover_watchable_files(self, watch_paths: List[str]) -> List[str]:
        """Discover all files that should be watched."""
        watchable_files = []
        
        for watch_path in watch_paths:
            path = Path(watch_path)
            
            if path.is_file():
                if self._should_watch_file(str(path)):
                    watchable_files.append(str(path))
            elif path.is_dir():
                # Recursively find watchable files
                for file_path in path.rglob('*'):
                    if file_path.is_file() and self._should_watch_file(str(file_path)):
                        watchable_files.append(str(file_path))
        
        return watchable_files
    
    def _should_watch_file(self, file_path: str) -> bool:
        """Check if a file should be watched."""
        path = Path(file_path)
        
        # Check ignore patterns
        for ignore_pattern in self.ignore_patterns:
            if ignore_pattern in str(path):
                return False
        
        # Check watch patterns
        for watch_pattern in self.watch_patterns:
            if path.match(watch_pattern):
                return True
        
        return False
    
    def _start_watchdog_monitoring(self, watch_paths: List[str]):
        """Start watchdog-based file monitoring."""
        if not WATCHDOG_AVAILABLE:
            return
        
        self.file_handler = TestFileHandler(self)
        self.observer = Observer()
        
        # Add watch paths
        for watch_path in watch_paths:
            path = Path(watch_path)
            if path.exists():
                if path.is_dir():
                    self.observer.schedule(self.file_handler, str(path), recursive=True)
                else:
                    # Watch the parent directory for file changes
                    self.observer.schedule(self.file_handler, str(path.parent), recursive=False)
        
        self.observer.start()
        self.logger.debug("Started watchdog file monitoring")
    
    def _start_polling_monitoring(self, watch_paths: List[str]):
        """Start polling-based file monitoring (fallback)."""
        self.is_watching = True
        
        # Initialize file modification times
        for watch_path in watch_paths:
            path = Path(watch_path)
            if path.is_file() and self._should_watch_file(str(path)):
                try:
                    self.file_mtimes[str(path)] = path.stat().st_mtime
                except OSError:
                    pass
            elif path.is_dir():
                for file_path in path.rglob('*'):
                    if file_path.is_file() and self._should_watch_file(str(file_path)):
                        try:
                            self.file_mtimes[str(file_path)] = file_path.stat().st_mtime
                        except OSError:
                            pass
        
        # Start polling thread
        self.polling_thread = threading.Thread(target=self._polling_worker, daemon=True)
        self.polling_thread.start()
        
        self.logger.debug("Started polling file monitoring")
    
    def _polling_worker(self):
        """Worker thread for polling file changes."""
        while self.is_watching:
            try:
                # Check for file changes
                for file_path, last_mtime in list(self.file_mtimes.items()):
                    try:
                        current_mtime = Path(file_path).stat().st_mtime
                        if current_mtime > last_mtime:
                            self.file_mtimes[file_path] = current_mtime
                            self.handle_file_change(file_path, 'modified')
                    except OSError:
                        # File might have been deleted
                        if file_path in self.file_mtimes:
                            del self.file_mtimes[file_path]
                            self.handle_file_change(file_path, 'deleted')
                
                time.sleep(self.polling_interval)
                
            except Exception as e:
                self.logger.error(f"Error in polling worker: {e}")
                time.sleep(1.0)
    
    def handle_file_change(self, file_path: str, change_type: str):
        """Handle a file system change event."""
        
        if not self.is_watching or not self.active_session:
            return
        
        # Check if we should ignore this file
        if not self._should_watch_file(file_path):
            return
        
        self.logger.debug(f"File {change_type}: {file_path}")
        
        # Add to pending changes
        self.pending_changes.add(file_path)
        self.last_change_time = datetime.now()
        self.total_file_changes += 1
        
        # Reset debounce timer
        if self.debounce_timer:
            self.debounce_timer.cancel()
        
        self.debounce_timer = threading.Timer(
            self.debounce_delay,
            self._trigger_test_run
        )
        self.debounce_timer.start()
    
    def _trigger_test_run(self):
        """Trigger test execution after debounce period."""
        
        if not self.pending_changes or not self.active_session:
            return
        
        changed_files = list(self.pending_changes)
        self.pending_changes.clear()
        
        self.logger.info(f"Triggering test run due to {len(changed_files)} file changes")
        
        # Determine which tests to run based on changed files
        affected_tests = self._determine_affected_tests(changed_files)
        
        # Execute tests asynchronously
        if self.test_executor and affected_tests:
            threading.Thread(
                target=self._execute_tests_async,
                args=(affected_tests, changed_files),
                daemon=True
            ).start()
        
        self.total_test_runs += 1
    
    def _determine_affected_tests(self, changed_files: List[str]) -> List[TestCase]:
        """Determine which tests should run based on changed files."""
        
        if not self.discovery_engine:
            return []
        
        affected_tests = []
        
        for file_path in changed_files:
            path = Path(file_path)
            
            # If it's a test file, run tests in that file
            if self._is_test_file(path):
                # Discover tests in the changed test file
                try:
                    file_tests = self.discovery_engine(str(path))
                    affected_tests.extend(file_tests)
                except Exception as e:
                    self.logger.error(f"Failed to discover tests in {file_path}: {e}")
            
            # If it's a source file, find related test files
            else:
                related_test_files = self._find_related_test_files(path)
                for test_file in related_test_files:
                    try:
                        file_tests = self.discovery_engine(str(test_file))
                        affected_tests.extend(file_tests)
                    except Exception as e:
                        self.logger.error(f"Failed to discover tests in {test_file}: {e}")
        
        # Remove duplicates
        unique_tests = []
        seen_ids = set()
        for test in affected_tests:
            if test.id not in seen_ids:
                unique_tests.append(test)
                seen_ids.add(test.id)
        
        return unique_tests
    
    def _is_test_file(self, file_path: Path) -> bool:
        """Check if a file is a test file."""
        name = file_path.name
        return (name.startswith('test_') or 
                name.endswith('_test.py') or 
                name == 'test.py' or
                'test' in file_path.parts)
    
    def _find_related_test_files(self, source_file: Path) -> List[Path]:
        """Find test files that might be related to a source file."""
        related_tests = []
        
        # Look for corresponding test files
        stem = source_file.stem
        
        # Common test file patterns
        test_patterns = [
            f"test_{stem}.py",
            f"{stem}_test.py",
            f"test{stem}.py"
        ]
        
        # Search in common test directories
        search_dirs = [
            source_file.parent / "tests",
            source_file.parent / "test", 
            source_file.parent.parent / "tests",
            source_file.parent.parent / "test",
            Path("tests"),
            Path("test")
        ]
        
        for search_dir in search_dirs:
            if search_dir.exists() and search_dir.is_dir():
                for pattern in test_patterns:
                    test_file = search_dir / pattern
                    if test_file.exists():
                        related_tests.append(test_file)
                
                # Also check subdirectories
                for subdir in search_dir.iterdir():
                    if subdir.is_dir():
                        for pattern in test_patterns:
                            test_file = subdir / pattern
                            if test_file.exists():
                                related_tests.append(test_file)
        
        return related_tests
    
    def _execute_tests_async(self, tests: List[TestCase], changed_files: List[str]):
        """Execute tests asynchronously."""
        
        try:
            if self.test_executor:
                self.logger.info(f"Running {len(tests)} tests triggered by file changes")
                
                result = self.test_executor(tests)
                
                if result.is_success:
                    self.successful_runs += 1
                    self.logger.info(f"✓ Tests passed ({result.passed_tests}/{result.total_tests})")
                else:
                    self.logger.warning(f"✗ Tests failed ({result.failed_tests} failures, {result.error_tests} errors)")
                
                # Add to session history
                if self.active_session:
                    self.active_session.test_runs.append(result.session_id)
        
        except Exception as e:
            self.logger.error(f"Error executing tests: {e}")
    
    def set_test_executor(self, executor: Callable):
        """Set the test execution function."""
        self.test_executor = executor
    
    def set_discovery_engine(self, discovery: Callable):
        """Set the test discovery function."""
        self.discovery_engine = discovery
    
    def get_watch_status(self) -> Dict[str, Any]:
        """Get current watch status and statistics."""
        
        status = {
            'is_watching': self.is_watching,
            'active_session': self.active_session.session_id if self.active_session else None,
            'watchdog_available': WATCHDOG_AVAILABLE,
            'monitoring_mode': 'watchdog' if WATCHDOG_AVAILABLE and self.observer else 'polling',
            'total_sessions': len(self.watch_sessions),
            'statistics': {
                'total_file_changes': self.total_file_changes,
                'total_test_runs': self.total_test_runs,
                'successful_runs': self.successful_runs,
                'success_rate': (self.successful_runs / max(self.total_test_runs, 1)) * 100
            }
        }
        
        if self.active_session:
            status['active_session_info'] = {
                'session_id': self.active_session.session_id,
                'start_time': self.active_session.start_time.isoformat(),
                'watched_files_count': len(self.active_session.watched_files),
                'test_runs_count': len(self.active_session.test_runs),
                'is_active': self.active_session.is_active
            }
        
        return status
    
    def get_session_history(self) -> List[Dict[str, Any]]:
        """Get history of all watch sessions."""
        
        history = []
        
        for session in self.watch_sessions.values():
            session_info = {
                'session_id': session.session_id,
                'start_time': session.start_time.isoformat(),
                'watched_files_count': len(session.watched_files),
                'test_runs_count': len(session.test_runs),
                'is_active': session.is_active,
                'duration_minutes': (datetime.now() - session.start_time).total_seconds() / 60
            }
            history.append(session_info)
        
        # Sort by start time (newest first)
        history.sort(key=lambda x: x['start_time'], reverse=True)
        
        return history
    
    def cleanup_old_sessions(self, max_age_hours: int = 24):
        """Clean up old inactive watch sessions."""
        
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        sessions_to_remove = []
        for session_id, session in self.watch_sessions.items():
            if not session.is_active and session.start_time < cutoff_time:
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            del self.watch_sessions[session_id]
        
        if sessions_to_remove:
            self.logger.info(f"Cleaned up {len(sessions_to_remove)} old watch sessions")
    
    def force_test_run(self):
        """Force a test run regardless of file changes."""
        
        if not self.active_session:
            self.logger.warning("No active watch session for forced test run")
            return
        
        self.logger.info("Forcing test run (manual trigger)")
        
        # Trigger test run with all discovered tests
        if self.discovery_engine:
            try:
                all_tests = self.discovery_engine(".")  # Discover all tests
                if all_tests and self.test_executor:
                    threading.Thread(
                        target=self._execute_tests_async,
                        args=(all_tests, ["manual_trigger"]),
                        daemon=True
                    ).start()
            except Exception as e:
                self.logger.error(f"Failed to force test run: {e}")