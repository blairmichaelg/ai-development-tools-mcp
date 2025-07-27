#!/usr/bin/env python3
"""
Comprehensive Documentation Validation Tools
Optimized for efficiency, speed, quality, and capability.
"""

import ast
import re
import os
import json
import requests
from typing import List, Dict, Any, Optional, Literal
from dataclasses import dataclass, asdict
from pathlib import Path
import inspect
from urllib.parse import urljoin, urlparse

# Third-party imports with fallbacks
try:
    from markdown_it import MarkdownIt
    HAS_MARKDOWN_IT = True
except ImportError:
    HAS_MARKDOWN_IT = False

try:
    from docutils.core import publish_doctree
    from docutils.utils import Reporter
    HAS_DOCUTILS = True
except ImportError:
    HAS_DOCUTILS = False

@dataclass
class DocIssue:
    """Structured documentation issue."""
    line: int
    column: int = 0
    severity: str = "warning"  # error, warning, info
    type: str = "general"
    message: str = ""
    suggestion: str = ""

@dataclass
class DocstringInfo:
    """Docstring analysis information."""
    function_name: str
    line_number: int
    has_docstring: bool
    docstring_style: Optional[str] = None  # google, numpy, sphinx, plain
    completeness_score: float = 0.0
    missing_sections: List[str] = None
    issues: List[DocIssue] = None

# Core Validation Tools

def validate_markdown(file_path: str) -> Dict[str, Any]:
    """
    Comprehensive Markdown validation with structure, syntax, and style checks.
    
    Args:
        file_path: Path to the Markdown file
        
    Returns:
        Validation result with issues, metrics, and suggestions
    """
    from .validators import MarkdownValidator
    
    validator = MarkdownValidator()
    result = validator.validate_markdown(file_path)
    
    # Convert JSON string back to dict for compatibility
    import json
    return json.loads(result)

def validate_rst(file_path: str) -> Dict[str, Any]:
    """
    Comprehensive reStructuredText validation.
    
    Args:
        file_path: Path to the RST file
        
    Returns:
        Validation result with issues and suggestions
    """
    if not HAS_DOCUTILS:
        return {"error": "docutils not available. Install with: pip install docutils"}
    
    if not os.path.exists(file_path):
        return {"error": f"File not found: {file_path}"}
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        return {"error": f"Unable to decode file: {file_path}"}
    
    issues = []
    
    try:
        # Parse with docutils to catch syntax errors
        doctree = publish_doctree(content)
        
        # Additional custom checks
        lines = content.splitlines()
        
        # Check for proper section structure
        section_chars = ['=', '-', '~', '^', '"', "'"]
        prev_char = None
        
        for i, line in enumerate(lines):
            if line and all(c == line[0] for c in line) and line[0] in section_chars:
                if prev_char and section_chars.index(line[0]) <= section_chars.index(prev_char):
                    issues.append(DocIssue(i+1, 0, "warning", "structure", 
                        "Section level may be incorrect"))
                prev_char = line[0]
        
    except Exception as e:
        issues.append(DocIssue(1, 0, "error", "syntax", f"RST parsing error: {str(e)}"))
    
    return {
        "success": True,
        "file": file_path,
        "issues": [asdict(issue) for issue in issues],
        "summary": {
            "total_issues": len(issues),
            "by_severity": {sev: len([i for i in issues if i.severity == sev]) 
                          for sev in ["error", "warning", "info"]}
        }
    }

