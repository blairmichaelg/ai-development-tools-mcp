"""
AST caching system for semantic-refactor server.

Provides efficient caching of parsed AST trees to avoid redundant parsing.
"""

import ast
import hashlib
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

from .errors import CacheError, FileAnalysisError
from .config import get_config

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Represents a cached AST entry."""
    ast_tree: ast.AST
    file_hash: str
    file_size: int
    timestamp: float
    parse_time: float
    ttl: float
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return time.time() - self.timestamp > self.ttl
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization (excluding AST)."""
        return {
            'file_hash': self.file_hash,
            'file_size': self.file_size,
            'timestamp': self.timestamp,
            'parse_time': self.parse_time,
            'ttl': self.ttl,
            'expired': self.is_expired()
        }


class ASTCache:
    """
    High-performance cache for AST trees.
    
    Features:
    - File hash-based cache keys
    - TTL (time-to-live) expiration
    - Memory-only storage (AST objects aren't serializable)
    - Automatic cleanup of expired entries
    - File modification detection
    - Parse time tracking
    """
    
    def __init__(self, ttl: Optional[int] = None, max_entries: Optional[int] = None):
        """
        Initialize AST cache.
        
        Args:
            ttl: Time-to-live in seconds (uses config default if None)
            max_entries: Maximum cache entries (uses config default if None)
        """
        config = get_config()
        
        self.ttl = ttl or config.cache_ttl
        self.max_entries = max_entries or config.cache_max_entries
        self.enabled = config.cache_enabled
        
        # In-memory cache
        self._cache: Dict[str, CacheEntry] = {}
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'errors': 0,
            'total_parse_time_saved': 0.0
        }
    
    def _calculate_file_hash(self, file_path: str) -> Tuple[str, int]:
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
                           cache_key=file_path, operation="hash_calculation") from e
    
    def _generate_cache_key(self, file_path: str) -> str:
        """Generate cache key for file path."""
        # Use absolute path for consistent keys
        abs_path = str(Path(file_path).resolve())
        return hashlib.md5(abs_path.encode()).hexdigest()
    
    def get(self, file_path: str) -> Optional[ast.AST]:
        """
        Get cached AST if valid.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Cached AST or None if not found/expired/invalid
        """
        if not self.enabled:
            return None
        
        try:
            cache_key = self._generate_cache_key(file_path)
            
            # Check if cached
            if cache_key not in self._cache:
                self.stats['misses'] += 1
                return None
            
            entry = self._cache[cache_key]
            
            # Check if expired
            if entry.is_expired():
                del self._cache[cache_key]
                logger.debug(f"Cache entry expired: {cache_key}")
                self.stats['misses'] += 1
                return None
            
            # Verify file hasn't changed
            try:
                current_hash, current_size = self._calculate_file_hash(file_path)
                if current_hash != entry.file_hash or current_size != entry.file_size:
                    del self._cache[cache_key]
                    logger.debug(f"File changed, cache invalidated: {file_path}")
                    self.stats['misses'] += 1
                    return None
            except CacheError:
                # File might be deleted, remove from cache
                del self._cache[cache_key]
                self.stats['misses'] += 1
                return None
            
            self.stats['hits'] += 1
            self.stats['total_parse_time_saved'] += entry.parse_time
            logger.debug(f"Cache hit: {cache_key} (saved {entry.parse_time:.3f}s)")
            return entry.ast_tree
            
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            self.stats['errors'] += 1
            return None
    
    def set(self, file_path: str, ast_tree: ast.AST, parse_time: float = 0.0) -> None:
        """
        Cache AST tree.
        
        Args:
            file_path: Path to Python file
            ast_tree: Parsed AST tree
            parse_time: Time taken to parse (for statistics)
        """
        if not self.enabled:
            return
        
        try:
            cache_key = self._generate_cache_key(file_path)
            file_hash, file_size = self._calculate_file_hash(file_path)
            
            entry = CacheEntry(
                ast_tree=ast_tree,
                file_hash=file_hash,
                file_size=file_size,
                timestamp=time.time(),
                parse_time=parse_time,
                ttl=self.ttl
            )
            
            # Check if we need to evict entries
            if len(self._cache) >= self.max_entries:
                self._evict_oldest()
            
            # Store in cache
            self._cache[cache_key] = entry
            
            logger.debug(f"Cached AST: {cache_key} (parse time: {parse_time:.3f}s)")
            
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            self.stats['errors'] += 1
    
    def get_or_parse(self, file_path: str) -> ast.AST:
        """
        Get cached AST or parse and cache it.
        
        Args:
            file_path: Path to Python file
            
        Returns:
            AST tree (cached or newly parsed)
            
        Raises:
            FileAnalysisError: If file cannot be parsed
        """
        # Try to get from cache first
        cached_ast = self.get(file_path)
        if cached_ast is not None:
            return cached_ast
        
        # Parse and cache
        try:
            start_time = time.time()
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            ast_tree = ast.parse(content, filename=file_path)
            parse_time = time.time() - start_time
            
            # Cache the result
            self.set(file_path, ast_tree, parse_time)
            
            logger.debug(f"Parsed and cached: {file_path} ({parse_time:.3f}s)")
            return ast_tree
            
        except SyntaxError as e:
            raise FileAnalysisError(f"Python syntax error in {file_path}: {e}", file_path=file_path) from e
        except Exception as e:
            raise FileAnalysisError(f"Error parsing {file_path}: {e}", file_path=file_path) from e
    
    def invalidate(self, file_path: str) -> bool:
        """
        Invalidate cache entry for a file.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if entry was found and removed
        """
        try:
            cache_key = self._generate_cache_key(file_path)
            
            if cache_key in self._cache:
                del self._cache[cache_key]
                logger.debug(f"Invalidated cache entry: {cache_key}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
            self.stats['errors'] += 1
            return False
    
    def clear(self) -> None:
        """Clear all cache entries."""
        try:
            self._cache.clear()
            
            # Reset stats except cumulative ones
            hits = self.stats['hits']
            misses = self.stats['misses']
            parse_time_saved = self.stats['total_parse_time_saved']
            
            self.stats = {
                'hits': hits,
                'misses': misses,
                'evictions': 0,
                'errors': 0,
                'total_parse_time_saved': parse_time_saved
            }
            
            logger.info("AST cache cleared")
            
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
        self.stats['evictions'] += 1
        logger.debug(f"Evicted oldest cache entry: {oldest_key}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests) if total_requests > 0 else 0
        
        # Calculate average parse time saved per hit
        avg_parse_time_saved = (
            self.stats['total_parse_time_saved'] / self.stats['hits'] 
            if self.stats['hits'] > 0 else 0
        )
        
        return {
            'enabled': self.enabled,
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'hit_rate': round(hit_rate * 100, 2),
            'evictions': self.stats['evictions'],
            'errors': self.stats['errors'],
            'entries': len(self._cache),
            'max_entries': self.max_entries,
            'ttl': self.ttl,
            'total_parse_time_saved': round(self.stats['total_parse_time_saved'], 3),
            'avg_parse_time_saved_per_hit': round(avg_parse_time_saved, 3)
        }
    
    def get_entry_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get information about a cached entry."""
        try:
            cache_key = self._generate_cache_key(file_path)
            entry = self._cache.get(cache_key)
            
            if entry:
                return entry.to_dict()
            else:
                return None
                
        except Exception as e:
            logger.error(f"Error getting entry info: {e}")
            return None


# Global cache instance
_global_cache: Optional[ASTCache] = None


def get_ast_cache() -> ASTCache:
    """Get the global AST cache instance."""
    global _global_cache
    
    if _global_cache is None:
        config = get_config()
        _global_cache = ASTCache(
            ttl=config.cache_ttl,
            max_entries=config.cache_max_entries
        )
    
    return _global_cache


def set_ast_cache(cache: ASTCache) -> None:
    """Set the global AST cache instance."""
    global _global_cache
    _global_cache = cache


def reset_ast_cache() -> None:
    """Reset to default AST cache."""
    global _global_cache
    if _global_cache:
        _global_cache.clear()
    _global_cache = None


def parse_python_file(file_path: str) -> ast.AST:
    """
    Convenience function to parse a Python file with caching.
    
    Args:
        file_path: Path to Python file
        
    Returns:
        AST tree
        
    Raises:
        FileAnalysisError: If file cannot be parsed
    """
    cache = get_ast_cache()
    return cache.get_or_parse(file_path)