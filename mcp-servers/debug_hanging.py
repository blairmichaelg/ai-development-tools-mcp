#!/usr/bin/env python3
"""Debug script to find exactly where the code-graph-server is hanging."""

import sys
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def test_step(step_name, test_func):
    """Test a step and report timing."""
    logger.info(f"TESTING: {step_name}")
    start = time.time()
    try:
        result = test_func()
        elapsed = time.time() - start
        logger.info(f"SUCCESS: {step_name} took {elapsed:.2f}s")
        return result
    except Exception as e:
        elapsed = time.time() - start
        logger.error(f"FAILED: {step_name} after {elapsed:.2f}s - {e}")
        return None

def test_basic_imports():
    """Test basic Python imports."""
    import os
    import pickle
    import asyncio
    import json
    from pathlib import Path
    logger.info("Basic imports OK")

def test_heavy_imports():
    """Test heavy ML imports."""
    try:
        import torch
        logger.info("Torch import OK")
    except ImportError:
        logger.warning("Torch not available")
    
    try:
        from sentence_transformers import SentenceTransformer
        logger.info("SentenceTransformers import OK")
    except ImportError:
        logger.warning("SentenceTransformers not available")
    
    try:
        import networkx as nx
        logger.info("NetworkX import OK")
    except ImportError:
        logger.warning("NetworkX not available")

def test_fastmcp_import():
    """Test FastMCP import."""
    from fastmcp import FastMCP
    logger.info("FastMCP import OK")

def test_code_graph_import():
    """Test importing our code graph module."""
    sys.path.append('.')
    from code_graph_server.tools import EnhancedCodeIndexer
    logger.info("EnhancedCodeIndexer import OK")

def test_indexer_creation():
    """Test creating the indexer."""
    sys.path.append('.')
    from code_graph_server.tools import EnhancedCodeIndexer
    indexer = EnhancedCodeIndexer(project_root=r"C:\Users\Michael\projects\AI-self-improvement-engine")
    logger.info("EnhancedCodeIndexer creation OK")
    return indexer

def test_cache_directory():
    """Test cache directory operations."""
    import os
    cache_dir = os.path.join(os.path.expanduser("~"), ".cline", "cache", "code_graph_server_enhanced")
    logger.info(f"Cache dir: {cache_dir}")
    os.makedirs(cache_dir, exist_ok=True)
    logger.info("Cache directory creation OK")

if __name__ == "__main__":
    logger.info("=== CODE-GRAPH-SERVER HANGING DEBUG ===")
    
    # Test each component step by step
    test_step("Basic imports", test_basic_imports)
    test_step("Cache directory", test_cache_directory)  
    test_step("Heavy ML imports", test_heavy_imports)
    test_step("FastMCP import", test_fastmcp_import)
    test_step("Code graph import", test_code_graph_import)
    test_step("Indexer creation", test_indexer_creation)
    
    logger.info("=== DEBUG COMPLETE ===")