def validate_docstrings(file_path: str, style: str = "google") -> Dict[str, Any]:
    """
    Comprehensive Python docstring validation and analysis.
    
    Args:
        file_path: Path to Python file
        style: Docstring style to validate against (google, numpy, sphinx)
        
    Returns:
        Analysis of all docstrings in the file
    """
    if not os.path.exists(file_path):
        return {"error": f"File not found: {file_path}"}
    
    if not file_path.endswith('.py'):
        return {"error": "File must be a Python file (.py)"}
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        return {"error": f"Unable to decode file: {file_path}"}
    
    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        return {"error": f"Python syntax error: {e}"}
    
    docstring_info = []
    
    # Analyze module docstring
    if ast.get_docstring(tree):
        docstring_info.append(DocstringInfo(
            function_name="<module>",
            line_number=1,
            has_docstring=True,
            docstring_style=_detect_docstring_style(ast.get_docstring(tree)),
            completeness_score=_calculate_docstring_completeness(ast.get_docstring(tree), None)
        ))
    
    # Analyze function and class docstrings
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            docstring = ast.get_docstring(node)
            info = DocstringInfo(
                function_name=node.name,
                line_number=node.lineno,
                has_docstring=docstring is not None,
                docstring_style=_detect_docstring_style(docstring) if docstring else None,
                completeness_score=_calculate_docstring_completeness(docstring, node) if docstring else 0.0
            )
            
            if docstring:
                info.missing_sections = _analyze_missing_sections(docstring, node, style)
                info.issues = _validate_docstring_style(docstring, style)
            
            docstring_info.append(info)
    
    # Calculate summary statistics
    total_functions = len([d for d in docstring_info if d.function_name != "<module>"])
    documented_functions = len([d for d in docstring_info if d.has_docstring and d.function_name != "<module>"])
    coverage = (documented_functions / total_functions * 100) if total_functions > 0 else 100
    
    return {
        "success": True,
        "file": file_path,
        "docstrings": [asdict(info) for info in docstring_info],
        "summary": {
            "total_functions": total_functions,
            "documented_functions": documented_functions,
            "coverage_percentage": round(coverage, 2),
            "average_completeness": round(
                sum(d.completeness_score for d in docstring_info) / len(docstring_info) * 100, 2
            ) if docstring_info else 0
        }
    }

def analyze_doc_coverage(directory_path: str, file_patterns: List[str] = None) -> Dict[str, Any]:
    """
    Analyze documentation coverage across a project.
    
    Args:
        directory_path: Root directory to analyze
        file_patterns: List of file patterns to include (default: ["*.py", "*.md", "*.rst"])
        
    Returns:
        Comprehensive documentation coverage analysis
    """
    if file_patterns is None:
        file_patterns = ["*.py", "*.md", "*.rst"]
    
    if not os.path.exists(directory_path):
        return {"error": f"Directory not found: {directory_path}"}
    
    project_path = Path(directory_path)
    results = {
        "project_path": directory_path,
        "python_files": [],
        "doc_files": [],
        "summary": {}
    }
    
    # Analyze Python files
    python_files = list(project_path.rglob("*.py"))
    total_functions = 0
    documented_functions = 0
    
    for py_file in python_files:
        try:
            doc_result = validate_docstrings(str(py_file))
            if doc_result.get("success"):
                file_summary = doc_result["summary"]
                total_functions += file_summary["total_functions"]
                documented_functions += file_summary["documented_functions"]
                
                results["python_files"].append({
                    "file": str(py_file.relative_to(project_path)),
                    "functions": file_summary["total_functions"],
                    "documented": file_summary["documented_functions"],
                    "coverage": file_summary["coverage_percentage"]
                })
        except Exception:
            continue
    
    # Find documentation files
    for pattern in ["*.md", "*.rst", "*.txt"]:
        doc_files = list(project_path.rglob(pattern))
        results["doc_files"].extend([
            str(f.relative_to(project_path)) for f in doc_files
        ])
    
    # Calculate overall statistics
    overall_coverage = (documented_functions / total_functions * 100) if total_functions > 0 else 0
    
    results["summary"] = {
        "total_python_files": len(python_files),
        "total_functions": total_functions,
        "documented_functions": documented_functions,
        "overall_coverage": round(overall_coverage, 2),
        "documentation_files": len(results["doc_files"]),
        "has_readme": any("readme" in f.lower() for f in results["doc_files"])
    }
    
    return {"success": True, **results}

# Generation Tools

