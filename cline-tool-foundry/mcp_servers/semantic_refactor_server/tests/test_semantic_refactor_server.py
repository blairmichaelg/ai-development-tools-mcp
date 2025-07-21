import os
import unittest
import tempfile
import asyncio
import sys
import pathlib

# Add the project root to the Python path to allow for absolute imports
project_root = pathlib.Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from mcp_servers.semantic_refactor_server.tools import (
    find_unused_symbols,
    suggest_refactoring_pattern,
    generate_code_summary,
)
from mcp_servers.semantic_refactor_server.models import SymbolLocation, RefactoringOpportunity, CodeSummary


class TestSemanticRefactorTools(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.py_file_path = os.path.join(self.temp_dir.name, "test_code.py")

    def tearDown(self):
        self.temp_dir.cleanup()

    async def test_find_unused_symbols(self):
        with open(self.py_file_path, "w") as f:
            f.write("def unused_function():\n    pass\n")
        
        symbols = await find_unused_symbols(self.py_file_path)
        self.assertEqual(len(symbols), 1)
        self.assertEqual(symbols[0].symbol, "unused_function")

    async def test_suggest_refactoring_pattern(self):
        with open(self.py_file_path, "w") as f:
            f.write("a = 1\na = 1\n")
        
        opportunities = await suggest_refactoring_pattern("extract_method", self.py_file_path)
        self.assertEqual(len(opportunities), 0) # This test case will not find a duplication, as it's not a function body duplication.

    async def test_generate_code_summary_function(self):
        with open(self.py_file_path, "w") as f:
            f.write("def my_func(a: int, b: str) -> bool:\n    return True\n")
        
        summary = await generate_code_summary(self.py_file_path, "my_func")
        self.assertEqual(summary.entity_name, "my_func")
        self.assertIn("Function 'my_func'", summary.summary)
        self.assertEqual(len(summary.inputs), 2)
        self.assertEqual(summary.outputs[0], "bool")

    async def test_generate_code_summary_class(self):
        with open(self.py_file_path, "w") as f:
            f.write("class MyClass:\n    def method_one(self):\n        pass\n")
        
        summary = await generate_code_summary(self.py_file_path, "MyClass")
        self.assertEqual(summary.entity_name, "MyClass")
        self.assertIn("Class 'MyClass'", summary.summary)
        self.assertIn("1 methods", summary.summary)

    async def test_generate_code_summary_not_found(self):
        with open(self.py_file_path, "w") as f:
            f.write("def another_func():\n    pass\n")
        
        with self.assertRaises(ValueError):
            await generate_code_summary(self.py_file_path, "non_existent_func")


if __name__ == '__main__':
    unittest.main()
