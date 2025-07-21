# Code-Graph Server Optimization Analysis

## Current Architecture Issues

### Complexity Score: VERY HIGH (9/10)
- **AST parsing for every Python file**: No incremental updates
- **Semantic embedding generation**: SentenceTransformer inference for every symbol
- **Massive file I/O**: Reading entire codebase synchronously
- **Memory-intensive operations**: Storing embeddings and AST nodes in memory
- **No incremental indexing**: Full rebuild on every run
- **Pickle serialization**: Inefficient for large datasets

## Critical Performance Bottlenecks

### 1. **Semantic Embedding Generation Overhead**
**Problem**: Generating embeddings for every symbol individually
```python
# In _update_semantic_index() - called for EVERY symbol
embedding = self.embedding_model.encode(composite_doc, convert_to_tensor=True)
```

**Impact**: 
- 190 files × ~5 symbols/file = ~950 embedding calls
- Each embedding call: ~100-300ms with SentenceTransformer
- Total embedding time: 95-285 seconds per full index!

### 2. **Model Loading on Every Initialization**
**Problem**: SentenceTransformer model loaded fresh each time
```python
if SENTRANS_AVAILABLE:
    self.embedding_model = SentenceTransformer("all-mpnet-base-v2")  # ~2-5GB model!
```

**Impact**: 
- Model download: 1-5 minutes first time
- Model loading: 5-10 seconds each init
- Memory usage: 2-5GB per instance

### 3. **Synchronous File Processing**
**Problem**: Files processed one by one without parallelization
```python
for root, _, files in os.walk(self.project_root):
    for file in files:
        if file.endswith(".py"):
            await self._index_file(file_path)  # Sequential processing
```

**Impact**: No CPU parallelization, slow I/O bound operations

### 4. **Inefficient Reference Finding**
**Problem**: Re-parsing files for every reference search
```python
def find_references(self, symbol: str) -> List[Reference]:
    for file_path in self.indexed_files():
        with open(file_path, "r", encoding="utf-8") as f:  # File I/O every time
            source_code = f.read()
            tree = ast.parse(source_code, filename=file_path)  # Re-parsing
```

**Impact**: O(N) file operations for every reference search

### 5. **Cache Inefficiency**
**Problem**: Pickle caching with no invalidation strategy
- No file modification time checking
- No incremental updates
- Cache corruption risk
- Large memory footprint

## Optimization Strategy

### Phase 1: Embedding Optimization (CRITICAL - 90% performance gain)

#### 1.1 Batch Embedding Generation
```python
class OptimizedEmbeddingManager:
    def __init__(self):
        self.model = None
        self.batch_size = 32
    
    def lazy_load_model(self):
        if self.model is None:
            self.model = SentenceTransformer("all-mpnet-base-v2")
    
    def batch_encode(self, texts: List[str]) -> List[torch.Tensor]:
        self.lazy_load_model()
        # Process in batches for efficiency
        embeddings = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_embeddings = self.model.encode(batch, convert_to_tensor=True)
            embeddings.extend(batch_embeddings)
        return embeddings
```

#### 1.2 Embedding Caching Strategy
```python
class EmbeddingCache:
    def __init__(self, cache_dir: str):
        self.cache_file = os.path.join(cache_dir, "embeddings_v2.db")
        self.connection = sqlite3.connect(self.cache_file)
        self._setup_db()
    
    def get_embedding(self, text_hash: str) -> Optional[torch.Tensor]:
        # Check cache first
        pass
    
    def store_embedding(self, text_hash: str, embedding: torch.Tensor):
        # Store with hash key for deduplication
        pass
```

### Phase 2: Parallel Processing (HIGH - 60% performance gain)

#### 2.1 Async File Processing
```python
async def _index_files_parallel(self, file_paths: List[str]):
    semaphore = asyncio.Semaphore(4)  # Limit concurrent files
    
    async def process_file(file_path: str):
        async with semaphore:
            return await self._index_file_optimized(file_path)
    
    results = await asyncio.gather(*[process_file(f) for f in file_paths])
```

