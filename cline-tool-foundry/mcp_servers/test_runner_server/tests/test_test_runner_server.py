import os
import unittest
import tempfile
from mcp_servers.test_runner_server.tools import run_tests, get_coverage_data


class TestTestRunnerTools(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_file_path = os.path.join(self.temp_dir.name, "test_code.py")
        self.source_file_path = os.path.join(self.temp_dir.name, "source_code.py")

        with open(self.test_file_path, "w") as f:
            f.write(f"""
import pytest
import sys
sys.path.insert(0, "{self.temp_dir.name}") # Add the temp directory to sys.path
from source_code import my_function

def test_success():
    assert my_function() is True

def test_failure():
    assert False

@pytest.mark.skip(reason="demonstrating skip")
def test_skipped():
    pass
""")
        with open(self.source_file_path, "w") as f:
            f.write("""
def my_function():
    return True

def uncovered_function():
    return False
""")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_run_tests(self):
        result = run_tests(self.test_file_path)
        self.assertEqual(result.passed, 1)
        self.assertEqual(result.failed, 1)
        self.assertEqual(result.skipped, 1)
        self.assertEqual(len(result.details), 1)
        self.assertIn("test_failure", result.details[0].test_name)

    def test_get_coverage_data(self):
        report = get_coverage_data([self.source_file_path], self.test_file_path)
        self.assertGreater(report.total_percent_covered, 0)
        self.assertLess(report.total_percent_covered, 100)
        
        summary = report.file_summaries[0]
        self.assertEqual(os.path.abspath(summary.file_path), os.path.abspath(self.source_file_path))
        self.assertGreater(summary.percent_covered, 0)
        self.assertLess(summary.percent_covered, 100)


if __name__ == '__main__':
    unittest.main()