def generate_docstrings(file_path: str, style: str = "google", overwrite: bool = False) -> Dict[str, Any]:
    """
    Generate missing docstrings for Python functions and classes.
    
    Args:
        file_path: Path to Python file
        style: Docstring style (google, numpy, sphinx)
        overwrite: Whether to overwrite existing docstrings
        
    Returns:
        Generated docstrings and modification summary
    """
    if not os.path.exists(file_path):
        return {"error": f"File not found: {file_path}"}
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        return {"error": f"Unable to decode file: {file_path}"}
    
    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        return {"error": f"Python syntax error: {e}"}
    
    lines = content.splitlines()
    generated_docstrings = []
    
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            existing_docstring = ast.get_docstring(node)
            
            if existing_docstring and not overwrite:
                continue
            
            # Generate docstring based on function signature
            docstring = _generate_docstring_for_node(node, style)
            
            if docstring:
                generated_docstrings.append({
                    "name": node.name,
                    "line": node.lineno,
                    "type": type(node).__name__,
                    "docstring": docstring,
                    "action": "overwrite" if existing_docstring else "add"
                })
    
    return {
        "success": True,
        "file": file_path,
        "generated_docstrings": generated_docstrings,
        "summary": {
            "total_generated": len(generated_docstrings),
            "style_used": style
        }
    }

def generate_api_docs(directory_path: str, output_format: str = "markdown") -> Dict[str, Any]:
    """
    Generate API documentation from Python code.
    
    Args:
        directory_path: Root directory to analyze
        output_format: Output format (markdown, rst)
        
    Returns:
        Generated API documentation structure
    """
    if not os.path.exists(directory_path):
        return {"error": f"Directory not found: {directory_path}"}
    
    project_path = Path(directory_path)
    api_docs = []
    
    # Find all Python files
    python_files = list(project_path.rglob("*.py"))
    
    for py_file in python_files:
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            file_doc = {
                "file": str(py_file.relative_to(project_path)),
                "module_docstring": ast.get_docstring(tree),
                "classes": [],
                "functions": []
            }
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_info = {
                        "name": node.name,
                        "docstring": ast.get_docstring(node),
                        "methods": []
                    }
                    
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            class_info["methods"].append({
                                "name": item.name,
                                "docstring": ast.get_docstring(item),
                                "args": [arg.arg for arg in item.args.args]
                            })
                    
                    file_doc["classes"].append(class_info)
                
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.col_offset == 0:
                    file_doc["functions"].append({
                        "name": node.name,
                        "docstring": ast.get_docstring(node),
                        "args": [arg.arg for arg in node.args.args]
                    })
            
            api_docs.append(file_doc)
            
        except Exception:
            continue
    
    return {
        "success": True,
        "directory": directory_path,
        "api_documentation": api_docs,
        "format": output_format
    }

def generate_readme_template(project_name: str, project_type: str = "python") -> Dict[str, str]:
    """
    Generate a comprehensive README template.
    
    Args:
        project_name: Name of the project
        project_type: Type of project (python, javascript, etc.)
        
    Returns:
        Generated README content
    """
    templates = {
        "python": f"""# {project_name}

## Description
Brief description of what this project does and who it's for.

## Installation

### Prerequisites
- Python 3.8+
- pip

### Install from PyPI
```bash
pip install {project_name.lower().replace(' ', '-')}
```

### Install from source
```bash
git clone https://github.com/username/{project_name.lower().replace(' ', '-')}.git
cd {project_name.lower().replace(' ', '-')}
pip install -e .
```

## Usage

### Basic Example
```python
import {project_name.lower().replace(' ', '_').replace('-', '_')}

# Your code here
```

### Advanced Usage
Describe more complex use cases here.

## API Reference
Link to detailed API documentation.

## Contributing
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Testing
```bash
pytest tests/
```

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Changelog
See [CHANGELOG.md](CHANGELOG.md) for details.

## Support
- Documentation: [link]
- Issues: [GitHub Issues](https://github.com/username/{project_name.lower().replace(' ', '-')}/issues)
- Discussions: [GitHub Discussions](https://github.com/username/{project_name.lower().replace(' ', '-')}/discussions)
""",

        "javascript": f"""# {project_name}

## Description
Brief description of what this project does and who it's for.

## Installation

### Prerequisites
- Node.js 16+
- npm or yarn

### Install
```bash
npm install {project_name.lower().replace(' ', '-')}
```

## Usage

### Basic Example
```javascript
const {{{project_name.replace(' ', '')}}} = require('{project_name.lower().replace(' ', '-')}');

// Your code here
```

## API Reference
Link to detailed API documentation.

## Contributing
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Testing
```bash
npm test
```

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
"""
    }
    
    template = templates.get(project_type, templates["python"])
    
    return {
        "success": True,
        "project_name": project_name,
        "project_type": project_type,
        "readme_content": template
    }

