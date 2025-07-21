#!/usr/bin/env python3
"""Basic functionality test for code-graph-server."""

import sys
import os
import asyncio
import time
sys.path.append(os.path.dirname(__file__))

async def test_code_graph_basic():
    print("Code-Graph Server Basic Functionality Test")
    print("=" * 70)
    
    # Test 1: Basic imports and dependencies
    print("1. DEPENDENCY AND IMPORT VALIDATION")
    print("-" * 50)
    
    try:
        from mcp_servers.code_graph_server.server import CodeGraphService
        from mcp_servers.code_graph_server.tools import CodeIndexer
        from mcp_servers.code_graph_server.models import (
            SymbolDefinition, Reference, MermaidGraph, SymbolHit, IndexStatus
        )
        print("[OK] Core imports successful")
    except Exception as e:
        print(f"[ERROR] Core import failed: {e}")
        return
    
    # Test 2: Check optional dependencies
    print("\n2. OPTIONAL DEPENDENCY CHECK")
    print("-" * 50)
    
    try:
        import torch
        import sentence_transformers
        print("[OK] Semantic search dependencies available (torch, sentence-transformers)")
        semantic_available = True
    except ImportError as e:
        print(f"[WARN] Semantic search dependencies missing: {e}")
        print("      Install with: pip install torch sentence-transformers")
        semantic_available = False
    
    # Test 3: CodeIndexer initialization
    print("\n3. CODE INDEXER INITIALIZATION")
    print("-" * 50)
    
    try:
        project_root = os.path.dirname(__file__)  # Use current directory
        indexer = CodeIndexer(project_root)
        print(f"[OK] CodeIndexer initialized for project: {project_root}")
        print(f"     Cache directory: {indexer.cache_dir}")
        print(f"     Symbol cache: {indexer.symbol_cache_path}")
        print(f"     Semantic cache: {indexer.semantic_cache_path}")
        
        if semantic_available and indexer.embedding_model:
            print(f"[OK] Semantic embedding model loaded: {type(indexer.embedding_model).__name__}")
        else:
            print("[WARN] Semantic embedding model not available")
            
    except Exception as e:
        print(f"[ERROR] CodeIndexer initialization failed: {e}")
        return
    
    # Test 4: Basic indexing functionality
    print("\n4. BASIC INDEXING TEST")
    print("-" * 50)
    
    try:
        # Check initial status
        initial_status = indexer.get_index_status()
        print(f"[OK] Initial index status: {initial_status.status}")
        print(f"     Files indexed: {initial_status.files_indexed}")
        print(f"     Last updated: {initial_status.last_updated}")
        
        # Test indexing a small subset
        print("Starting indexing process...")
        start_time = time.time()
        
        await indexer.build_index()
        
        # Wait for indexing to complete
        while indexer.status == "indexing":
            await asyncio.sleep(0.1)
        
        index_time = time.time() - start_time
        
        final_status = indexer.get_index_status()
        print(f"[OK] Indexing completed in {index_time:.4f}s")
        print(f"     Files indexed: {final_status.files_indexed}")
        print(f"     Status: {final_status.status}")
        print(f"     Symbols found: {len(indexer.symbol_index)}")
        
    except Exception as e:
        print(f"[ERROR] Indexing test failed: {e}")
        return
    
    # Test 5: Symbol definition lookup
    print("\n5. SYMBOL DEFINITION LOOKUP TEST")
    print("-" * 50)
    
    try:
        # Look for common symbols that should exist
        test_symbols = list(indexer.symbol_index.keys())[:5]  # First 5 symbols
        
        if test_symbols:
            print(f"Testing symbol lookups for: {test_symbols}")
            
            for symbol in test_symbols:
                definition = indexer.get_symbol_definition(symbol)
                if definition:
                    print(f"[OK] {symbol}: Found in {os.path.basename(definition.file_path)}")
                    print(f"     Signature: {definition.signature[:60]}...")
                else:
                    print(f"[WARN] {symbol}: Definition not found")
        else:
            print("[WARN] No symbols found in index for testing")
            
    except Exception as e:
        print(f"[ERROR] Symbol definition lookup failed: {e}")
    
    # Test 6: Reference finding
    print("\n6. REFERENCE FINDING TEST")
    print("-" * 50)
    
    try:
        if test_symbols:
            test_symbol = test_symbols[0]
            print(f"Finding references for symbol: {test_symbol}")
            
            start_time = time.time()
            references = indexer.find_references(test_symbol)
            ref_time = time.time() - start_time
            
            print(f"[OK] Found {len(references)} references in {ref_time:.4f}s")
            
            for i, ref in enumerate(references[:3]):  # Show first 3
                print(f"     {i+1}. {os.path.basename(ref.file_path)}:{ref.line_number} ({ref.reference_type})")
                print(f"        {ref.code_line.strip()}")
        else:
            print("[WARN] No symbols available for reference testing")
            
    except Exception as e:
        print(f"[ERROR] Reference finding failed: {e}")
    
    # Test 7: Call graph generation
    print("\n7. CALL GRAPH GENERATION TEST")
    print("-" * 50)
    
    try:
        if test_symbols:
            test_symbol = test_symbols[0]
            print(f"Generating call graph for: {test_symbol}")
            
            downstream_graph = indexer.get_call_graph(test_symbol, "downstream")
            print(f"[OK] Downstream call graph generated")
            print(f"     Graph length: {len(downstream_graph.graph_string)} chars")
            
            upstream_graph = indexer.get_call_graph(test_symbol, "upstream")
            print(f"[OK] Upstream call graph generated")
            print(f"     Graph length: {len(upstream_graph.graph_string)} chars")
        else:
            print("[WARN] No symbols available for call graph testing")
            
    except Exception as e:
        print(f"[ERROR] Call graph generation failed: {e}")
    
    # Test 8: Semantic search (if available)
    print("\n8. SEMANTIC SEARCH TEST")
    print("-" * 50)
    
    try:
        if semantic_available and indexer.embedding_model and indexer.semantic_index:
            print("Testing semantic search...")
            
            search_query = "function definition"
            start_time = time.time()
            results = indexer.search_semantic(search_query)
            search_time = time.time() - start_time
            
            print(f"[OK] Semantic search completed in {search_time:.4f}s")
            print(f"     Query: '{search_query}'")
            print(f"     Results: {len(results)} hits")
            
            for i, hit in enumerate(results[:3]):  # Show top 3
                print(f"     {i+1}. {hit.symbol} (confidence: {hit.confidence_score:.3f})")
                print(f"        File: {os.path.basename(hit.file_path)}")
        elif not semantic_available:
            print("[WARN] Semantic search not available - missing dependencies")
        elif not indexer.semantic_index:
            print("[WARN] Semantic index empty - may need embedding model")
        else:
            print("[WARN] Semantic search not properly configured")
            
    except Exception as e:
        print(f"[ERROR] Semantic search failed: {e}")
    
    # Performance and architecture analysis
    print("\n" + "=" * 70)
    print("ARCHITECTURE ANALYSIS")
    print("=" * 70)
    
    print("PERFORMANCE OBSERVATIONS:")
    if 'index_time' in locals():
        print(f"• Indexing time: {index_time:.4f}s for {final_status.files_indexed} files")
        if final_status.files_indexed > 0:
            print(f"• Files per second: {final_status.files_indexed / index_time:.1f}")
    
    if 'ref_time' in locals():
        print(f"• Reference search time: {ref_time:.4f}s")
    
    if 'search_time' in locals():
        print(f"• Semantic search time: {search_time:.4f}s")
    
    print("\nCOMPLEXITY FACTORS:")
    print("• AST parsing for every Python file")
    print("• File I/O for every reference lookup")
    print("• Pickle caching for symbol and semantic indices")
    print("• SentenceTransformer model loading and inference")
    print("• In-memory storage of AST nodes and embeddings")
    
    print("\nOPTIMIZATION OPPORTUNITIES:")
    print("• Cache AST parsing results")
    print("• Batch file operations")
    print("• Lazy loading of embedding models")
    print("• Incremental indexing")
    print("• Memory-mapped cache files")
    print("• Parallel file processing")
    
    print(f"\nREADY FOR OPTIMIZATION ANALYSIS")

if __name__ == "__main__":
    asyncio.run(test_code_graph_basic())