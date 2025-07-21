import asyncio
import sys
import ast
import re
import logging
from typing import Dict, List, Tuple

from mcp_servers.semantic_refactor_server.models import (
    SymbolLocation,
    RefactoringOpportunity,
    CodeSummary,
)


async def find_unused_symbols(scope: str) -> List[SymbolLocation]:
    """
    Identifies dead code and unused imports/definitions within a given scope using Vulture.
    """
    logging.info(f"Entering find_unused_symbols with scope: {scope}")
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "vulture", scope,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        result_stdout = stdout.decode().strip()
        result_stderr = stderr.decode().strip()

        logging.info(f"Vulture process finished with exit code {process.returncode}")
        logging.info(f"Vulture stdout:\n{result_stdout}")
        logging.info(f"Vulture stderr:\n{result_stderr}")

        if process.returncode != 0 and "file not found" in result_stderr:
            logging.error(f"Vulture failed with file not found error for scope: {scope}")
            raise FileNotFoundError(f"File or directory not found: {scope}")
        
        if process.returncode != 0 and result_stderr and "file not found" not in result_stderr:
            logging.error(f"Vulture failed with an unexpected error: {result_stderr}")
            raise RuntimeError(f"An unexpected error occurred during unused symbol detection: {result_stderr}")

        unused_symbols: List[SymbolLocation] = []
        pattern = re.compile(r"(.+?):(\d+): unused .+? '(.+?)'")
        for line in result_stdout.splitlines():
            match = pattern.match(line)
            if match:
                file_path, line_num_str, symbol = match.groups()
                logging.info(f"Found unused symbol: {symbol} in {file_path}:{line_num_str}")
                unused_symbols.append(SymbolLocation(
                    file_path=file_path,
                    line=int(line_num_str),
                    column=1,  # Vulture doesn't provide column
                    symbol=symbol,
                    context=""
                ))
        
        logging.info(f"Found {len(unused_symbols)} unused symbols.")
        return unused_symbols
    except FileNotFoundError:
        logging.error("Vulture command not found. Ensure it is installed and in the system's PATH.")
        raise
    except Exception as e:
        logging.error(f"An unexpected error occurred in find_unused_symbols: {e}")
        raise RuntimeError(f"An error occurred during unused symbol detection: {e}")


async def suggest_refactoring_pattern(pattern_name: str, file_path: str) -> List[RefactoringOpportunity]:
    """
    Suggests refactoring opportunities based on a given pattern using AST analysis.
    """
    if pattern_name != "extract_method":
        return []

    try:
        with open(file_path, "r") as f:
            source_code = f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {file_path}")

    opportunities: List[RefactoringOpportunity] = []

    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return opportunities # Cannot parse, return no opportunities

    # Simple duplication detection: find identical function bodies
    # A more advanced approach would involve hashing AST nodes or using a suffix tree.
    
    function_bodies: Dict[int, List[Tuple[int, int, str]]] = {}  # body_hash -> list of (start_line, end_line, function_name)

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            # Extract the body of the function as a string
            # This is a simplification; a true AST comparison would be more robust
            body_lines = source_code.splitlines()[node.body[0].lineno - 1 : node.body[-1].lineno]
            body_content = "\n".join(body_lines).strip()
            
            # Use a simple hash of the body content for duplication detection
            body_hash = hash(body_content)
            
            if body_hash in function_bodies:
                for existing_func_start, existing_func_end, existing_func_name in function_bodies[body_hash]:
                    # Ensure existing_func_end is not None before using
                    end_line = node.end_lineno if node.end_lineno is not None else node.lineno  # Fallback if None
                    opportunities.append(RefactoringOpportunity(
                        file_path=file_path,
                        line_start=existing_func_start,
                        line_end=existing_func_end,
                        pattern_name="extract_method",
                        description=(
                            f"Duplicated function body found between '{existing_func_name}' "
                            f"(lines {existing_func_start}-{existing_func_end}) and '{node.name}' "
                            f"(lines {node.lineno}-{end_line}). "
                            "Consider extracting common logic to a shared helper function."
                        ),
                        suggested_change=f"Extract common logic from {existing_func_name} and {node.name} into a new function."
                    ))
                # Ensure node.end_lineno is not None before storing
                end_line = node.end_lineno if node.end_lineno is not None else node.lineno
                function_bodies[body_hash].append((node.lineno, end_line, node.name))
            else:
                # Ensure node.end_lineno is not None before storing
                end_line = node.end_lineno if node.end_lineno is not None else node.lineno
                function_bodies[body_hash] = [(node.lineno, end_line, node.name)]
                
    return opportunities


async def generate_code_summary(file_path: str, entity_name: str) -> CodeSummary:
    """
    Generates a summary for a given function or class using AST analysis.
    """
    try:
        with open(file_path, "r") as f:
            source_code = f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {file_path}")

    tree = ast.parse(source_code)
    
    class EntityVisitor(ast.NodeVisitor):
        def __init__(self):
            self.summary = None

        def visit_FunctionDef(self, node):
            if node.name == entity_name:
                inputs = [f"{arg.arg}: {ast.unparse(arg.annotation) if arg.annotation else 'Any'}" for arg in node.args.args]
                outputs = [ast.unparse(node.returns) if node.returns else "None"]
                self.summary = CodeSummary(
                    file_path=file_path,
                    entity_name=entity_name,
                    summary=f"Function '{node.name}' with {len(inputs)} inputs and {len(outputs)} outputs.",
                    inputs=inputs,
                    outputs=outputs,
                    side_effects=[]  # Basic implementation
                )
            self.generic_visit(node)

        def visit_ClassDef(self, node):
            if node.name == entity_name:
                methods = [item.name for item in node.body if isinstance(item, ast.FunctionDef)]
                self.summary = CodeSummary(
                    file_path=file_path,
                    entity_name=entity_name,
                    summary=f"Class '{node.name}' with {len(methods)} methods.",
                    inputs=[],
                    outputs=[],
                    side_effects=[]
                )
            self.generic_visit(node)

    visitor = EntityVisitor()
    visitor.visit(tree)

    if visitor.summary:
        return visitor.summary
    else:
        raise ValueError(f"Entity '{entity_name}' not found in '{file_path}'.")
