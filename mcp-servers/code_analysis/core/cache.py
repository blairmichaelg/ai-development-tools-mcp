"""
Caching Module
Provides configurable caching mechanisms for analysis results.
"""

import time
import json
import hashlib
import pickle
from abc import ABC, abstractmethod
from functools import wraps, lru_cache
from typing import Any, Dict, Optional, Callable, Union
from collections import OrderedDict
from threading import RLock
from .logger import get_logger

logger = get_logger("cache")


class CacheBackend(ABC):
    """Abstract base class for cache backends."""
    
    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass
    
    @abstractmethod
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache with optional TTL."""
        pass
    
    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        pass
    
    @abstractmethod
    def clear(self) -> None:
        """Clear all cache entries."""
        pass
    
    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        pass


class MemoryCache(CacheBackend):
    """In-memory cache implementation with TTL support."""
    
    def __init__(self, maxsize: int = 256, default_ttl: int = 3600):
        self.maxsize = maxsize
        self.default_ttl = default_ttl
        self._cache: OrderedDict = OrderedDict()
        self._lock = RLock()
        self._stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'evictions': 0
        }
    
    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        """Check if cache entry is expired."""
        if entry.get('ttl') is None:
            return False
        return time.time() > entry['timestamp'] + entry['ttl']
    
    def _evict_expired(self) -> None:
        """Remove expired entries."""
        current_time = time.time()
        expired_keys = []
        
        for key, entry in self._cache.items():
            if entry.get('ttl') and current_time > entry['timestamp'] + entry['ttl']:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self._cache[key]
            self._stats['evictions'] += 1
    
    def _ensure_capacity(self) -> None:
        """Ensure cache doesn't exceed maximum size."""
        while len(self._cache) >= self.maxsize:
            # Remove oldest entry (LRU)
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]
            self._stats['evictions'] += 1
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        with self._lock:
            self._evict_expired()
            
            if key not in self._cache:
                self._stats['misses'] += 1
                logger.log_cache_event('miss', key, hit=False)
                return None
            
            entry = self._cache[key]
            if self._is_expired(entry):
                del self._cache[key]
                self._stats['misses'] += 1
                self._stats['evictions'] += 1
                logger.log_cache_event('expired', key)
                return None
            
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            self._stats['hits'] += 1
            logger.log_cache_event('hit', key, hit=True)
            return entry['value']
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache with optional TTL."""
        with self._lock:
            self._ensure_capacity()
            
            entry = {
                'value': value,
                'timestamp': time.time(),
                'ttl': ttl or self.default_ttl
            }
            
            self._cache[key] = entry
            self._cache.move_to_end(key)
            self._stats['sets'] += 1
            logger.log_cache_event('set', key, ttl=entry['ttl'])
    
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._stats['deletes'] += 1
                logger.log_cache_event('delete', key)
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cache cleared: {count} entries removed")
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        with self._lock:
            self._evict_expired()
            return key in self._cache and not self._is_expired(self._cache[key])
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._stats['hits'] + self._stats['misses']
            hit_rate = self._stats['hits'] / total_requests if total_requests > 0 else 0
            
            return {
                **self._stats,
                'size': len(self._cache),
                'max_size': self.maxsize,
                'hit_rate': round(hit_rate, 3),
                'total_requests': total_requests
            }


try:
    import redis
    
    class RedisCache(CacheBackend):
        """Redis-based cache implementation."""
        
        def __init__(self, redis_url: str = "redis://localhost:6379/0", 
                     prefix: str = "code_analysis:", default_ttl: int = 3600):
            self.redis_client = redis.from_url(redis_url, decode_responses=False)
            self.prefix = prefix
            self.default_ttl = default_ttl
            self._stats = {'hits': 0, 'misses': 0, 'sets': 0, 'deletes': 0}
            
            # Test connection
            try:
                self.redis_client.ping()
                logger.info(f"Connected to Redis at {redis_url}")
            except redis.ConnectionError as e:
                logger.error(f"Failed to connect to Redis: {e}")
                raise
        
        def _make_key(self, key: str) -> str:
            """Create prefixed key."""
            return f"{self.prefix}{key}"
        
        def get(self, key: str) -> Optional[Any]:
            """Get value from cache."""
            try:
                redis_key = self._make_key(key)
                value = self.redis_client.get(redis_key)
                
                if value is None:
                    self._stats['misses'] += 1
                    logger.log_cache_event('miss', key, hit=False)
                    return None
                
                self._stats['hits'] += 1
                logger.log_cache_event('hit', key, hit=True)
                return pickle.loads(value)
                
            except Exception as e:
                logger.error(f"Redis get error for key {key}: {e}")
                self._stats['misses'] += 1
                return None
        
        def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
            """Set value in cache with optional TTL."""
            try:
                redis_key = self._make_key(key)
                serialized_value = pickle.dumps(value)
                ttl_value = ttl or self.default_ttl
                
                self.redis_client.setex(redis_key, ttl_value, serialized_value)
                self._stats['sets'] += 1
                logger.log_cache_event('set', key, ttl=ttl_value)
                
            except Exception as e:
                logger.error(f"Redis set error for key {key}: {e}")
        
        def delete(self, key: str) -> None:
            """Delete value from cache."""
            try:
                redis_key = self._make_key(key)
                deleted = self.redis_client.delete(redis_key)
                if deleted:
                    self._stats['deletes'] += 1
                    logger.log_cache_event('delete', key)
            except Exception as e:
                logger.error(f"Redis delete error for key {key}: {e}")
        
        def clear(self) -> None:
            """Clear all cache entries with prefix."""
            try:
                pattern = f"{self.prefix}*"
                keys = self.redis_client.keys(pattern)
                if keys:
                    count = self.redis_client.delete(*keys)
                    logger.info(f"Redis cache cleared: {count} entries removed")
            except Exception as e:
                logger.error(f"Redis clear error: {e}")
        
        def exists(self, key: str) -> bool:
            """Check if key exists in cache."""
            try:
                redis_key = self._make_key(key)
                return bool(self.redis_client.exists(redis_key))
            except Exception as e:
                logger.error(f"Redis exists error for key {key}: {e}")
                return False
        
        def get_stats(self) -> Dict[str, Any]:
            """Get cache statistics."""
            total_requests = self._stats['hits'] + self._stats['misses']
            hit_rate = self._stats['hits'] / total_requests if total_requests > 0 else 0
            
            stats = {
                **self._stats,
                'hit_rate': round(hit_rate, 3),
                'total_requests': total_requests,
                'backend': 'redis'
            }
            
            try:
                # Add Redis-specific stats
                info = self.redis_client.info()
                stats.update({
                    'redis_memory_used': info.get('used_memory_human', 'unknown'),
                    'redis_connected_clients': info.get('connected_clients', 0),
                    'redis_uptime': info.get('uptime_in_seconds', 0)
                })
            except Exception as e:
                logger.warning(f"Could not get Redis stats: {e}")
            
            return stats

except ImportError:
    logger.info("Redis not available, using memory cache only")
    RedisCache = None


class CacheManager:
    """Manages cache instances and provides caching decorators."""
    
    def __init__(self, backend_type: str = "memory", **kwargs):
        self.backend_type = backend_type
        self.backend = self._create_backend(backend_type, **kwargs)
    
    def _create_backend(self, backend_type: str, **kwargs) -> CacheBackend:
        """Create appropriate cache backend."""
        if backend_type == "memory":
            return MemoryCache(
                maxsize=kwargs.get('maxsize', 256),
                default_ttl=kwargs.get('ttl', 3600)
            )
        elif backend_type == "redis" and RedisCache:
            return RedisCache(
                redis_url=kwargs.get('redis_url', 'redis://localhost:6379/0'),
                default_ttl=kwargs.get('ttl', 3600)
            )
        else:
            logger.warning(f"Unknown cache backend '{backend_type}', falling back to memory")
            return MemoryCache()
    
    def make_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Generate cache key from function name and arguments."""
        # Create a hash of the arguments
        key_data = {
            'func': func_name,
            'args': args,
            'kwargs': sorted(kwargs.items())
        }
        
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        key_hash = hashlib.md5(key_str.encode()).hexdigest()
        
        return f"{func_name}:{key_hash}"
    
    def cached(self, ttl: Optional[int] = None, 
               key_func: Optional[Callable] = None) -> Callable:
        """Decorator for caching function results."""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = self.make_key(func.__name__, args, kwargs)
                
                # Try to get from cache
                start_time = time.time()
                cached_result = self.backend.get(cache_key)
                
                if cached_result is not None:
                    duration = time.time() - start_time
                    logger.log_performance(f"cache_hit_{func.__name__}", duration)
                    return cached_result
                
                # Execute function and cache result
                start_time = time.time()
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                # Cache the result
                self.backend.set(cache_key, result, ttl)
                
                logger.log_performance(f"cache_miss_{func.__name__}", execution_time)
                return result
            
            # Add cache management methods to the wrapped function
            wrapper.cache_clear = lambda: self.backend.clear()
            wrapper.cache_stats = lambda: self.backend.get_stats()
            wrapper.cache_delete = lambda *args, **kwargs: self.backend.delete(
                self.make_key(func.__name__, args, kwargs)
            )
            
            return wrapper
        return decorator
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return self.backend.get_stats()
    
    def clear(self) -> None:
        """Clear all cache."""
        self.backend.clear()


# Global cache manager instance
_cache_manager: Optional[CacheManager] = None


def get_cache_manager(config: Optional[Dict[str, Any]] = None) -> CacheManager:
    """Get or create the global cache manager."""
    global _cache_manager
    
    if _cache_manager is None:
        if config is None:
            try:
                from .config import get_config
                cache_config = get_config().cache
                config = {
                    'backend_type': cache_config.backend,
                    'maxsize': cache_config.maxsize,
                    'ttl': cache_config.ttl,
                    'redis_url': cache_config.redis_url
                }
            except ImportError:
                config = {'backend_type': 'memory'}
        
        _cache_manager = CacheManager(**config)
        logger.info(f"Cache manager initialized with backend: {config.get('backend_type', 'memory')}")
    
    return _cache_manager


def cache(ttl: Optional[int] = None, key_func: Optional[Callable] = None) -> Callable:
    """Convenient caching decorator using global cache manager."""
    manager = get_cache_manager()
    return manager.cached(ttl=ttl, key_func=key_func)


def get_cache_stats() -> Dict[str, Any]:
    """Get global cache statistics."""
    manager = get_cache_manager()
    return manager.get_stats()


def clear_cache() -> None:
    """Clear global cache."""
    manager = get_cache_manager()
    manager.clear()