#!/usr/bin/env python3

import sys
import subprocess
import json
import threading
import signal

def is_json_rpc_message(line: str) -> bool:
    line = line.strip()
    if not line:
        return False
    try:
        data = json.loads(line)
        return isinstance(data, dict) and 'jsonrpc' in data
    except (json.JSONDecodeError, ValueError):
        return False

def filter_stdout_thread(process: subprocess.Popen) -> None:
    if not process.stdout:
        return
        
    try:
        while True:
            line = process.stdout.readline()
            if not line:
                break
                
            if is_json_rpc_message(line):
                sys.stdout.write(line)
                sys.stdout.flush()
                
    except Exception:
        pass

def forward_stdin_thread(process: subprocess.Popen) -> None:
    if not process.stdin:
        return
        
    try:
        while True:
            line = sys.stdin.readline()
            if not line:
                break
            process.stdin.write(line)
            process.stdin.flush()
    except Exception:
        pass

def main():
    if len(sys.argv) < 2:
        sys.stderr.write("Usage: python mcp_wrapper.py <server_module>\n")
        sys.exit(1)
    
    server_module = sys.argv[1]
    cmd = [sys.executable, "-m", server_module]
    
    process = None
    
    def cleanup(signum=None, frame=None):
        if process:
            process.terminate()
            process.wait()
        sys.exit(0)
    
    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)
    
    try:
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=0
        )
        
        stdout_thread = threading.Thread(target=filter_stdout_thread, args=(process,), daemon=True)
        stdin_thread = threading.Thread(target=forward_stdin_thread, args=(process,), daemon=True)
        
        stdout_thread.start()
        stdin_thread.start()
        
        process.wait()
        
    except Exception as e:
        sys.stderr.write(f"Wrapper error: {e}\n")
        if process:
            process.terminate()
        sys.exit(1)
    finally:
        cleanup()

if __name__ == "__main__":
    main()