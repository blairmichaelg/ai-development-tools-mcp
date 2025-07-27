"""
Caching system for doc-validation server.

Provides file hash-based caching to avoid redundant processing
of unchanged files and improve performance.
"""

import hashlib
import json
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Callable, Union
from dataclasses import dataclass, asdict

from .errors import CacheError
from .config import get_config

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Represents a cached validation result."""
    value: Any
    timestamp: float
    file_hash: str
    file_size: int
    ttl: float
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return time.time() - self.timestamp > self.ttl
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CacheEntry':
        """Create from dictionary."""
        return cls(**data)


class ValidationCache:
    """
    High-performance cache for validation results.
    
    Features:
    - File hash-based cache keys
    - TTL (time-to-live) expiration
    - Memory and optional disk persistence
    - Automatic cleanup of expired entries
    - File modification detection
    """
    
    def __init__(self, ttl: Optional[int] = None, max_entries: Optional[int] = None,
                 persist_to_disk: bool = False, cache_dir: Optional[Path] = None):
        """
        Initialize validation cache.
        
        Args:
            ttl: Time-to-live in seconds (uses config default if None)
            max_entries: Maximum cache entries (uses config default if None)  
            persist_to_disk: Whether to persist cache to disk
            cache_dir: Directory for disk cache (uses temp if None)
        """
        config = get_config()
        
        self.ttl = ttl or config.cache_ttl
        self.max_entries = max_entries or config.cache_max_entries
        self.persist_to_disk = persist_to_disk
        
        # In-memory cache
        self._cache: Dict[str, CacheEntry] = {}
        
        # Disk cache setup
        if persist_to_disk:
            if cache_dir:
                self.cache_dir = Path(cache_dir)
            else:
                import tempfile
                self.cache_dir = Path(tempfile.gettempdir()) / "doc_validation_cache"
            
            self.cache_dir.mkdir(exist_ok=True)
            self._load_disk_cache()
        else:
            self.cache_dir = None
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'errors': 0
        }
    
    def _calculate_file_hash(self, file_path: Union[str, Path]) -> tuple[str, int]:
        """
        Calculate SHA-256 hash and size of file.
        
        Args:
            file_path: Path to file
            
        Returns:
            Tuple of (hash_string, file_size)
            
        Raises:
            CacheError: If file cannot be read
        """
        try:
            path = Path(file_path)
            
            if not path.exists():
                raise CacheError(f"File not found for hashing: {file_path}")
            
            hasher = hashlib.sha256()
            file_size = 0
            
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hasher.update(chunk)
                    file_size += len(chunk)
            
            return hasher.hexdigest(), file_size
            
        except Exception as e:
            raise CacheError(f"Error calculating file hash: {e}", 
                           cache_key=str(file_path), operation="hash_calculation") from e
    
    def _generate_cache_key(self, file_path: Union[str, Path], 
                          validator_name: str, extra_params: Optional[Dict] = None) -> str:
        """
        Generate cache key for file and validation parameters.
        
        Args:
            file_path: Path to file being validated
            validator_name: Name of validator being used
            extra_params: Additional parameters affecting validation
            
        Returns:
            Cache key string
        """
        key_parts = [str(file_path), validator_name]
        
        if extra_params:
            # Sort params for consistent key generation
            sorted_params = json.dumps(extra_params, sort_keys=True)
            key_parts.append(sorted_params)
        
        key_string = "|".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, file_path: Union[str, Path], validator_name: str, 
            extra_params: Optional[Dict] = None) -> Optional[Any]:
        """
        Get cached result if valid.
        
        Args:
            file_path: Path to file
            validator_name: Name of validator
            extra_params: Additional validation parameters
            
        Returns:
            Cached result or None if not found/expired/invalid
        """
        try:
            cache_key = self._generate_cache_key(file_path, validator_name, extra_params)
            
            # Check in-memory cache first
            if cache_key in self._cache:
                entry = self._cache[cache_key]
                
                # Check if expired
                if entry.is_expired():
                    del self._cache[cache_key]
                    if self.persist_to_disk:
                        self._remove_from_disk(cache_key)
                    logger.debug(f"Cache entry expired: {cache_key}")
                    self.stats['misses'] += 1
                    return None
                
                # Verify file hasn't changed
                try:
                    current_hash, current_size = self._calculate_file_hash(file_path)
                    if current_hash != entry.file_hash or current_size != entry.file_size:
                        del self._cache[cache_key]
                        if self.persist_to_disk:
                            self._remove_from_disk(cache_key)
                        logger.debug(f"File changed, cache invalidated: {file_path}")
                        self.stats['misses'] += 1
                        return None
                except CacheError:
                    # File might be deleted, remove from cache
                    del self._cache[cache_key]
                    if self.persist_to_disk:
                        self._remove_from_disk(cache_key)
                    self.stats['misses'] += 1
                    return None
                
                self.stats['hits'] += 1
                logger.debug(f"Cache hit: {cache_key}")
                return entry.value
            
            # Check disk cache if enabled
            if self.persist_to_disk:
                disk_entry = self._load_from_disk(cache_key)
                if disk_entry:
                    # Add back to memory cache
                    self._cache[cache_key] = disk_entry
                    self.stats['hits'] += 1
                    return disk_entry.value
            
            self.stats['misses'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            self.stats['errors'] += 1
            return None
    
    def set(self, file_path: Union[str, Path], validator_name: str, 
            result: Any, extra_params: Optional[Dict] = None) -> None:
        """
        Cache validation result.
        
        Args:
            file_path: Path to file
            validator_name: Name of validator
            result: Result to cache
            extra_params: Additional validation parameters
        """
        try:
            cache_key = self._generate_cache_key(file_path, validator_name, extra_params)
            file_hash, file_size = self._calculate_file_hash(file_path)
            
            entry = CacheEntry(
                value=result,
                timestamp=time.time(),
                file_hash=file_hash,
                file_size=file_size,
                ttl=self.ttl
            )
            
            # Check if we need to evict entries
            if len(self._cache) >= self.max_entries:
                self._evict_oldest()
            
            # Store in memory
            self._cache[cache_key] = entry
            
            # Store on disk if enabled
            if self.persist_to_disk:
                self._save_to_disk(cache_key, entry)
            
            logger.debug(f"Cached result: {cache_key}")
            
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            self.stats['errors'] += 1
    
    def get_or_compute(self, file_path: Union[str, Path], validator_name: str,
                      compute_func: Callable, extra_params: Optional[Dict] = None) -> Any:
        """
        Get cached result or compute and cache it.
        
        Args:
            file_path: Path to file
            validator_name: Name of validator
            compute_func: Function to compute result if not cached
            extra_params: Additional validation parameters
            
        Returns:
            Validation result (cached or computed)
        """
        # Try to get from cache first
        result = self.get(file_path, validator_name, extra_params)
        
        if result is not None:
            return result
        
        # Compute and cache result
        try:
            result = compute_func()
            self.set(file_path, validator_name, result, extra_params)
            return result
        except Exception as e:
            logger.error(f"Error computing result for caching: {e}")
            raise
    
    def invalidate(self, file_path: Union[str, Path], validator_name: Optional[str] = None) -> None:
        """
        Invalidate cache entries for a file.
        
        Args:
            file_path: Path to file
            validator_name: Specific validator to invalidate (all if None)
        """
        try:
            keys_to_remove = []
            
            for cache_key, entry in self._cache.items():
                # Simple check - if file path is in the key
                if str(file_path) in cache_key:
                    if validator_name is None or validator_name in cache_key:
                        keys_to_remove.append(cache_key)
            
            for key in keys_to_remove:
                del self._cache[key]
                if self.persist_to_disk:
                    self._remove_from_disk(key)
            
            logger.debug(f"Invalidated {len(keys_to_remove)} cache entries for {file_path}")
            
        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
            self.stats['errors'] += 1
    
    def clear(self) -> None:
        """Clear all cache entries."""
        try:
            self._cache.clear()
            
            if self.persist_to_disk and self.cache_dir:
                import shutil
                shutil.rmtree(self.cache_dir, ignore_errors=True)
                self.cache_dir.mkdir(exist_ok=True)
            
            # Reset stats
            self.stats = {
                'hits': 0,
                'misses': 0,
                'evictions': 0,
                'errors': 0
            }
            
            logger.info("Cache cleared")
            
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            self.stats['errors'] += 1
    
    def cleanup_expired(self) -> int:
        """
        Remove expired entries from cache.
        
        Returns:
            Number of entries removed
        """
        try:
            expired_keys = []
            
            for cache_key, entry in self._cache.items():
                if entry.is_expired():
                    expired_keys.append(cache_key)
            
            for key in expired_keys:
                del self._cache[key]
                if self.persist_to_disk:
                    self._remove_from_disk(key)
            
            logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
            return len(expired_keys)
            
        except Exception as e:
            logger.error(f"Cache cleanup error: {e}")
            self.stats['errors'] += 1
            return 0
    
    def _evict_oldest(self) -> None:
        """Evict oldest cache entry."""
        if not self._cache:
            return
        
        # Find oldest entry
        oldest_key = min(self._cache.keys(), 
                        key=lambda k: self._cache[k].timestamp)
        
        del self._cache[oldest_key]
        if self.persist_to_disk:
            self._remove_from_disk(oldest_key)
        
        self.stats['evictions'] += 1
        logger.debug(f"Evicted oldest cache entry: {oldest_key}")
    
    def _save_to_disk(self, cache_key: str, entry: CacheEntry) -> None:
        """Save cache entry to disk."""
        if not self.cache_dir:
            return
        
        try:
            cache_file = self.cache_dir / f"{cache_key}.json"
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(entry.to_dict(), f)
        except Exception as e:
            logger.error(f"Error saving cache to disk: {e}")
    
    def _load_from_disk(self, cache_key: str) -> Optional[CacheEntry]:
        """Load cache entry from disk."""
        if not self.cache_dir:
            return None
        
        try:
            cache_file = self.cache_dir / f"{cache_key}.json"
            if cache_file.exists():
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    entry = CacheEntry.from_dict(data)
                    
                    if not entry.is_expired():
                        return entry
                    else:
                        # Remove expired file
                        cache_file.unlink(missing_ok=True)
                        
        except Exception as e:
            logger.error(f"Error loading cache from disk: {e}")
        
        return None
    
    def _remove_from_disk(self, cache_key: str) -> None:
        """Remove cache entry from disk."""
        if not self.cache_dir:
            return
        
        try:
            cache_file = self.cache_dir / f"{cache_key}.json"
            cache_file.unlink(missing_ok=True)
        except Exception as e:
            logger.error(f"Error removing cache from disk: {e}")
    
    def _load_disk_cache(self) -> None:
        """Load all valid entries from disk cache."""
        if not self.cache_dir or not self.cache_dir.exists():
            return
        
        loaded_count = 0
        
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                try:
                    with open(cache_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        entry = CacheEntry.from_dict(data)
                        
                        if not entry.is_expired():
                            cache_key = cache_file.stem
                            self._cache[cache_key] = entry
                            loaded_count += 1
                        else:
                            # Remove expired file
                            cache_file.unlink(missing_ok=True)
                            
                except Exception as e:
                    logger.error(f"Error loading cache file {cache_file}: {e}")
                    # Remove corrupted file
                    cache_file.unlink(missing_ok=True)
            
            logger.info(f"Loaded {loaded_count} cache entries from disk")
            
        except Exception as e:
            logger.error(f"Error loading disk cache: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests) if total_requests > 0 else 0
        
        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'], 
            'hit_rate': round(hit_rate * 100, 2),
            'evictions': self.stats['evictions'],
            'errors': self.stats['errors'],
            'entries': len(self._cache),
            'max_entries': self.max_entries,
            'ttl': self.ttl
        }


# Global cache instance
_global_cache: Optional[ValidationCache] = None


def get_cache() -> ValidationCache:
    """Get the global cache instance."""
    global _global_cache
    
    if _global_cache is None:
        config = get_config()
        _global_cache = ValidationCache(
            ttl=config.cache_ttl,
            max_entries=config.cache_max_entries,
            persist_to_disk=False  # Default to memory-only
        )
    
    return _global_cache


def set_cache(cache: ValidationCache) -> None:
    """Set the global cache instance."""
    global _global_cache
    _global_cache = cache


def reset_cache() -> None:
    """Reset to default cache."""
    global _global_cache
    if _global_cache:
        _global_cache.clear()
    _global_cache = None