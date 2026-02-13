import os
import json
import sys

from pathlib import Path

def get_python_path():
    """Detects the virtual environment python or uses the system python."""
    venv_python = Path("mcp-servers/.venv/Scripts/python.exe")
    if venv_python.exists():
        return str(venv_python.absolute())
    return sys.executable

def update_mcp_json(project_root):
    """Updates .mcp.json with absolute paths."""
    mcp_config_path = project_root / ".mcp.json"
    if not mcp_config_path.exists():
        print(f"Warning: {mcp_config_path} not found.")
        return

    try:
        with open(mcp_config_path, "r") as f:
            config = json.load(f)
        
        mcp_servers_root = project_root / "mcp-servers"
        python_exe = get_python_path()
        
        updated_servers = {}
        for server_name, server_config in config.get("mcpServers", {}).items():
            # Update cwd
            if "cwd" in server_config:
                # Replace old base path with new one (simplistic approach)
                # Better: Construct strictly from project_root
                if "github-mcp-server" in server_config["cwd"]:
                     server_config["cwd"] = str(mcp_servers_root / "github-mcp-server")
                else: 
                     server_config["cwd"] = str(mcp_servers_root)
            
            # Update command if it looks like a python path or hardcoded exe
            cmd = server_config.get("command", "")
            if "python" in cmd.lower() and "exe" not in cmd.lower(): # command: python
                 # Keep 'python' if it is just 'python', or replace if it's an absolute path
                 pass 
            elif "github-mcp-server.exe" in cmd:
                server_config["command"] = str(mcp_servers_root / "github-mcp-server" / "github-mcp-server.exe")
            
            # Update env PYTHONPATH
            if "env" in server_config and "PYTHONPATH" in server_config["env"]:
                server_config["env"]["PYTHONPATH"] = str(mcp_servers_root)
                
            updated_servers[server_name] = server_config

        config["mcpServers"] = updated_servers
        
        with open(mcp_config_path, "w") as f:
            json.dump(config, f, indent=2)
        print(f"Updated {mcp_config_path}")
        
    except Exception as e:
        print(f"Error updating .mcp.json: {e}")

def update_code_analysis_config(project_root):
    """Updates code_analysis/config.yaml with dynamic paths."""
    config_path = project_root / "mcp-servers/code_analysis/config.yaml"
    if not config_path.exists():
        print(f"Warning: {config_path} not found.")
        return

    try:
        # Read as text to preserve comments (ruamel.yaml would be better but standard yaml is safer assumption)
        # Actually standard yaml will lose comments. Let's do a simple text replace if possible for safety,
        # or just warn the user. But the plan said to update it.
        # Given "safe" constraint, let's use a robust replace for the known hardcoded strings.
        
        with open(config_path, "r") as f:
            content = f.read()
            
        # Replace Michael's paths with current user paths
        # Attempt to determine user home
        user_home = str(Path.home())
        # Replace common hardcoded patterns
        # Handle both escaped (YAML/JSON) and unescaped paths
        content = content.replace("C:\\\\Users\\\\Michael", user_home.replace("\\", "\\\\"))
        content = content.replace("C:\\Users\\Michael", user_home)
        
        with open(config_path, "w") as f:
            f.write(content)
            
        print(f"Updated {config_path}")

    except Exception as e:
        print(f"Error updating code_analysis config: {e}")

def update_backup_config(project_root):
    """Updates config/claude_desktop_config.json with simplified paths."""
    config_path = project_root / "config/claude_desktop_config.json"
    if not config_path.exists():
        return

    try:
        with open(config_path, "r") as f:
            content = f.read()
            
        mcp_servers_root = project_root / "mcp-servers"
        # Just do a simple replace of the base path
        content = content.replace("C:\\\\Users\\\\Michael\\\\projects\\\\mcp-servers", str(mcp_servers_root).replace("\\", "\\\\"))
        
        with open(config_path, "w") as f:
            f.write(content)
            
        print(f"Updated {config_path}")

    except Exception as e:
        print(f"Error updating backup config: {e}")

def main():
    project_root = Path.cwd().absolute()
    print(f"Setting up MCP servers in {project_root}...")
    
    update_mcp_json(project_root)
    update_code_analysis_config(project_root)
    update_backup_config(project_root)
    
    print("Setup complete.")

if __name__ == "__main__":
    main()