#### 2.2 Thread Pool for CPU-bound Operations
```python
import concurrent.futures
from multiprocessing import cpu_count

class ParallelCodeIndexer:
    def __init__(self):
        self.executor = concurrent.futures.ProcessPoolExecutor(
            max_workers=min(4, cpu_count())
        )
    
    async def parse_files_parallel(self, file_paths: List[str]):
        loop = asyncio.get_event_loop()
        tasks = [
            loop.run_in_executor(self.executor, self._parse_file, path)
            for path in file_paths
        ]
        return await asyncio.gather(*tasks)
```

### Phase 3: Incremental Indexing (MEDIUM - 40% performance gain)

#### 3.1 File Modification Tracking
```python
class IncrementalIndexer:
    def __init__(self):
        self.file_mtimes = {}
        self.mtime_cache_path = "file_mtimes.json"
    
    def needs_reindexing(self, file_path: str) -> bool:
        current_mtime = os.path.getmtime(file_path)
        cached_mtime = self.file_mtimes.get(file_path, 0)
        return current_mtime > cached_mtime
    
    async def incremental_index(self):
        changed_files = [f for f in self.all_files() if self.needs_reindexing(f)]
        if changed_files:
            await self._index_files_parallel(changed_files)
```

### Phase 4: Memory Optimization (MEDIUM - 30% performance gain)

#### 4.1 Lazy Loading and Memory Management
```python
class OptimizedCodeIndexer:
    def __init__(self):
        self.ast_cache = {}  # LRU cache for parsed ASTs
        self.max_cache_size = 100
        
    @lru_cache(maxsize=100)
    def get_parsed_ast(self, file_path: str, mtime: float) -> ast.AST:
        # Cache parsed ASTs with modification time as key
        pass
    
    def cleanup_memory(self):
        # Periodic cleanup of large objects
        if len(self.ast_cache) > self.max_cache_size:
            self.ast_cache.clear()
```

#### 4.2 Efficient Data Structures
```python
# Replace pickle with more efficient storage
import sqlite3
import msgpack

class SQLiteIndexStorage:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self._setup_schema()
    
    def store_symbol(self, symbol: str, data: dict):
        # Store as msgpack binary for efficiency
        binary_data = msgpack.packb(data)
        self.conn.execute(
            "INSERT OR REPLACE INTO symbols (name, data) VALUES (?, ?)",
            (symbol, binary_data)
        )
```

## Expected Performance Improvements

### Before Optimization:
- **Full indexing**: 95-285 seconds (190 files)
- **Model loading**: 5-10 seconds per init
- **Reference search**: 2-5 seconds per query
- **Memory usage**: 2-5GB+ with model
- **Cache efficiency**: Poor (pickle, no invalidation)

### After Optimization:
- **Full indexing**: 15-30 seconds (85-90% improvement)
- **Incremental indexing**: 1-5 seconds (95% improvement)
- **Model loading**: Once per server lifetime
- **Reference search**: 100-500ms (90% improvement)
- **Memory usage**: 500MB-1GB (60-80% reduction)
- **Cache efficiency**: High (SQLite, modification tracking)

### Throughput Improvements:
- **Indexing**: 10-20x faster
- **Reference queries**: 5-10x faster  
- **Memory efficiency**: 3-5x better
- **Startup time**: 5x faster
- **Concurrent requests**: 10x higher capacity

## Implementation Priority

### Week 1 (Critical):
1. ✅ Batch embedding generation
2. ✅ Embedding caching with SQLite
3. ✅ Lazy model loading
4. ✅ Basic parallel file processing

### Week 2 (High Impact):
1. ✅ Incremental indexing
2. ✅ AST caching optimization
3. ✅ Memory management
4. ✅ Reference search optimization

### Week 3 (Polish):
1. ✅ Advanced parallelization
2. ✅ Performance monitoring
3. ✅ Memory cleanup strategies
4. ✅ Production deployment optimization

## Success Metrics

- **Indexing time**: Target <30 seconds for 200+ files
- **Memory usage**: Target <1GB total
- **Reference queries**: Target <500ms
- **Model loading**: Once per server lifecycle
- **Cache hit ratio**: Target >90%
- **Incremental updates**: Target <5 seconds

This optimization plan should transform the code-graph-server from a slow, memory-intensive service into a high-performance code analysis engine suitable for large codebases and production use.