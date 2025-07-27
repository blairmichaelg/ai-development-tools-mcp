import ast
import os
import pickle
import asyncio
import time
import logging
from typing import Dict, List, Literal, Optional, cast

from .models import IndexStatus, MermaidGraph, Reference, SymbolDefinition, SymbolHit

# Configure logging for tools.py
logger = logging.getLogger(__name__)
# Ensure logger is configured if not already
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


try:
    import torch
    import torch.nn.functional as F
    from sentence_transformers import SentenceTransformer

    SENTRANS_AVAILABLE = True
except ImportError:
    SENTRANS_AVAILABLE = False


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
            self.cache_dir = os.path.join(
                os.path.expanduser("~"), ".cline", "cache", "code_graph_server"
            )
        os.makedirs(self.cache_dir, exist_ok=True)
        self.symbol_cache_path = os.path.join(self.cache_dir, "symbol_index.pkl")
        self.semantic_cache_path = os.path.join(self.cache_dir, "semantic_index.pkl")

        self.symbol_index: Dict[str, List[dict]] = cast(
            Dict[str, List[dict]], self._load_cache(self.symbol_cache_path) or {}
        )
        self.semantic_index: List[dict] = cast(
            List[dict], self._load_cache(self.semantic_cache_path) or []
        )

        self.status: Literal["idle", "indexing"] = "idle"
        self.last_updated = "Never"

        if SENTRANS_AVAILABLE:
            self.embedding_model = SentenceTransformer("all-mpnet-base-v2")
        else:
            self.embedding_model = None
        self.index_task = None # Initialize as None, indexing will be triggered manually

    async def build_index(self):
        """
        Public method to trigger the code indexing.
        If indexing is already in progress, it will log a message and return.
        """
        if self.status == "indexing":
            logger.info("Code indexing is already in progress.")
            return
        
        self.index_task = asyncio.create_task(self._perform_indexing())

    async def _perform_indexing(self):
        """Performs the actual indexing process."""
        self.status = "indexing"
        logger.info(f"Starting code indexing for project root: {self.project_root}")
        start_time = time.time()

        for root, _, files in os.walk(self.project_root):
            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    await self._index_file(file_path)
        
        end_time = time.time()
        self.status = "idle"
        self.last_updated = time.ctime()
        logger.info(f"Code indexing completed in {end_time - start_time:.2f} seconds.")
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
        except Exception:
            # Ignore files that can't be parsed
            pass

    async def _update_semantic_index(self, symbol: str, data: dict):
        if not self.embedding_model:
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
        self._save_cache(self.semantic_index, self.semantic_cache_path)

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
        graph_elements = ["graph TD"]
        graph_elements.append(f"subgraph Call Graph for {symbol}")

        if symbol not in self.symbol_index:
            graph_elements.append(f"    Note: Symbol '{symbol}' not found in index.")
        else:
            target_node_info = self.symbol_index[symbol][0]
            target_node = target_node_info["node"]

            if isinstance(target_node, ast.FunctionDef):
                if direction == "downstream":
                    
                    class CallVisitor(ast.NodeVisitor):
                        def __init__(self):
                            self.called_functions = set()
                        def visit_Call(self, node: ast.Call):
                            if isinstance(node.func, ast.Name):
                                self.called_functions.add(node.func.id)
                            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                                self.called_functions.add(node.func.attr)
                            self.generic_visit(node)
                    
                    visitor = CallVisitor()
                    visitor.visit(target_node)
                    for called_func in sorted(list(visitor.called_functions)):
                        graph_elements.append(f"    {symbol} --> {called_func}")

                elif direction == "upstream":
                    callers = set()
                    for func_name, func_defs in self.symbol_index.items():
                        for func_def in func_defs:
                            if func_def["type"] == "function":
                                try:
                                    with open(func_def["file_path"], "r", encoding="utf-8") as f:
                                        source_code = f.read()
                                    tree = ast.parse(source_code, filename=func_def["file_path"])
                                    
                                    class CallerVisitor(ast.NodeVisitor):
                                        def __init__(self, target):
                                            self.target = target
                                            self.found_call = False
                                        
                                        def visit_Call(self, node: ast.Call):
                                            if isinstance(node.func, ast.Name) and node.func.id == self.target:
                                                self.found_call = True
                                            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.attr == self.target:
                                                self.found_call = True
                                            self.generic_visit(node)

                                    visitor = CallerVisitor(symbol)
                                    visitor.visit(tree)
                                    if visitor.found_call:
                                        callers.add(func_name)
                                except Exception:
                                    pass
                    for caller in sorted(list(callers)):
                        graph_elements.append(f"    {caller} --> {symbol}")
            else:
                graph_elements.append(f"    Note: Call graph for '{symbol}' not supported for non-function types.")

        graph_elements.append("end")
        return MermaidGraph(graph_string="\n".join(graph_elements))

    def get_class_hierarchy(self, class_name: str) -> MermaidGraph:
        graph_elements = ["graph TD"]
        graph_elements.append(f"subgraph Class Hierarchy for {class_name}")

        if class_name not in self.symbol_index:
            graph_elements.append(f"    Note: Class '{class_name}' not found in index.")
        else:
            target_class_info = None
            for class_def in self.symbol_index[class_name]:
                if class_def["type"] == "class":
                    target_class_info = class_def
                    break
            
            if target_class_info and isinstance(target_class_info["node"], ast.ClassDef):
                target_node = target_class_info["node"]
                
                for base in target_node.bases:
                    if isinstance(base, ast.Name):
                        graph_elements.append(f"    {base.id} --> {class_name}")

                subclasses = set()
                for other_class_name, other_class_defs in self.symbol_index.items():
                    if other_class_name == class_name:
                        continue
                    for other_class_def in other_class_defs:
                        if other_class_def["type"] == "class":
                            other_node = other_class_def["node"]
                            for base in other_node.bases:
                                if isinstance(base, ast.Name) and base.id == class_name:
                                    subclasses.add(other_class_name)
                
                for subclass in sorted(list(subclasses)):
                    graph_elements.append(f"    {class_name} --> {subclass}")
            else:
                graph_elements.append(f"    Note: '{class_name}' is not a class or not found as a class definition.")

        graph_elements.append("end")
        return MermaidGraph(graph_string="\n".join(graph_elements))

    def search_semantic(self, query: str) -> List[SymbolHit]:
        if not self.embedding_model or not self.semantic_index:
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
        with open(path, "wb") as f:
            pickle.dump(data, f)

    # import ast  # Used for safe evaluation of literals
    def _load_cache(self, path: str) -> Optional[object]:
        if not os.path.exists(path):
            return None
        with open(path, "rb") as f:
            try:
                return pickle.load(f)
            except (pickle.UnpicklingError, EOFError):
                return None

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
