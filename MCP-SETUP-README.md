# MCP Server Setup for Claude Code

## ✅ Configuration Complete!

Your MCP servers have been configured for Claude Code. The configuration file has been placed in Claude's config directory.

## 🔧 Manual Steps Required

### 1. Set GitHub Personal Access Token
You need to set your GitHub Personal Access Token as an environment variable:

**Windows Command Prompt:**
```cmd
set GITHUB_PERSONAL_ACCESS_TOKEN=your_token_here
```

**Windows PowerShell:**
```powershell
$env:GITHUB_PERSONAL_ACCESS_TOKEN="your_token_here"
```

**To make it permanent (recommended):**
1. Press `Win + R`, type `sysdm.cpl`, press Enter
2. Click "Environment Variables"
3. Under "User variables", click "New"
4. Variable name: `GITHUB_PERSONAL_ACCESS_TOKEN`
5. Variable value: your GitHub token

### 2. Create GitHub Personal Access Token
If you don't have one:
1. Go to https://github.com/settings/personal-access-tokens/new
2. Select appropriate permissions (repos, issues, pull_requests, etc.)
3. Copy the generated token

### 3. Setup Virtual Environments (if needed)
If the servers don't work initially, run these commands:

```cmd
cd "C:\users\michael\projects\cline-tool-foundry"
python -m venv .venv
.venv\Scripts\activate
pip install -e .
deactivate

cd "C:\users\michael\projects\global-mcp-servers\memory"
python -m venv venv
venv\Scripts\activate
pip install fastmcp
pip install -e .
deactivate
```

### 4. Restart Claude Code
Close and restart Claude Code to load the new MCP servers.

### 5. Verify Setup
Run this command to verify MCP servers are loaded:
```cmd
claude mcp
```

## 🛠️ Available MCP Servers

Once configured, you'll have access to 8 MCP servers:

**Cline Tool Foundry (6 servers):**
- `code-analysis-server`: Code formatting, linting, analysis
- `doc-validation-server`: Documentation validation, docstring generation
- `semantic-refactor-server`: Refactoring analysis, unused symbol detection
- `test-runner-server`: Test execution with extended timeouts
- `critique-refine-server`: AI-powered code critique and refinement
- `code-graph-server`: Code relationship and dependency analysis

**Global Servers (2 servers):**
- `github`: Comprehensive GitHub API (100+ tools)
- `memory`: Knowledge graph and persistent memory

## 🚨 Troubleshooting

If servers don't load:
1. Check that Python virtual environments exist and have dependencies installed
2. Verify GitHub token is set correctly
3. Ensure all file paths in the config are correct
4. Check Claude Code logs for error messages

## 📁 Files Created

- `claude-mcp-config.json` - Main configuration (already copied to Claude)
- `setup-mcp-servers.bat` - Automated setup script
- `setup-mcp-servers.ps1` - PowerShell setup script  
- `test-mcp-servers.bat` - Server validation script
- `CLAUDE.md` - Updated with MCP instructions

## ✨ Ready to Use!

After completing the manual steps above, your MCP servers will be ready to use with Claude Code. You'll have access to powerful code analysis, GitHub integration, and memory management capabilities!