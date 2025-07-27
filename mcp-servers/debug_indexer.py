#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, '.')
from code_graph_server.tools import CodeIndexer
import asyncio
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

async def test_build():
    print('Creating indexer...')
    indexer = CodeIndexer(r'C:\Users\Michael\projects\AI-self-improvement-engine')
    print('Starting build_index...')
    result = await indexer.build_index()
    print(f'Result: {result}')

if __name__ == "__main__":
    asyncio.run(test_build())