# Analysis Tools

def check_doc_links(file_path: str, base_url: str = None) -> Dict[str, Any]:
    """
    Check all links in documentation for validity.
    
    Args:
        file_path: Path to documentation file
        base_url: Base URL for relative links
        
    Returns:
        Link validation results
    """
    if not os.path.exists(file_path):
        return {"error": f"File not found: {file_path}"}
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        return {"error": f"Unable to decode file: {file_path}"}
    
    # Extract all links
    markdown_links = re.findall(r'\[.*?\]\((.*?)\)', content)
    html_links = re.findall(r'href=["\']([^"\']*)["\']', content)
    all_links = markdown_links + html_links
    
    link_results = []
    
    for link in all_links:
        result = {
            "url": link,
            "type": "unknown",
            "status": "unchecked",
            "message": ""
        }
        
        if link.startswith('#'):
            result["type"] = "anchor"
            result["status"] = "skipped"
            result["message"] = "Anchor links not validated"
        elif link.startswith(('http://', 'https://')):
            result["type"] = "external"
            # Note: Actual HTTP checking would require network access
            result["status"] = "skipped"
            result["message"] = "External links require network access"
        elif link.startswith('/') or '://' not in link:
            result["type"] = "relative"
            if base_url:
                full_url = urljoin(base_url, link)
                result["url"] = full_url
            result["status"] = "skipped"
            result["message"] = "Relative links require base URL"
        
        link_results.append(result)
    
    return {
        "success": True,
        "file": file_path,
        "links": link_results,
        "summary": {
            "total_links": len(all_links),
            "by_type": {
                link_type: len([l for l in link_results if l["type"] == link_type])
                for link_type in ["external", "relative", "anchor", "unknown"]
            }
        }
    }

def analyze_doc_structure(file_path: str) -> Dict[str, Any]:
    """
    Analyze the structure and organization of documentation.
    
    Args:
        file_path: Path to documentation file
        
    Returns:
        Structure analysis results
    """
    if not os.path.exists(file_path):
        return {"error": f"File not found: {file_path}"}
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        return {"error": f"Unable to decode file: {file_path}"}
    
    lines = content.splitlines()
    structure = {
        "headings": [],
        "sections": [],
        "code_blocks": [],
        "lists": [],
        "tables": []
    }
    
    current_section = None
    
    for i, line in enumerate(lines):
        line_num = i + 1
        
        # Detect headings
        if line.startswith('#'):
            level = len(line) - len(line.lstrip('#'))
            title = line.lstrip('# ').strip()
            heading = {
                "level": level,
                "title": title,
                "line": line_num
            }
            structure["headings"].append(heading)
            
            if level <= 2:  # Consider H1 and H2 as section markers
                if current_section:
                    current_section["end_line"] = line_num - 1
                current_section = {
                    "title": title,
                    "level": level,
                    "start_line": line_num,
                    "end_line": None
                }
                structure["sections"].append(current_section)
        
        # Detect code blocks
        elif line.strip().startswith('```'):
            structure["code_blocks"].append({
                "line": line_num,
                "language": line.strip()[3:].strip() or "unknown"
            })
        
        # Detect lists
        elif re.match(r'^\s*[-*+]\s', line):
            structure["lists"].append({
                "line": line_num,
                "type": "unordered",
                "indent_level": len(line) - len(line.lstrip())
            })
        
        elif re.match(r'^\s*\d+\.\s', line):
            structure["lists"].append({
                "line": line_num,
                "type": "ordered",
                "indent_level": len(line) - len(line.lstrip())
            })
        
        # Detect tables (simple detection)
        elif '|' in line and line.strip().startswith('|'):
            structure["tables"].append({
                "line": line_num
            })
    
    # Close last section
    if current_section and current_section["end_line"] is None:
        current_section["end_line"] = len(lines)
    
    # Calculate metrics
    metrics = {
        "total_lines": len(lines),
        "total_headings": len(structure["headings"]),
        "heading_distribution": {},
        "average_section_length": 0,
        "code_block_count": len(structure["code_blocks"]),
        "list_count": len(structure["lists"]),
        "table_count": len(structure["tables"])
    }
    
    # Heading level distribution
    for heading in structure["headings"]:
        level = f"H{heading['level']}"
        metrics["heading_distribution"][level] = metrics["heading_distribution"].get(level, 0) + 1
    
    # Average section length
    if structure["sections"]:
        total_section_lines = sum(
            s["end_line"] - s["start_line"] + 1 
            for s in structure["sections"] 
            if s["end_line"]
        )
        metrics["average_section_length"] = round(total_section_lines / len(structure["sections"]), 1)
    
    return {
        "success": True,
        "file": file_path,
        "structure": structure,
        "metrics": metrics
    }

