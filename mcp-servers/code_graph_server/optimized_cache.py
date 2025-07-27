"""
Optimized caching system for code-graph-server.
Implements SQLite-based storage and batch embedding processing.
"""

import os
import sqlite3
import hashlib
import json
import time
import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor
import pickle

logger = logging.getLogger(__name__)

try:
    import torch
    import numpy as np
    from sentence_transformers import SentenceTransformer
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


class EmbeddingCacheManager:
    """Manages embedding caching with SQLite backend for high performance."""
    
    def __init__(self, cache_dir: str):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.db_path = self.cache_dir / "embeddings_cache.db"
        self.model = None
        self.model_name = "all-mpnet-base-v2"
        self.batch_size = 16  # Optimized batch size
        
        self._setup_database()
        self._executor = ThreadPoolExecutor(max_workers=2)
        
    def _setup_database(self):
        """Initialize SQLite database schema."""
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                text_hash TEXT PRIMARY KEY,
                embedding BLOB,
                created_at REAL,
                model_name TEXT
            )
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_created 
            ON embeddings(model_name, created_at)
        """)
        self.conn.commit()
        logger.info(f"Embedding cache database initialized at {self.db_path}")
    
    def _get_text_hash(self, text: str) -> str:
        """Generate stable hash for text content."""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
    
    def _lazy_load_model(self):
        """Load embedding model only when needed."""
        if not TORCH_AVAILABLE:
            logger.warning("Torch not available, semantic features disabled")
            return
            
        if self.model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            start_time = time.time()
            self.model = SentenceTransformer(self.model_name)
            load_time = time.time() - start_time
            logger.info(f"Model loaded in {load_time:.2f}s")
    
    def get_cached_embedding(self, text: str) -> Optional[torch.Tensor]:
        """Retrieve cached embedding if available."""
        if not TORCH_AVAILABLE:
            return None
            
        text_hash = self._get_text_hash(text)
        
        cursor = self.conn.execute(
            "SELECT embedding FROM embeddings WHERE text_hash = ? AND model_name = ?",
            (text_hash, self.model_name)
        )
        result = cursor.fetchone()
        
        if result:
            # Deserialize tensor from blob
            embedding_bytes = result[0]
            embedding_array = pickle.loads(embedding_bytes)
            return torch.from_numpy(embedding_array)
        
        return None
    
    def store_embedding(self, text: str, embedding: torch.Tensor):
        """Store embedding in cache."""
        if not TORCH_AVAILABLE:
            return
            
        text_hash = self._get_text_hash(text)
        
        # Convert tensor to numpy and serialize
        embedding_array = embedding.cpu().numpy()
        embedding_bytes = pickle.dumps(embedding_array)
        
        self.conn.execute(
            "INSERT OR REPLACE INTO embeddings (text_hash, embedding, created_at, model_name) VALUES (?, ?, ?, ?)",
            (text_hash, embedding_bytes, time.time(), self.model_name)
        )
        self.conn.commit()
    
    def batch_generate_embeddings(self, texts: List[str]) -> List[torch.Tensor]:
        """Generate embeddings in batches for efficiency."""
        if not TORCH_AVAILABLE or not texts:
            return [None] * len(texts)
        
        self._lazy_load_model()
        if self.model is None:
            return [None] * len(texts)
        
        # Check cache first
        embeddings = []
        uncached_indices = []
        uncached_texts = []
        
        for i, text in enumerate(texts):
            cached = self.get_cached_embedding(text)
            if cached is not None:
                embeddings.append(cached)
            else:
                embeddings.append(None)
                uncached_indices.append(i)
                uncached_texts.append(text)
        
        # Generate embeddings for uncached texts in batches
        if uncached_texts:
            logger.info(f"Generating embeddings for {len(uncached_texts)} uncached texts")
            
            new_embeddings = []
            for i in range(0, len(uncached_texts), self.batch_size):
                batch = uncached_texts[i:i + self.batch_size]
                batch_embeddings = self.model.encode(
                    batch, 
                    convert_to_tensor=True,
                    show_progress_bar=False
                )
                
                # Handle single embedding vs batch
                if len(batch) == 1:
                    new_embeddings.append(batch_embeddings)
                else:
                    new_embeddings.extend(batch_embeddings)
            
            # Store new embeddings in cache and update results
            for i, embedding in enumerate(new_embeddings):
                text = uncached_texts[i]
                self.store_embedding(text, embedding)
                embeddings[uncached_indices[i]] = embedding
        
        return embeddings
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        cursor = self.conn.execute(
            "SELECT COUNT(*), model_name FROM embeddings GROUP BY model_name"
        )
        stats = {}
        for count, model in cursor.fetchall():
            stats[model] = count
        
        # Database size
        db_size = os.path.getsize(self.db_path) if self.db_path.exists() else 0
        
        return {
            "cached_embeddings": stats,
            "total_cached": sum(stats.values()),
            "database_size_mb": db_size / (1024 * 1024),
            "cache_file": str(self.db_path)
        }
    
    def cleanup_old_cache(self, days_old: int = 30):
        """Remove old cache entries."""
        cutoff_time = time.time() - (days_old * 24 * 3600)
        cursor = self.conn.execute(
            "DELETE FROM embeddings WHERE created_at < ?",
            (cutoff_time,)
        )
        deleted = cursor.rowcount
        self.conn.commit()
        logger.info(f"Cleaned up {deleted} old cache entries")
        return deleted
    
    def close(self):
        """Close database connection and executor."""
        if hasattr(self, 'conn'):
            self.conn.close()
        if hasattr(self, '_executor'):
            self._executor.shutdown(wait=True)


class SymbolIndexCache:
    """Optimized symbol index with SQLite backend."""
    
    def __init__(self, cache_dir: str):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.db_path = self.cache_dir / "symbol_index.db"
        self.file_mtimes: Dict[str, float] = {}
        self.mtime_file = self.cache_dir / "file_mtimes.json"
        
        self._setup_database()
        self._load_file_mtimes()
        
    def _setup_database(self):
        """Initialize symbol index database."""
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS symbols (
                symbol_name TEXT,
                file_path TEXT,
                symbol_data BLOB,
                file_mtime REAL,
                created_at REAL,
                PRIMARY KEY (symbol_name, file_path)
            )
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_symbol_name ON symbols(symbol_name)
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_file_path ON symbols(file_path)
        """)
        self.conn.commit()
        logger.info(f"Symbol index database initialized at {self.db_path}")
    
    def _load_file_mtimes(self):
        """Load cached file modification times."""
        if self.mtime_file.exists():
            try:
                with open(self.mtime_file, 'r') as f:
                    self.file_mtimes = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load file mtimes: {e}")
                self.file_mtimes = {}
    
    def _save_file_mtimes(self):
        """Save file modification times to cache."""
        try:
            with open(self.mtime_file, 'w') as f:
                json.dump(self.file_mtimes, f)
        except Exception as e:
            logger.warning(f"Failed to save file mtimes: {e}")
    
    def needs_reindexing(self, file_path: str) -> bool:
        """Check if file needs reindexing based on modification time."""
        try:
            current_mtime = os.path.getmtime(file_path)
            cached_mtime = self.file_mtimes.get(file_path, 0)
            return current_mtime > cached_mtime
        except OSError:
            return True  # File doesn't exist or can't be accessed
    
    def store_symbols(self, file_path: str, symbols: Dict[str, Any]):
        """Store symbols for a file with modification time tracking."""
        try:
            file_mtime = os.path.getmtime(file_path)
            current_time = time.time()
            
            # Remove old entries for this file
            self.conn.execute("DELETE FROM symbols WHERE file_path = ?", (file_path,))
            
            # Insert new symbols
            for symbol_name, symbol_data in symbols.items():
                serialized_data = pickle.dumps(symbol_data)
                self.conn.execute(
                    "INSERT INTO symbols (symbol_name, file_path, symbol_data, file_mtime, created_at) VALUES (?, ?, ?, ?, ?)",
                    (symbol_name, file_path, serialized_data, file_mtime, current_time)
                )
            
            self.conn.commit()
            
            # Update modification time cache
            self.file_mtimes[file_path] = file_mtime
            self._save_file_mtimes()
            
        except Exception as e:
            logger.error(f"Failed to store symbols for {file_path}: {e}")
    
    def get_symbols(self, symbol_name: Optional[str] = None) -> Dict[str, List[Dict]]:
        """Retrieve symbols, optionally filtered by name."""
        if symbol_name:
            cursor = self.conn.execute(
                "SELECT symbol_name, symbol_data FROM symbols WHERE symbol_name = ?",
                (symbol_name,)
            )
        else:
            cursor = self.conn.execute(
                "SELECT symbol_name, symbol_data FROM symbols"
            )
        
        symbols = {}
        for name, data_blob in cursor.fetchall():
            try:
                symbol_data = pickle.loads(data_blob)
                if name not in symbols:
                    symbols[name] = []
                symbols[name].append(symbol_data)
            except Exception as e:
                logger.warning(f"Failed to deserialize symbol {name}: {e}")
        
        return symbols
    
    def get_indexed_files(self) -> List[str]:
        """Get list of all indexed files."""
        cursor = self.conn.execute("SELECT DISTINCT file_path FROM symbols")
        return [row[0] for row in cursor.fetchall()]
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        cursor = self.conn.execute("SELECT COUNT(*) FROM symbols")
        symbol_count = cursor.fetchone()[0]
        
        cursor = self.conn.execute("SELECT COUNT(DISTINCT file_path) FROM symbols")
        file_count = cursor.fetchone()[0]
        
        cursor = self.conn.execute("SELECT COUNT(DISTINCT symbol_name) FROM symbols")
        unique_symbols = cursor.fetchone()[0]
        
        db_size = os.path.getsize(self.db_path) if self.db_path.exists() else 0
        
        return {
            "total_symbols": symbol_count,
            "unique_symbols": unique_symbols,
            "indexed_files": file_count,
            "database_size_mb": db_size / (1024 * 1024),
            "file_mtimes_tracked": len(self.file_mtimes)
        }
    
    def close(self):
        """Close database connection."""
        if hasattr(self, 'conn'):
            self.conn.close()


