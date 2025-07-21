import os
import shutil
import tempfile
import unittest

from mcp_servers.code_graph_server import server, tools


class TestCodeGraphServer(unittest.TestCase):

    def setUp(self):
        """Set up a temporary directory for the test."""
        self.test_dir = tempfile.mkdtemp()
        self.dummy_file_path = os.path.join(self.test_dir, "dummy_module.py")
        with open(self.dummy_file_path, "w", encoding="utf-8") as f:
            f.write("def dummy_function():\n    pass\n")

        # Create a dedicated cache directory for each test
        self.cache_dir = os.path.join(self.test_dir, "cache")
        os.makedirs(self.cache_dir)

    def tearDown(self):
        """Clean up the temporary directory."""
        shutil.rmtree(self.test_dir)

    def test_server_initialization(self):
        """Tests if the MCP server can be initialized."""
        self.assertIsNotNone(server.mcp)

    def test_get_index_status(self):
        """Tests the get_index_status tool."""
        indexer = tools.CodeIndexer(self.test_dir, cache_dir=self.cache_dir)
        indexer.index_thread.join()  # Wait for indexing
        status = tools.get_index_status(indexer)
        self.assertEqual(status.status, "idle")
        self.assertGreaterEqual(status.files_indexed, 1)
        indexer.stop()

    def test_get_symbol_definition(self):
        """Tests the get_symbol_definition tool."""
        indexer = tools.CodeIndexer(self.test_dir, cache_dir=self.cache_dir)
        indexer.index_thread.join()  # Wait for indexing
        definition = tools.get_symbol_definition(indexer, "dummy_function")
        self.assertIsNotNone(definition)
        self.assertEqual(definition.file_path, self.dummy_file_path)
        self.assertIn("def dummy_function", definition.signature)
        self.assertIn("pass", definition.code_block)
        indexer.stop()

    def test_find_references(self):
        """Tests the find_references tool."""
        indexer = tools.CodeIndexer(self.test_dir, cache_dir=self.cache_dir)
        indexer.index_thread.join()  # Wait for indexing
        references = tools.find_references(indexer, "dummy_function")
        self.assertIsNotNone(references)
        self.assertGreaterEqual(len(references), 1)
        self.assertEqual(references[0].file_path, self.dummy_file_path)
        self.assertEqual(references[0].reference_type, "definition")
        indexer.stop()


if __name__ == "__main__":
    unittest.main()