def suggest_doc_improvements(file_path: str) -> Dict[str, Any]:
    """
    Suggest improvements for documentation quality and structure.
    
    Args:
        file_path: Path to documentation file
        
    Returns:
        Improvement suggestions
    """
    # First get structure analysis
    structure_result = analyze_doc_structure(file_path)
    if not structure_result.get("success"):
        return structure_result
    
    structure = structure_result["structure"]
    metrics = structure_result["metrics"]
    suggestions = []
    
    # Check for missing sections in README-like files
    if "readme" in file_path.lower():
        essential_sections = ["installation", "usage", "contributing", "license"]
        headings_lower = [h["title"].lower() for h in structure["headings"]]
        
        for section in essential_sections:
            if not any(section in heading for heading in headings_lower):
                suggestions.append({
                    "type": "structure",
                    "priority": "medium",
                    "message": f"Consider adding a '{section.title()}' section"
                })
    
    # Check heading hierarchy
    heading_levels = [h["level"] for h in structure["headings"]]
    for i in range(1, len(heading_levels)):
        if heading_levels[i] > heading_levels[i-1] + 1:
            suggestions.append({
                "type": "structure",
                "priority": "low",
                "message": f"Heading hierarchy jumps from H{heading_levels[i-1]} to H{heading_levels[i]} at line {structure['headings'][i]['line']}"
            })
    
    # Check for very short or very long sections
    for section in structure["sections"]:
        if section["end_line"]:
            length = section["end_line"] - section["start_line"]
            if length < 3:
                suggestions.append({
                    "type": "content",
                    "priority": "low",
                    "message": f"Section '{section['title']}' is very short ({length} lines)"
                })
            elif length > 100:
                suggestions.append({
                    "type": "content",
                    "priority": "medium",
                    "message": f"Section '{section['title']}' is very long ({length} lines). Consider breaking it up."
                })
    
    # Check for missing code examples
    if metrics["code_block_count"] == 0 and "api" in file_path.lower():
        suggestions.append({
            "type": "content",
            "priority": "high",
            "message": "API documentation should include code examples"
        })
    
    return {
        "success": True,
        "file": file_path,
        "suggestions": suggestions,
        "summary": {
            "total_suggestions": len(suggestions),
            "by_priority": {
                priority: len([s for s in suggestions if s["priority"] == priority])
                for priority in ["high", "medium", "low"]
            }
        }
    }

# Formatting Tools

def format_docstrings(file_path: str, style: str = "google") -> Dict[str, Any]:
    """
    Format existing docstrings to match a specific style.
    
    Args:
        file_path: Path to Python file
        style: Target docstring style (google, numpy, sphinx)
        
    Returns:
        Formatting results and suggested changes
    """
    validation_result = validate_docstrings(file_path, style)
    if not validation_result.get("success"):
        return validation_result
    
    formatting_suggestions = []
    
    for docstring_info in validation_result["docstrings"]:
        if docstring_info["has_docstring"]:
            current_style = docstring_info.get("docstring_style", "unknown")
            if current_style != style:
                formatting_suggestions.append({
                    "function": docstring_info["function_name"],
                    "line": docstring_info["line_number"],
                    "current_style": current_style,
                    "target_style": style,
                    "action": f"Convert from {current_style} to {style} style"
                })
    
    return {
        "success": True,
        "file": file_path,
        "target_style": style,
        "formatting_suggestions": formatting_suggestions,
        "summary": {
            "functions_to_format": len(formatting_suggestions)
        }
    }

