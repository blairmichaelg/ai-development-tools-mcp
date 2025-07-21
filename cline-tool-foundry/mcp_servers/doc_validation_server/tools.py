import ast
import re
from typing import List, Literal, Optional

import markdown_it
from docutils.core import publish_doctree

from mcp_servers.doc_validation_server.models import DocError, Docstring


def validate_documentation(file_path: str, doc_type: Literal["markdown", "reST"]) -> List[DocError]:
    """
    Validates documentation files (e.g., Markdown, reST) for issues.
    """
    if doc_type not in ["markdown", "reST"]:
        raise ValueError(f"Unsupported documentation type: {doc_type}")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"Documentation file not found: {file_path}")

    errors: List[DocError] = []
    if doc_type == "markdown":
        md = markdown_it.MarkdownIt()
        tokens = md.parse(content)
        
        # Check for missing top-level header
        has_h1 = any(t.type == 'heading_open' and t.tag == 'h1' for t in tokens)
        if not has_h1:
            errors.append(DocError(line=1, error_type="structure", description="Missing top-level Markdown header (H1)."))
        
        # Basic check for broken links (more robust link checking would require network access)
        for i, line in enumerate(content.splitlines()):
            if re.search(r'\[.*?\]\(\s*\)', line):
                errors.append(DocError(line=i + 1, error_type="link", description="Potentially broken link found (empty URL)."))
                
    elif doc_type == "reST":
        try:
            doctree = publish_doctree(content)
            # Basic reST validation: check for severe parsing errors
            if doctree.traverse(lambda node: node.tagname == 'problematic'):
                errors.append(DocError(line=1, error_type="parsing", description="reST parsing issues detected."))
            
            # Check for missing title (heuristic: look for title node)
            if not doctree.traverse(lambda node: node.tagname == 'title'):
                errors.append(DocError(line=1, error_type="structure", description="Missing reST title."))

        except Exception as e:
            errors.append(DocError(line=1, error_type="parsing", description=f"reST parsing failed: {e}"))
            
    return errors


def generate_docstrings(file_path: str, function_name: str, style: Literal["google", "numpy", "reST"] = "google") -> Docstring:
    """
    Auto-generates and inserts a Google-style or NumPy-style docstring for a function.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source_code = f.read()
    except FileNotFoundError:
        return Docstring(
            file_path=file_path,
            function_name=function_name,
            docstring_style=style,
            content="",
            error=f"File not found: {file_path}"
        )

    try:
        tree = ast.parse(source_code)
    except SyntaxError as e:
        return Docstring(
            file_path=file_path,
            function_name=function_name,
            docstring_style=style,
            content=source_code,
            error=f"Syntax error in file: {e}"
        )

    function_node: Optional[ast.FunctionDef] = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            function_node = node
            break

    if not function_node:
        return Docstring(
            file_path=file_path,
            function_name=function_name,
            docstring_style=style,
            content=source_code,
            error=f"Function '{function_name}' not found in '{file_path}'."
        )

    # Extract arguments (excluding self/cls for methods)
    args = []
    for arg in function_node.args.args:
        if function_node.lineno > 0 and arg.arg not in ('self', 'cls'): # Simple heuristic for methods
            args.append(arg.arg)

    # Generate docstring content
    docstring_lines = []
    if style == "google":
        docstring_lines.append(f'Short description of {function_node.name}.')
        docstring_lines.append('')
        if args:
            docstring_lines.append('Args:')
            for arg in args:
                docstring_lines.append(f'    {arg} (type): Description of {arg}.')
    elif style == "numpy":
        docstring_lines.append(f'Short description of {function_node.name}.')
        docstring_lines.append('')
        docstring_lines.append('Parameters')
        docstring_lines.append('----------')
        if args:
            for arg in args:
                docstring_lines.append(f'    {arg} : type')
                docstring_lines.append(f'        Description of {arg}.')
    elif style == "reST":
        docstring_lines.append(f'Short description of {function_node.name}.')
        docstring_lines.append('')
        if args:
            for arg in args:
                docstring_lines.append(f'    :param {arg}: Description of {arg}.')
                docstring_lines.append(f'    :type {arg}: type')

    docstring_content = '"""\n' + '\n'.join(docstring_lines) + '\n"""'

    # Insert the docstring into the AST
    # This is a simplified approach; a more robust solution would involve
    # modifying the AST in place and then unparsing.
    # For now, we'll use string manipulation based on line numbers.
    
    # Check if docstring already exists (simple check for now)
    if ast.get_docstring(function_node):
        return Docstring(
            file_path=file_path,
            function_name=function_name,
            docstring_style=style,
            content=source_code,
            error="Docstring already exists for this function."
        )

    # Find the correct insertion point
    # Get the source lines
    lines = source_code.splitlines()
    
    # Determine indentation of the function body
    # This assumes the function body starts on the line after the def statement,
    # or after existing docstrings/comments.
    
    # Get the line where the function definition ends (including the colon)
    func_def_line_num = function_node.lineno - 1 # 0-indexed
    func_def_line = lines[func_def_line_num]
    
    # Find the indentation of the function definition itself
    func_indent = len(func_def_line) - len(func_def_line.lstrip())
    
    # Docstring indentation should be 4 spaces more than function indentation
    docstring_indent = ' ' * (func_indent + 4)
    
    indented_docstring_lines = [docstring_indent + line if line else '' for line in docstring_content.splitlines()]
    final_docstring_block = '\n'.join(indented_docstring_lines)

    # Insert the docstring right after the function definition line
    new_source_code_lines = (
        lines[:func_def_line_num + 1] +
        [final_docstring_block] +
        lines[func_def_line_num + 1:]
    )
    new_source_code = '\n'.join(new_source_code_lines)

    return Docstring(
        file_path=file_path,
        function_name=function_name,
        docstring_style=style,
        content=new_source_code
    )
