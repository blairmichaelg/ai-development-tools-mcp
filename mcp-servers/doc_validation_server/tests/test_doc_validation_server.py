#!/usr/bin/env python3
"""
Basic test suite for doc-validation server tools
"""

import sys
import os
import unittest
import tempfile
import ast
from pathlib import Path

# Fix import path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from doc_validation_server.tools import validate_markdown, validate_rst, validate_docstrings, generate_docstrings


class TestDocValidationTools(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.md_file_path = os.path.join(self.temp_dir.name, "test_doc.md")
        self.rst_file_path = os.path.join(self.temp_dir.name, "test_doc.rst")
        self.py_file_path = os.path.join(self.temp_dir.name, "test_code.py")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_validate_markdown_basic(self):
        """Test basic markdown validation"""
        with open(self.md_file_path, "w") as f:
            f.write("# Title\n\nContent here.\n")
        
        result = validate_markdown(self.md_file_path)
        self.assertIsInstance(result, dict)
        # Basic test - should return a result structure

    def test_validate_rst_basic(self):
        """Test basic RST validation"""
        with open(self.rst_file_path, "w") as f:
            f.write("Title\n=====\n\nContent here.\n")
        
        result = validate_rst(self.rst_file_path)
        self.assertIsInstance(result, dict)
        # Basic test - should return a result structure

    def test_validate_docstrings_basic(self):
        """Test basic docstring validation"""
        with open(self.py_file_path, "w") as f:
            f.write('def example():\n    """Example function."""\n    pass\n')
        
        result = validate_docstrings(self.py_file_path)
        self.assertIsInstance(result, dict)
        # Basic test - should return a result structure

    def test_generate_docstrings_basic(self):
        """Test basic docstring generation"""
        with open(self.py_file_path, "w") as f:
            f.write("def my_function(a, b):\n    return a + b\n")

        result = generate_docstrings(self.py_file_path)
        self.assertIsInstance(result, dict)
        # Basic test - should return a result structure


if __name__ == '__main__':
    unittest.main()
