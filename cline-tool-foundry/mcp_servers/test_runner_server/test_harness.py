import os
import sys
from mcp_servers.test_runner_server.tools import _run_command_with_timeout

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


def main():
    command = [
        sys.executable,
        "-m",
        "pytest",
        "mcp_servers/test_runner_server/tests/test_minimal.py",
    ]
    try:
        stdout, stderr = _run_command_with_timeout(command, timeout=30)
        print("--- STDOUT ---")
        print(stdout)
        print("--- STDERR ---")
        print(stderr)
        print("--- SUCCESS ---")
    except Exception as e:
        print("--- ERROR ---")
        print(e)


if __name__ == "__main__":
    main()
