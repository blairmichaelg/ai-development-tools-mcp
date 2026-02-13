import sys
import subprocess
import json
import time
import os
from pathlib import Path

def check_python_server(server_name, module_path, venv_python):
    print(f"Checking {server_name}...")
    try:
        # Start the server process
        process = subprocess.Popen(
            [venv_python, "-m", module_path],
            cwd=str(Path(venv_python).parent.parent.parent),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait a bit to see if it crashes immediately
        time.sleep(3)
        if process.poll() is not None:
            # It exited
            stdout, stderr = process.communicate()
            print(f"❌ {server_name} failed to start.")
            print(f"Exit code: {process.returncode}")
            print(f"Stderr: {stderr}")
            return False
            
        # It's running, try to terminate gracefully
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            
        print(f"✅ {server_name} started successfully.")
        return True
        
    except Exception as e:
        print(f"❌ {server_name} error: {e}")
        return False

def main():
    project_root = Path.cwd().absolute()
    mcp_servers_root = project_root / "mcp-servers"
    venv_python = mcp_servers_root / ".venv" / "Scripts" / "python.exe"
    
    if not venv_python.exists():
        print("❌ Virtual environment not found. Run setup_mcp.py first.")
        sys.exit(1)
        
    servers = [
        ("code-analysis", "code_analysis.server"),
        ("memory", "memory_graph_server.main"),
        ("doc-validation", "doc_validation_server.server"),
        ("critique-refine", "critique_refine.server_fully_integrated"),
        ("semantic-refactor", "semantic_refactor_server.server"),
        ("test-analysis", "test_runner_server.simple_server"),
        ("code-graph", "code_graph_server")
    ]
    
    print("Verifying MCP Servers...")
    print("=" * 40)
    
    success_count = 0
    for name, module in servers:
        if check_python_server(name, module, str(venv_python)):
            success_count += 1
            
    print("=" * 40)
    print(f"Verification complete: {success_count}/{len(servers)} servers operational.")
    
    # Check for env vars
    print("\nEnvironment Check:")
    if "GOOGLE_API_KEY" not in os.environ:
        print("⚠️ GOOGLE_API_KEY is not set (required for critique-refine).")
    else:
        print("✅ GOOGLE_API_KEY is set.")
        
    if not (mcp_servers_root / "github-mcp-server" / "github-mcp-server.exe").exists():
        print("⚠️ github-mcp-server binary is missing (expected).")

if __name__ == "__main__":
    main()
