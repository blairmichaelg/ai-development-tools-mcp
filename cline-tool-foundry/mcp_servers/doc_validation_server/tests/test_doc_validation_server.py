import os
import unittest
import tempfile
import ast
from mcp_servers.doc_validation_server.tools import validate_documentation, generate_docstrings


class TestDocValidationTools(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.md_file_path = os.path.join(self.temp_dir.name, "test_doc.md")
        self.rst_file_path = os.path.join(self.temp_dir.name, "test_doc.rst")
        self.py_file_path = os.path.join(self.temp_dir.name, "test_code.py")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_validate_markdown_valid(self):
        with open(self.md_file_path, "w") as f:
            f.write("# Title\n\n[link](http://example.com)\n")
        errors = validate_documentation(self.md_file_path, "markdown")
        self.assertEqual(len(errors), 0)

    def test_validate_markdown_invalid(self):
        with open(self.md_file_path, "w") as f:
            f.write("No title\n\n[broken]()\n")
        errors = validate_documentation(self.md_file_path, "markdown")
        self.assertEqual(len(errors), 2)
        self.assertTrue(any(e.error_type == "structure" for e in errors))
        self.assertTrue(any(e.error_type == "link" for e in errors))

    def test_validate_rst_valid(self):
        with open(self.rst_file_path, "w") as f:
            f.write("Title\n=====\n")
        errors = validate_documentation(self.rst_file_path, "reST")
        self.assertEqual(len(errors), 0)

    def test_validate_rst_invalid(self):
        with open(self.rst_file_path, "w") as f:
            f.write("No underline\n")
        errors = validate_documentation(self.rst_file_path, "reST")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].error_type, "structure")

    def test_generate_docstrings_inserts_correctly(self):
        with open(self.py_file_path, "w") as f:
            f.write("def my_function(a, b):\n    return a + b\n")

        result = generate_docstrings(self.py_file_path, "my_function", "google")
        
        with open(self.py_file_path, "w") as f:
            f.write(result.content)

        with open(self.py_file_path, "r") as f:
            source_code = f.read()

        tree = ast.parse(source_code)
        function_node = tree.body[0]
        self.assertIsInstance(function_node, ast.FunctionDef)
        if isinstance(function_node, ast.FunctionDef):
            self.assertIsNotNone(ast.get_docstring(function_node))

    def test_generate_docstrings_does_not_overwrite(self):
        original_docstring = '"""This is the original docstring."""'
        with open(self.py_file_path, "w") as f:
            f.write(f"def my_function(a, b):\n    {original_docstring}\n    return a + b\n")
        
        generate_docstrings(self.py_file_path, "my_function", "google")

        with open(self.py_file_path, "r") as f:
            source_code = f.read()
        
        tree = ast.parse(source_code)
        function_node = tree.body[0]
        self.assertIsInstance(function_node, ast.FunctionDef)
        if isinstance(function_node, ast.FunctionDef):
            self.assertEqual(ast.get_docstring(function_node), "This is the original docstring.")


if __name__ == '__main__':
    unittest.main()
