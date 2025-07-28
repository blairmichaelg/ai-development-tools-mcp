import ast
import os
import pickle
import asyncio
import time
import logging
from typing import Dict, List, Literal, Optional, cast

try:
    from .models import IndexStatus, MermaidGraph, Reference, SymbolDefinition, SymbolHit
except ImportError:
    from models import IndexStatus, MermaidGraph, Reference, SymbolDefinition, SymbolHit

# Configure logging for tools.py
logger = logging.getLogger(__name__)
# Ensure logger is configured if not already
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


SENTRANS_AVAILABLE = None  # Will be checked lazily

def _check_sentrans():
    """Lazy check for SentenceTransformers availability."""
    global SENTRANS_AVAILABLE
    if SENTRANS_AVAILABLE is not None:
        return SENTRANS_AVAILABLE
    try:
        import torch
        import torch.nn.functional as F
        from sentence_transformers import SentenceTransformer
        SENTRANS_AVAILABLE = True
        return True
    except ImportError:
        SENTRANS_AVAILABLE = False
        return False


class CallGraphAnalyzer:
    """Specialized analyzer for call graph generation and analysis."""
    
    def __init__(self, symbol_index: Dict[str, List[dict]]):
        self.symbol_index = symbol_index
    
    def generate_call_graph(self, symbol: str, direction: str) -> MermaidGraph:
        """Generate call graph in specified direction."""
        graph_elements = ["graph TD"]
        graph_elements.append(f"subgraph Call Graph for {symbol}")

        if symbol not in self.symbol_index:
            graph_elements.append(f"    Note: Symbol '{symbol}' not found in index.")
        else:
            target_node_info = self.symbol_index[symbol][0]
            target_node = target_node_info["node"]

            if isinstance(target_node, ast.FunctionDef):
                if direction == "downstream":
                    called_functions = self._analyze_downstream_calls(target_node)
                    for called_func in sorted(called_functions):
                        graph_elements.append(f"    {symbol} --> {called_func}")
                elif direction == "upstream":
                    callers = self._analyze_upstream_calls(symbol)
                    for caller in sorted(callers):
                        graph_elements.append(f"    {caller} --> {symbol}")
            else:
                graph_elements.append(f"    Note: Call graph for '{symbol}' not supported for non-function types.")

        graph_elements.append("end")
        return MermaidGraph(graph_string="\n".join(graph_elements))
    
    def _analyze_downstream_calls(self, target_node: ast.FunctionDef) -> set:
        """Analyze functions called by the target function."""
        visitor = self.DownstreamCallVisitor()
        visitor.visit(target_node)
        return visitor.called_functions
    
    def _analyze_upstream_calls(self, symbol: str) -> set:
        """Analyze functions that call the target symbol."""
        callers = set()
        
        for func_name, func_defs in self.symbol_index.items():
            for func_def in func_defs:
                if func_def["type"] == "function" and self._function_calls_symbol(func_def, symbol):
                    callers.add(func_name)
        
        return callers
    
    def _function_calls_symbol(self, func_def: dict, target_symbol: str) -> bool:
        """Check if a function definition calls the target symbol."""
        import os
        
        file_path = func_def.get("file_path")
        if not file_path or not os.path.exists(file_path):
            return False
            
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source_code = f.read()
            tree = ast.parse(source_code, filename=file_path)
            
            # Find the specific function node if we have function name info
            func_name = func_def.get("name") or func_def.get("function_name")
            if func_name:
                # Only analyze the specific function, not the entire file
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func_name:
                        visitor = self.UpstreamCallVisitor(target_symbol)
                        visitor.visit(node)  # Visit only this function's AST
                        return visitor.found_call
                return False
            else:
                # Fallback: analyze entire file (less efficient)
                visitor = self.UpstreamCallVisitor(target_symbol)
                visitor.visit(tree)
                return visitor.found_call
        except (OSError, UnicodeDecodeError, SyntaxError):
            return False
    
    class DownstreamCallVisitor(ast.NodeVisitor):
        """Visitor to find functions called within a target function."""
        
        def __init__(self):
            self.called_functions = set()
        
        def visit_Call(self, node: ast.Call):
            if isinstance(node.func, ast.Name):
                self.called_functions.add(node.func.id)
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                self.called_functions.add(node.func.attr)
            self.generic_visit(node)
    
    class UpstreamCallVisitor(ast.NodeVisitor):
        """Visitor to find if a function calls a specific target symbol."""
        
        def __init__(self, target: str):
            self.target = target
            self.found_call = False
        
        def visit_Call(self, node: ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == self.target:
                self.found_call = True
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.attr == self.target:
                self.found_call = True
            self.generic_visit(node)


class ClassHierarchyAnalyzer:
    """Specialized analyzer for class hierarchy analysis."""
    
    def __init__(self, symbol_index: Dict[str, List[dict]]):
        self.symbol_index = symbol_index
    
    def generate_hierarchy_graph(self, class_name: str) -> MermaidGraph:
        """Generate class hierarchy graph."""  
        graph_elements = ["graph TD"]
        graph_elements.append(f"subgraph Class Hierarchy for {class_name}")

        if class_name not in self.symbol_index:
            graph_elements.append(f"    Note: Class '{class_name}' not found in index.")
        else:
            target_class_info = self._find_class_definition(class_name)
            
            if target_class_info and isinstance(target_class_info["node"], ast.ClassDef):
                # Add parent relationships
                parent_classes = self._get_parent_classes(target_class_info["node"])
                for parent in parent_classes:
                    graph_elements.append(f"    {parent} --> {class_name}")

                # Add child relationships
                subclasses = self._find_subclasses(class_name)
                for subclass in sorted(subclasses):
                    graph_elements.append(f"    {class_name} --> {subclass}")
            else:
                graph_elements.append(f"    Note: '{class_name}' is not a class or not found as a class definition.")

        graph_elements.append("end")
        return MermaidGraph(graph_string="\n".join(graph_elements))
    
    def _find_class_definition(self, class_name: str) -> dict:
        """Find the class definition for the given class name."""
        for class_def in self.symbol_index[class_name]:
            if class_def["type"] == "class":
                return class_def
        return None
    
    def _get_parent_classes(self, class_node: ast.ClassDef) -> list:
        """Extract parent class names from a class definition."""
        parents = []
        for base in class_node.bases:
            if isinstance(base, ast.Name):
                parents.append(base.id)
        return parents
    
    def _find_subclasses(self, class_name: str) -> set:
        """Find all subclasses of the given class."""
        subclasses = set()
        
        for other_class_name, other_class_defs in self.symbol_index.items():
            if other_class_name == class_name:
                continue
                
            for other_class_def in other_class_defs:
                if other_class_def["type"] == "class":
                    other_node = other_class_def["node"]
                    parent_classes = self._get_parent_classes(other_node)
                    if class_name in parent_classes:
                        subclasses.add(other_class_name)
        
        return subclasses


class CodeIndexer:
    """
    Parses a Python project, builds an Abstract Syntax Tree (AST),
    and maintains an index of symbols for quick lookups.
    """

    def __init__(self, project_root: str, cache_dir: Optional[str] = None):
        self.project_root = project_root
        if cache_dir:
            self.cache_dir = cache_dir
        else:
            # Use a cache directory right in the project where it belongs
            self.cache_dir = os.path.join(project_root, "cache")
        
        # Don't create cache directory or load cache during init - do it only when needed
        self.symbol_cache_path = os.path.join(self.cache_dir, "symbols.pkl")
        self.semantic_cache_path = os.path.join(self.cache_dir, "embeddings.pkl")

        # Initialize empty indexes - no slow cache loading on startup
        self.symbol_index: Dict[str, List[dict]] = {}
        self.semantic_index: List[dict] = []

        self.status: Literal["idle", "indexing"] = "idle"
        self.last_updated = "Never"

        self.embedding_model = None  # Will be loaded lazily
        self._embedding_loading = False
        self.index_task = None # Initialize as None, indexing will be triggered manually
    
    def _load_embedding_model(self):
        """Load embedding model with timeout - FIXED to load once per indexing session."""
        if self.embedding_model is not None:
            return True
        if self._embedding_loading:
            return False  # Already trying to load
        
        if not _check_sentrans():
            logger.info("SentenceTransformers not available, skipping semantic indexing")
            return False
            
        self._embedding_loading = True
        logger.info("Loading embedding model (all-MiniLM-L6-v2) - this may take a while on first run...")
        
        try:
            from sentence_transformers import SentenceTransformer
            from concurrent.futures import ThreadPoolExecutor, TimeoutError
            
            download_timeout = 120  # 2 minutes max
            
            def load_model():
                return SentenceTransformer("all-MiniLM-L6-v2")
            
            # Load with timeout to prevent hanging
            with ThreadPoolExecutor(max_workers=1) as executor:
                load_future = executor.submit(load_model)
                try:
                    self.embedding_model = load_future.result(timeout=download_timeout)
                    logger.info("Embedding model loaded successfully")
                    return True
                except TimeoutError:
                    logger.warning(f"Model loading timed out after {download_timeout}s. Skipping semantic search.")
                    return False
            
        except ImportError as e:
            logger.warning(f"Missing dependencies for semantic search: {e}")
            return False
        except Exception as e:
            logger.warning(f"Failed to load embedding model: {e}. Continuing without semantic search.")
            return False
        finally:
            self._embedding_loading = False

    async def build_index(self):
        """
        Public method to trigger the code indexing.
        If indexing is already in progress, it will log a message and return.
        """
        try:
            if self.status == "indexing":
                logger.info("Code indexing is already in progress.")
                return "Code indexing is already in progress."
            
            self.index_task = asyncio.create_task(self._perform_indexing())
            await self.index_task
            return f"Code indexing completed. {len(self.symbol_index)} symbols indexed from {self.project_root}"
        except Exception as e:
            logger.error(f"Error in build_index: {e}", exc_info=True)
            self.status = "idle"  # Reset status on error
            return f"Error during indexing: {e}"

    async def _perform_indexing(self, max_concurrent_files: int = 5):
        """Performs the actual indexing process with concurrent file processing."""
        self.status = "indexing"
        logger.info(f"Starting code indexing for project root: {self.project_root}")
        start_time = time.time()

        # Collect all Python files first
        files_to_index = []
        for root, _, files in os.walk(self.project_root):
            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    files_to_index.append(file_path)
        
        total_files = len(files_to_index)
        logger.info(f"Found {total_files} Python files to index")
        
        if total_files == 0:
            logger.warning("No Python files found to index")
            self.status = "idle"
            self.last_updated = time.ctime()
            return
        
        # Process files with concurrency control
        semaphore = asyncio.Semaphore(max_concurrent_files)
        processed_count = 0
        progress_interval = max(1, total_files // 20)  # Log every 5%
        
        async def _process_file_with_progress(file_path):
            nonlocal processed_count
            async with semaphore:
                await self._index_file(file_path)
                processed_count += 1
                if processed_count % progress_interval == 0 or processed_count == total_files:
                    logger.info(f"Indexing progress: {processed_count}/{total_files} files ({processed_count/total_files:.1%})")
        
        # Process all files concurrently
        tasks = [_process_file_with_progress(file_path) for file_path in files_to_index]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        self.status = "idle"
        self.last_updated = time.ctime()
        logger.info(f"Code indexing completed in {end_time - start_time:.2f} seconds. Processed {processed_count} files.")
        
        # Save caches only once at the end
        self._save_cache(self.symbol_index, self.symbol_cache_path)
        self._save_cache(self.semantic_index, self.semantic_cache_path)

    async def _index_file(self, file_path: str):
        """Parses a single file and adds its symbols to the index."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
                tree = ast.parse(source, filename=file_path)
                visitor = SymbolVisitor(file_path)
                visitor.visit(tree)
                for symbol, data in visitor.symbols.items():
                    if symbol not in self.symbol_index:
                        self.symbol_index[symbol] = []
                    self.symbol_index[symbol].append(data)
                    await self._update_semantic_index(symbol, data)
        except SyntaxError as e:
            logger.warning(f"Syntax error in file '{file_path}': {e}")
        except UnicodeDecodeError as e:
            logger.warning(f"Unicode decode error in file '{file_path}': {e}")
        except Exception as e:
            logger.error(f"Error indexing file '{file_path}': {e}")

    async def _update_semantic_index(self, symbol: str, data: dict):
        if not self._load_embedding_model():
            return

        node = data["node"]
        docstring = ast.get_docstring(node) or ""

        if isinstance(node, ast.FunctionDef):
            signature = f"def {symbol}{ast.unparse(node.args)}:"
        elif isinstance(node, ast.ClassDef):
            signature = f"class {symbol}:"
        else:
            signature = symbol

        composite_doc = f"{signature}\n{docstring}"
        embedding = self.embedding_model.encode(composite_doc, convert_to_tensor=True)

        self.semantic_index = [
            item for item in self.semantic_index if item["symbol"] != symbol
        ]

        self.semantic_index.append(
            {
                "symbol": symbol,
                "embedding": embedding,
                "file_path": data["file_path"],
                "code_snippet": ast.unparse(node),
            }
        )

    def indexed_files(self) -> List[str]:
        """Returns a list of all unique file paths that have been indexed."""
        # Extract unique file paths from the symbol index
        unique_files = set()
        for symbol_list in self.symbol_index.values():
            for symbol_data in symbol_list:
                unique_files.add(symbol_data["file_path"])
        return list(unique_files)

    def get_symbol_definition(self, symbol: str) -> Optional[SymbolDefinition]:
        if symbol in self.symbol_index:
            data = self.symbol_index[symbol][0]
            if isinstance(data["node"], ast.FunctionDef):
                signature = f"def {symbol}{ast.unparse(data['node'].args)}:"
            else:
                signature = f"class {symbol}:"
            return SymbolDefinition(
                file_path=data["file_path"],
                signature=signature,
                docstring=ast.get_docstring(data["node"]),
                code_block=ast.unparse(data["node"]),
            )
        return None

    def find_references(self, symbol: str) -> List[Reference]:
        references: List[Reference] = []
        for file_path in self.indexed_files():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    source_code = f.read()
                tree = ast.parse(source_code, filename=file_path)
                visitor = ReferenceVisitor(symbol, file_path, source_code.splitlines())
                visitor.visit(tree)
                references.extend(visitor.references)
            except Exception:
                pass
        return references

    def get_call_graph(self, symbol: str, direction: str) -> MermaidGraph:
        """Generate call graph using specialized analyzer."""
        analyzer = CallGraphAnalyzer(self.symbol_index)
        return analyzer.generate_call_graph(symbol, direction)

    def get_class_hierarchy(self, class_name: str) -> MermaidGraph:
        """Generate class hierarchy using specialized analyzer."""
        analyzer = ClassHierarchyAnalyzer(self.symbol_index)  
        return analyzer.generate_hierarchy_graph(class_name)

    def search_semantic(self, query: str) -> List[SymbolHit]:
        if not self._load_embedding_model() or not self.semantic_index:
            return []

        query_embedding = self.embedding_model.encode(query, convert_to_tensor=True)

        if not self.semantic_index:
            return []

        embeddings = torch.stack([item["embedding"] for item in self.semantic_index])

        cos_scores = F.cosine_similarity(query_embedding, embeddings, dim=0)

        top_results = torch.topk(cos_scores, k=min(5, len(self.semantic_index)))

        hits = []
        for score, idx in zip(top_results.values, top_results.indices):
            item = self.semantic_index[idx]
            hits.append(
                SymbolHit(
                    file_path=item["file_path"],
                    symbol=item["symbol"],
                    code_snippet=item["code_snippet"],
                    confidence_score=score.item(),
                )
            )
        return hits

    def get_index_status(self) -> IndexStatus:
        return IndexStatus(
            status=self.status,
            files_indexed=len(self.symbol_index),
            last_updated=self.last_updated,
        )

    def _save_cache(self, data: object, path: str):
        try:
            # Create cache directory only when actually saving
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                pickle.dump(data, f)
            logger.info(f"Cache saved to {path}")
        except Exception as e:
            logger.warning(f"Failed to save cache to {path}: {e}")

    # import ast  # Used for safe evaluation of literals
    def _load_cache(self, path: str) -> Optional[object]:
        if not os.path.exists(path):
            return None
        with open(path, "rb") as f:
            try:
                return pickle.load(f)
            except (pickle.UnpicklingError, EOFError):
                return None

    def get_dependency_analysis(self) -> str:
        """Analyze imports and dependencies across files."""
        try:
            dependencies = {}
            imports_by_file = {}
            circular_deps = []
            
            for file_path in self.indexed_files():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        source = f.read()
                    tree = ast.parse(source, filename=file_path)
                    
                    file_imports = set()
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            for alias in node.names:
                                file_imports.add(alias.name)
                        elif isinstance(node, ast.ImportFrom):
                            if node.module:
                                file_imports.add(node.module)
                    
                    imports_by_file[file_path] = file_imports
                    dependencies[file_path] = list(file_imports)
                except Exception:
                    continue
            
            # Basic circular dependency detection
            for file_path, imports in imports_by_file.items():
                for imported_module in imports:
                    # Check if imported module imports back to this file
                    for other_file, other_imports in imports_by_file.items():
                        if other_file != file_path:
                            file_name = os.path.basename(file_path).replace('.py', '')
                            if file_name in other_imports and imported_module in [os.path.basename(other_file).replace('.py', '')]:
                                circular_deps.append((file_path, other_file))
            
            analysis = {
                "total_files": len(self.indexed_files()),
                "dependencies_by_file": dependencies,
                "circular_dependencies": circular_deps,
                "most_imported_modules": self._get_most_imported_modules(imports_by_file)
            }
            
            return str(analysis)
        except Exception as e:
            logger.error(f"Error in dependency analysis: {e}")
            return f"Error analyzing dependencies: {e}"
    
    def _get_most_imported_modules(self, imports_by_file: dict) -> list:
        """Get the most frequently imported modules."""
        import_counts = {}
        for imports in imports_by_file.values():
            for module in imports:
                import_counts[module] = import_counts.get(module, 0) + 1
        
        return sorted(import_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    def get_quality_report(self) -> str:
        """Generate comprehensive code quality metrics report."""
        try:
            metrics = {
                "total_symbols": len(self.symbol_index),
                "total_files": len(self.indexed_files()),
                "complexity_metrics": self._analyze_complexity(),
                "code_smells": self._detect_code_smells(),
                "documentation_coverage": self._calculate_documentation_coverage(),
                "function_metrics": self._analyze_function_metrics()
            }
            
            return str(metrics)
        except Exception as e:
            logger.error(f"Error generating quality report: {e}")
            return f"Error generating quality report: {e}"
    
    def _analyze_complexity(self) -> dict:
        """Analyze cyclomatic complexity of functions."""
        complexity_data = {"low": 0, "medium": 0, "high": 0, "functions": []}
        
        for symbol, definitions in self.symbol_index.items():
            for definition in definitions:
                if definition["type"] == "function":
                    node = definition["node"]
                    complexity = self._calculate_cyclomatic_complexity(node)
                    
                    if complexity <= 5:
                        complexity_data["low"] += 1
                        level = "low"
                    elif complexity <= 10:
                        complexity_data["medium"] += 1
                        level = "medium"
                    else:
                        complexity_data["high"] += 1
                        level = "high"
                    
                    complexity_data["functions"].append({
                        "name": symbol,
                        "file": definition["file_path"],
                        "complexity": complexity,
                        "level": level
                    })
        
        return complexity_data
    
    def _calculate_cyclomatic_complexity(self, node: ast.FunctionDef) -> int:
        """Calculate cyclomatic complexity of a function."""
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.Try):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, (ast.Break, ast.Continue)):
                complexity += 1
        
        return complexity
    
    def _detect_code_smells(self) -> dict:
        """Detect common code smells."""
        smells = {
            "long_functions": [],
            "too_many_parameters": [],
            "missing_docstrings": [],
            "deep_nesting": []
        }
        
        for symbol, definitions in self.symbol_index.items():
            for definition in definitions:
                node = definition["node"]
                
                if isinstance(node, ast.FunctionDef):
                    # Long functions (>50 lines)
                    if hasattr(node, 'end_lineno') and node.end_lineno:
                        lines = node.end_lineno - node.lineno
                        if lines > 50:
                            smells["long_functions"].append({
                                "name": symbol,
                                "file": definition["file_path"],
                                "lines": lines
                            })
                    
                    # Too many parameters (>5)
                    if len(node.args.args) > 5:
                        smells["too_many_parameters"].append({
                            "name": symbol,
                            "file": definition["file_path"],
                            "parameters": len(node.args.args)
                        })
                    
                    # Missing docstrings
                    if not ast.get_docstring(node):
                        smells["missing_docstrings"].append({
                            "name": symbol,
                            "file": definition["file_path"]
                        })
                    
                    # Deep nesting (>4 levels)
                    max_depth = self._calculate_nesting_depth(node)
                    if max_depth > 4:
                        smells["deep_nesting"].append({
                            "name": symbol,
                            "file": definition["file_path"],
                            "depth": max_depth
                        })
        
        return smells
    
    def _calculate_nesting_depth(self, node: ast.AST, current_depth: int = 0) -> int:
        """Calculate maximum nesting depth in a function."""
        max_depth = current_depth
        
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.With, ast.Try)):
                child_depth = self._calculate_nesting_depth(child, current_depth + 1)
                max_depth = max(max_depth, child_depth)
            else:
                child_depth = self._calculate_nesting_depth(child, current_depth)
                max_depth = max(max_depth, child_depth)
        
        return max_depth
    
    def _calculate_documentation_coverage(self) -> dict:
        """Calculate documentation coverage statistics."""
        total_functions = 0
        documented_functions = 0
        total_classes = 0
        documented_classes = 0
        
        for symbol, definitions in self.symbol_index.items():
            for definition in definitions:
                node = definition["node"]
                
                if isinstance(node, ast.FunctionDef):
                    total_functions += 1
                    if ast.get_docstring(node):
                        documented_functions += 1
                elif isinstance(node, ast.ClassDef):
                    total_classes += 1
                    if ast.get_docstring(node):
                        documented_classes += 1
        
        function_coverage = (documented_functions / total_functions * 100) if total_functions > 0 else 0
        class_coverage = (documented_classes / total_classes * 100) if total_classes > 0 else 0
        
        return {
            "function_coverage": round(function_coverage, 2),
            "class_coverage": round(class_coverage, 2),
            "total_functions": total_functions,
            "documented_functions": documented_functions,
            "total_classes": total_classes,
            "documented_classes": documented_classes
        }
    
    def _analyze_function_metrics(self) -> dict:
        """Analyze various function metrics."""
        metrics = {
            "average_parameters": 0,
            "average_lines": 0,
            "total_functions": 0,
            "parameter_distribution": {"0-2": 0, "3-5": 0, "6+": 0},
            "length_distribution": {"short": 0, "medium": 0, "long": 0}
        }
        
        total_params = 0
        total_lines = 0
        
        for symbol, definitions in self.symbol_index.items():
            for definition in definitions:
                if definition["type"] == "function":
                    node = definition["node"]
                    metrics["total_functions"] += 1
                    
                    # Parameter count
                    param_count = len(node.args.args)
                    total_params += param_count
                    
                    if param_count <= 2:
                        metrics["parameter_distribution"]["0-2"] += 1
                    elif param_count <= 5:
                        metrics["parameter_distribution"]["3-5"] += 1
                    else:
                        metrics["parameter_distribution"]["6+"] += 1
                    
                    # Function length
                    if hasattr(node, 'end_lineno') and node.end_lineno:
                        lines = node.end_lineno - node.lineno
                        total_lines += lines
                        
                        if lines <= 20:
                            metrics["length_distribution"]["short"] += 1
                        elif lines <= 50:
                            metrics["length_distribution"]["medium"] += 1
                        else:
                            metrics["length_distribution"]["long"] += 1
        
        if metrics["total_functions"] > 0:
            metrics["average_parameters"] = round(total_params / metrics["total_functions"], 2)
            metrics["average_lines"] = round(total_lines / metrics["total_functions"], 2)
        
        return metrics
    
    def get_complexity_hotspots(self) -> str:
        """Identify complexity hotspots in the codebase that need attention."""
        try:
            hotspots = []
            
            for symbol, definitions in self.symbol_index.items():
                for definition in definitions:
                    if definition["type"] == "function":
                        node = definition["node"]
                        complexity = self._calculate_cyclomatic_complexity(node)
                        
                        # Calculate function length
                        lines = 0
                        if hasattr(node, 'end_lineno') and node.end_lineno:
                            lines = node.end_lineno - node.lineno
                        
                        # Calculate nesting depth
                        nesting = self._calculate_nesting_depth(node)
                        
                        # Calculate parameter count
                        param_count = len(node.args.args)
                        
                        # Calculate hotspot score (weighted combination)
                        hotspot_score = (
                            complexity * 2 +  # Complexity weight: 2
                            (lines / 10) +    # Length weight: 0.1 per line
                            nesting * 3 +     # Nesting weight: 3
                            param_count       # Parameter weight: 1
                        )
                        
                        # Only include if score is above threshold
                        if hotspot_score > 15:
                            hotspots.append({
                                "symbol": symbol,
                                "file": definition["file_path"],
                                "hotspot_score": round(hotspot_score, 2),
                                "complexity": complexity,
                                "lines": lines,
                                "nesting_depth": nesting,
                                "parameters": param_count,
                                "recommendations": self._get_refactoring_recommendations(
                                    complexity, lines, nesting, param_count
                                )
                            })
            
            # Sort by hotspot score descending
            hotspots.sort(key=lambda x: x["hotspot_score"], reverse=True)
            
            result = {
                "total_hotspots": len(hotspots),
                "critical_hotspots": len([h for h in hotspots if h["hotspot_score"] > 30]),
                "hotspots": hotspots[:20]  # Top 20 hotspots
            }
            
            return str(result)
        except Exception as e:
            logger.error(f"Error identifying complexity hotspots: {e}")
            return f"Error identifying complexity hotspots: {e}"
    
    def _get_refactoring_recommendations(self, complexity: int, lines: int, nesting: int, params: int) -> list:
        """Get specific refactoring recommendations based on metrics."""
        recommendations = []
        
        if complexity > 10:
            recommendations.append("Reduce cyclomatic complexity by extracting methods")
        if lines > 50:
            recommendations.append("Break down into smaller functions")
        if nesting > 4:
            recommendations.append("Reduce nesting depth using early returns or guard clauses")
        if params > 5:
            recommendations.append("Consider using a parameter object or configuration class")
        
        return recommendations

    async def stop(self):
        if self.index_task:
            self.index_task.cancel()
            try:
                await self.index_task
            except asyncio.CancelledError:
                pass


class SymbolVisitor(ast.NodeVisitor):
    """AST visitor to find function and class definitions."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.symbols = {}

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self.symbols[node.name] = {
            "node": node,
            "file_path": self.file_path,
            "type": "function",
        }
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self.symbols[node.name] = {
            "node": node,
            "file_path": self.file_path,
            "type": "class",
        }
        self.generic_visit(node)


class ReferenceVisitor(ast.NodeVisitor):
    def __init__(self, target_symbol: str, file_path: str, source_code_lines: List[str]):
        self.target_symbol = target_symbol
        self.file_path = file_path
        self.source_code_lines = source_code_lines
        self.references: List[Reference] = []

    def _add_reference(self, node: ast.AST, ref_type: Literal["definition", "call", "import", "read", "write"]):
        line_number = getattr(node, 'lineno', 1)
        code_line = self.source_code_lines[line_number - 1].strip() if line_number <= len(self.source_code_lines) else ""
        self.references.append(Reference(
            file_path=self.file_path,
            line_number=line_number,
            code_line=code_line,
            reference_type=ref_type
        ))

    def visit_Name(self, node: ast.Name):
        if node.id == self.target_symbol:
            if isinstance(node.ctx, ast.Load):
                self._add_reference(node, "read")
            elif isinstance(node.ctx, ast.Store):
                self._add_reference(node, "write")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        if node.attr == self.target_symbol:
            # This is a simplification; a full implementation would resolve the base object
            # to check if it's a reference to the target symbol's attribute
            self._add_reference(node, "read")  # Treat attribute access as a read
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == self.target_symbol:
            self._add_reference(node, "call")
        elif isinstance(node.func, ast.Attribute) and node.func.attr == self.target_symbol:
            self._add_reference(node, "call")
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            if alias.name == self.target_symbol or (alias.asname and alias.asname == self.target_symbol):
                self._add_reference(node, "import")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        for alias in node.names:
            if alias.name == self.target_symbol or (alias.asname and alias.asname == self.target_symbol):
                self._add_reference(node, "import")
        self.generic_visit(node)
