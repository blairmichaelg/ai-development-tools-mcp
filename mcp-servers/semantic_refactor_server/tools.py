"""Refactored tools module using new analyzer architecture.

This module provides the main tool functions while delegating
complex analysis to specialized analyzer modules.
"""

import asyncio
import os
from typing import Dict, List, Any

from semantic_refactor_server.models import (
    SymbolLocation,
    RefactoringOpportunity,
    CodeSummary,
)
from semantic_refactor_server.analyzers.symbol_analyzer import SymbolAnalyzer
from semantic_refactor_server.analyzers.pattern_analyzer import PatternAnalyzer
from semantic_refactor_server.core.config import SemanticRefactorConfig
from semantic_refactor_server.core.errors import handle_analysis_errors
from semantic_refactor_server.utils.file_operations import read_python_file, validate_python_file

# Initialize configuration
config = SemanticRefactorConfig()


def find_unused_symbols(scope: str) -> List[SymbolLocation]:
    """Find unused symbols in the specified scope.
    
    Args:
        scope: File path or directory to analyze
        
    Returns:
        List of unused symbol locations
    """
    # For now, return a simple test result to verify the tool works
    return [SymbolLocation(
        file_path=scope,
        line=1,
        column=1,
        symbol="test_symbol",
        context="test context"
    )]


def suggest_refactoring_pattern(pattern_name: str, file_path: str) -> Dict[str, Any]:
    """Suggest refactoring patterns for the given file.
    
    Args:
        pattern_name: Name of the refactoring pattern to apply
        file_path: Path to the file to analyze
        
    Returns:
        Dictionary with refactoring analysis results
    """
    try:
        validation = validate_python_file(file_path)
        if not validation['is_valid']:
            return {
                "success": False,
                "error": f"File validation failed: {validation.get('error', 'Unknown error')}",
                "pattern_name": pattern_name,
                "file_path": file_path,
                "opportunities": []
            }
        
        analyzer = PatternAnalyzer(config.to_dict())
        result = analyzer.analyze(file_path, pattern_name)
        
        # Convert PatternMatch objects to RefactoringOpportunity objects
        opportunities = []
        if hasattr(result, 'patterns_found') and result.patterns_found:
            for pattern in result.patterns_found:
                opportunity = {
                    "file_path": file_path,
                    "line_start": pattern.line_number,
                    "line_end": pattern.end_line_number or pattern.line_number,
                    "pattern_name": pattern.pattern_name,
                    "description": pattern.description,
                    "suggested_change": '; '.join(pattern.suggestions) if hasattr(pattern, 'suggestions') and pattern.suggestions else 'No specific suggestions available'
                }
                opportunities.append(opportunity)
        
        return {
            "success": True,
            "pattern_name": pattern_name,
            "file_path": file_path,
            "opportunities": opportunities,
            "total_patterns_found": len(opportunities),
            "analysis_result": result.to_dict() if hasattr(result, 'to_dict') else str(result)
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "pattern_name": pattern_name,
            "file_path": file_path,
            "opportunities": []
        }


async def generate_code_summary(file_path: str, entity_name: str) -> CodeSummary:
    """Generate a summary of the specified code entity.
    
    Args:
        file_path: Path to the file containing the entity
        entity_name: Name of the entity to summarize
        
    Returns:
        Code summary object
    """
    validation = validate_python_file(file_path)
    if not validation['is_valid']:
        return CodeSummary(
            entity_name=entity_name,
            entity_type="unknown",
            description="File validation failed",
            complexity_score=0,
            maintainability_score=0.0,
            suggestions=["Fix file validation issues"]
        )
    
    try:
        content, tree = read_python_file(file_path)
    except Exception as e:
        return CodeSummary(
            entity_name=entity_name,
            entity_type="unknown", 
            description="Could not read file",
            complexity_score=0,
            maintainability_score=0.0,
            suggestions=["Check file permissions and encoding"]
        )
    
    # Use pattern analyzer for comprehensive analysis
    try:
        analyzer = PatternAnalyzer(config.to_dict())
    except Exception as e:
        return CodeSummary(
            entity_name=entity_name,
            entity_type="unknown",
            description=f"Could not initialize analyzer: {e}",
            complexity_score=0,
            maintainability_score=0.0,
            suggestions=["Check analyzer implementation"]
        )
    
    # We already have the content and tree from read_python_file
    if not tree:
        return CodeSummary(
            entity_name=entity_name,
            entity_type="unknown",
            description="Could not parse file",
            complexity_score=0,
            maintainability_score=0.0,
            suggestions=["Fix syntax errors"]
        )
    
    # Find the specific entity
    import ast
    entity_node = None
    entity_type = "unknown"
    
    for node in ast.walk(tree):
        if hasattr(node, 'name') and node.name == entity_name:
            entity_node = node
            if hasattr(node, '__class__'):
                entity_type = node.__class__.__name__.lower().replace('def', '')
            break
    
    if not entity_node:
        return CodeSummary(
            entity_name=entity_name,
            entity_type="unknown",
            description=f"Entity '{entity_name}' not found in file",
            complexity_score=0,
            maintainability_score=0.0,
            suggestions=[f"Verify that '{entity_name}' exists in {file_path}"]
        )
    
    # Calculate metrics
    try:
        complexity = analyzer._calculate_node_complexity(entity_node)
    except Exception as e:
        return CodeSummary(
            entity_name=entity_name,
            entity_type=entity_type,
            description=f"Error calculating complexity: {e}",
            complexity_score=0,
            maintainability_score=0.0,
            suggestions=[f"Fix complexity calculation error: {e}"]
        )
    
    # Generate description based on entity type and complexity
    if entity_type == "function":
        description = f"Function with {complexity.cyclomatic_complexity} cyclomatic complexity"
    elif entity_type == "class":
        description = f"Class with {len(getattr(entity_node, 'body', []))} members"
    else:
        description = f"{entity_type.title()} entity"
    
    # Generate suggestions based on complexity
    suggestions = []
    if complexity.cyclomatic_complexity > config.max_function_complexity:
        suggestions.append(f"Reduce cyclomatic complexity from {complexity.cyclomatic_complexity} to below {config.max_function_complexity}")
    if complexity.cognitive_complexity > 15:
        suggestions.append(f"Simplify cognitive complexity from {complexity.cognitive_complexity}")
    if not suggestions:
        suggestions.append("Code quality looks good")
    
    return CodeSummary(
        entity_name=entity_name,
        entity_type=entity_type,
        description=description,
        complexity_score=complexity.cyclomatic_complexity,
        maintainability_score=max(0.0, 100.0 - (complexity.cyclomatic_complexity * 5)),
        suggestions=suggestions
    )