def standardize_doc_format(directory_path: str, style: str = "google") -> Dict[str, Any]:
    """
    Standardize documentation format across a project.
    
    Args:
        directory_path: Root directory to process
        style: Target documentation style
        
    Returns:
        Standardization plan and summary
    """
    if not os.path.exists(directory_path):
        return {"error": f"Directory not found: {directory_path}"}
    
    project_path = Path(directory_path)
    standardization_plan = []
    
    # Process Python files
    for py_file in project_path.rglob("*.py"):
        format_result = format_docstrings(str(py_file), style)
        if format_result.get("success") and format_result["formatting_suggestions"]:
            standardization_plan.append({
                "file": str(py_file.relative_to(project_path)),
                "suggestions": format_result["formatting_suggestions"]
            })
    
    total_functions = sum(len(plan["suggestions"]) for plan in standardization_plan)
    
    return {
        "success": True,
        "directory": directory_path,
        "target_style": style,
        "standardization_plan": standardization_plan,
        "summary": {
            "files_to_process": len(standardization_plan),
            "functions_to_standardize": total_functions
        }
    }

# Helper Functions

def _detect_docstring_style(docstring: str) -> str:
    """Detect the style of a docstring."""
    if not docstring:
        return "none"
    
    if "Args:" in docstring or "Returns:" in docstring:
        return "google"
    elif "Parameters" in docstring or "Returns" in docstring:
        return "numpy"
    elif ":param" in docstring or ":return" in docstring:
        return "sphinx"
    else:
        return "plain"

def _calculate_docstring_completeness(docstring: str, node: ast.AST) -> float:
    """Calculate how complete a docstring is."""
    if not docstring:
        return 0.0
    
    score = 0.3  # Base score for having a docstring
    
    # Check for description
    if len(docstring.strip()) > 10:
        score += 0.2
    
    # Check for parameters documentation (if function has parameters)
    if node and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if node.args.args:
            if any(keyword in docstring.lower() for keyword in ["args:", "parameters", ":param"]):
                score += 0.25
        
        # Check for return documentation
        if any(keyword in docstring.lower() for keyword in ["returns:", "return", ":return"]):
            score += 0.25
    
    return min(score, 1.0)

def _analyze_missing_sections(docstring: str, node: ast.AST, style: str) -> List[str]:
    """Analyze which sections are missing from a docstring."""
    missing = []
    
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return missing
    
    # Check for parameters
    if node.args.args:
        if style == "google" and "Args:" not in docstring:
            missing.append("Args")
        elif style == "numpy" and "Parameters" not in docstring:
            missing.append("Parameters")
        elif style == "sphinx" and ":param" not in docstring:
            missing.append("Parameters")
    
    # Check for return documentation
    if style == "google" and "Returns:" not in docstring:
        missing.append("Returns")
    elif style == "numpy" and "Returns" not in docstring:
        missing.append("Returns")
    elif style == "sphinx" and ":return" not in docstring:
        missing.append("Returns")
    
    return missing

def _validate_docstring_style(docstring: str, style: str) -> List[DocIssue]:
    """Validate docstring against a specific style."""
    issues = []
    
    if style == "google":
        # Check for proper Google style sections
        if "Args:" in docstring and not re.search(r"Args:\s*\n\s+\w+", docstring):
            issues.append(DocIssue(1, 0, "warning", "format", "Args section format may be incorrect"))
    
    return issues

def _generate_docstring_for_node(node: ast.AST, style: str) -> str:
    """Generate a docstring for an AST node."""
    if isinstance(node, ast.ClassDef):
        if style == "google":
            return f'"""{node.name} class.\n\n    A class for {node.name.lower()} operations.\n    """'
    
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = [arg.arg for arg in node.args.args if arg.arg != 'self']
        
        if style == "google":
            docstring_parts = [f'"""{node.name.replace("_", " ").title()}.']
            
            if args:
                docstring_parts.append("\n\n    Args:")
                for arg in args:
                    docstring_parts.append(f"        {arg}: Description of {arg}.")
            
            docstring_parts.append("\n\n    Returns:")
            docstring_parts.append("        Description of return value.")
            docstring_parts.append('\n    """')
            
            return "".join(docstring_parts)
    
    return None