class OptimizedCacheManager:
    """Combined cache manager for embeddings and symbols."""
    
    def __init__(self, cache_dir: str):
        self.cache_dir = cache_dir
        self.embedding_cache = EmbeddingCacheManager(cache_dir)
        self.symbol_cache = SymbolIndexCache(cache_dir)
        
        logger.info(f"Optimized cache manager initialized in {cache_dir}")
    
    def get_combined_stats(self) -> Dict[str, Any]:
        """Get combined statistics from all caches."""
        embedding_stats = self.embedding_cache.get_cache_stats()
        symbol_stats = self.symbol_cache.get_cache_stats()
        
        return {
            "embedding_cache": embedding_stats,
            "symbol_cache": symbol_stats,
            "total_db_size_mb": embedding_stats.get("database_size_mb", 0) + symbol_stats.get("database_size_mb", 0),
            "cache_directory": self.cache_dir
        }
    
    def cleanup_all_caches(self, days_old: int = 30):
        """Cleanup old entries from all caches."""
        embedding_cleaned = self.embedding_cache.cleanup_old_cache(days_old)
        # Could add symbol cache cleanup here if needed
        return {"embeddings_cleaned": embedding_cleaned}
    
    def close(self):
        """Close all cache connections."""
        self.embedding_cache.close()
        self.symbol_cache.close()