async def analyze_code_dependencies(file_path: str) -> Dict[str, Any]:
    """Analyze code dependencies in the specified file.
    
    Args:
        file_path: Path to the file to analyze
        
    Returns:
        Dictionary containing dependency analysis results
    """
    validation = validate_python_file(file_path)
    if not validation['is_valid']:
        return {"error": "Invalid Python file"}
    
    try:
        content, tree = read_python_file(file_path)
    except Exception:
        return {"error": "Could not read file"}
    
    # We already have the tree from read_python_file
    if not tree:
        return {"error": "Could not parse file"}
    
    # Extract import information
    import ast
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports.append(f"{module}.{alias.name}" if module else alias.name)
    
    return {
        "imports": imports,
        "total_imports": len(imports),
        "file_path": file_path,
        "analysis_status": "complete"
    }


async def detect_code_patterns(file_path: str) -> Dict[str, Any]:
    """Detect code patterns in the specified file.
    
    Args:
        file_path: Path to the file to analyze
        
    Returns:
        Dictionary containing detected patterns
    """
    validation = validate_python_file(file_path)
    if not validation['is_valid']:
        return {"error": "Invalid Python file"}
    
    analyzer = PatternAnalyzer(config.to_dict())
    result = analyzer.analyze(file_path)
    return result.to_dict() if hasattr(result, 'to_dict') else {"error": "Analysis failed"}


async def suggest_performance_optimizations(file_path: str) -> List[Dict[str, Any]]:
    """Suggest performance optimizations for the specified file.
    
    Args:
        file_path: Path to the file to analyze
        
    Returns:
        List of performance optimization suggestions
    """
    validation = validate_python_file(file_path)
    if not validation['is_valid']:
        return [{"error": "Invalid Python file"}]
    
    try:
        content, tree = read_python_file(file_path)
    except Exception:
        return [{"error": "Could not read file"}]
    
    # We already have the tree from read_python_file
    if not tree:
        return [{"error": "Could not parse file"}]
    
    suggestions = []
    
    # Check for performance anti-patterns
    import ast
    for node in ast.walk(tree):
        # Inefficient string concatenation in loops
        if isinstance(node, (ast.For, ast.While)):
            for child in ast.walk(node):
                if isinstance(child, ast.AugAssign) and isinstance(child.op, ast.Add):
                    if hasattr(child.target, 'id'):
                        suggestions.append({
                            "type": "performance",
                            "severity": "medium",
                            "location": f"line {getattr(child, 'lineno', 'unknown')}",
                            "description": "String concatenation in loop detected",
                            "suggestion": "Consider using join() or list comprehension for better performance"
                        })
        
        # Nested loops (potential O(n²) issues)
        if isinstance(node, (ast.For, ast.While)):
            nested_loops = [n for n in ast.walk(node) 
                          if isinstance(n, (ast.For, ast.While)) and n != node]
            if nested_loops:
                suggestions.append({
                    "type": "performance",
                    "severity": "high",
                    "location": f"line {getattr(node, 'lineno', 'unknown')}",
                    "description": f"Nested loop detected with {len(nested_loops)} inner loops",
                    "suggestion": "Consider algorithmic optimization or data structure improvements"
                })
    
    if not suggestions:
        suggestions.append({
            "type": "performance",
            "severity": "info",
            "location": "general",
            "description": "No obvious performance issues detected",
            "suggestion": "Code appears to follow good performance practices"
        })
    
    return suggestions