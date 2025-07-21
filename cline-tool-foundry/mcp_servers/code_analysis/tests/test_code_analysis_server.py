import os
import sys
import pathlib
import unittest
import tempfile

# Add the project root to the Python path to allow for absolute imports
project_root = pathlib.Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from mcp_servers.code_analysis_server.tools import analyze_code, format_file
from mcp_servers.code_analysis_server.fastmcp.exceptions import ToolError


class TestCodeAnalysisTools(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        """Set up temporary files for testing."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_file_path = os.path.join(self.temp_dir.name, "test_code.py")

    def tearDown(self):
        """Clean up the temporary directory."""
        self.temp_dir.cleanup()

    async def test_analyze_code_with_issues(self):
        """Test that analyze_code identifies a simple unused import."""
        # This is a more reliable check than unused variables, which can be inconsistent.
        with open(self.test_file_path, "w") as f:
            f.write("import os\nimport sys\n\nprint(sys.version)\n")

        issues = await analyze_code(self.test_file_path)
        self.assertIsInstance(issues, list)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]['code'], 'F401')  # F401: 'os' imported but unused

    async def test_analyze_code_no_issues(self):
        """Test that analyze_code returns an empty list for a clean file."""
        with open(self.test_file_path, "w") as f:
            f.write("print('Hello, world!')\n")

        issues = await analyze_code(self.test_file_path)
        self.assertIsInstance(issues, list)
        self.assertEqual(len(issues), 0)

    async def test_analyze_code_file_not_found(self):
        """Test that analyze_code raises ToolError for a non-existent file."""
        with self.assertRaises(ToolError):
            await analyze_code("non_existent_file.py")

    def test_format_file(self):
        """Test that format_file correctly formats a file."""
        unformatted_code = "import os;import sys;print('hello')"
        with open(self.test_file_path, "w") as f:
            f.write(unformatted_code)

        formatted_content = format_file(self.test_file_path)

        self.assertIn("import os", formatted_content)
        self.assertIn("import sys", formatted_content)
        self.assertIn("print(\"hello\")", formatted_content)
        self.assertNotEqual(unformatted_code, formatted_content)

    def test_format_file_already_formatted(self):
        """Test that format_file does not change an already formatted file."""
        formatted_code = "import os\nimport sys\n\nprint(\"hello\")\n"
        with open(self.test_file_path, "w") as f:
            f.write(formatted_code)

        new_content = format_file(self.test_file_path)
        self.assertEqual(formatted_code, new_content)

    def test_format_file_not_found(self):
        """Test that format_file raises an error for a non-existent file."""
        with self.assertRaises(ToolError):
            format_file("non_existent_file.py")


if __name__ == '__main__':
    unittest.main()
