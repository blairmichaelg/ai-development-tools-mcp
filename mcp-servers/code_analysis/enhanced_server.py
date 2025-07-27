#!/usr/bin/env python3
"""
Enhanced Code Analysis MCP Server v2.0
A comprehensive, optimized toolkit for code analysis with advanced caching,
logging, error handling, and performance monitoring.
"""

import asyncio
import time
from fastmcp import FastMCP
from core.config import get_config, configure_logging
from core.logger import get_logger, configure_logging
from core.cache import get_cache_manager
from core.errors import handle_error, create_success_response, create_error_response, ErrorCode
from analyzers.quality_analyzer import QualityAnalyzer
from analyzers.security_analyzer import SecurityAnalyzer  
from analyzers.pattern_analyzer import PatternAnalyzer

# Initialize configuration and logging
config = get_config()
configure_logging(config.logging.__dict__)
logger = get_logger("server")

# Initialize analyzers
quality_analyzer = QualityAnalyzer()
security_analyzer = SecurityAnalyzer()
pattern_analyzer = PatternAnalyzer()

# Initialize cache manager
cache_manager = get_cache_manager()

logger.info("Enhanced Code Analysis Server v2.0 starting up", 
           config_name=config.name, 
           cache_backend=config.cache.backend,
           max_workers=config.tools.max_workers)


# Core Analysis Tools

@handle_error
async def analyze_code_quality(file_path: str, tools: list = None) -> str:
    """
    Comprehensive code quality analysis using multiple tools.
    
    Args:
        file_path: Path to Python file to analyze
        tools: List of tools to use (flake8, pylint, mypy, bandit)
    
    Returns:
        JSON string with quality analysis results
    """
    start_time = time.time()
    logger.info(f"Starting code quality analysis", file_path=file_path, tools=tools)
    
    try:
        result = quality_analyzer.analyze_quality(file_path, tools)
        duration = time.time() - start_time
        logger.log_performance("analyze_code_quality", duration, file_path=file_path)
        return result
    except Exception as e:
        logger.error(f"Quality analysis failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


@handle_error
async def analyze_code_structure(file_path: str) -> str:
    """
    Analyze code structure using AST parsing.
    
    Returns detailed information about classes, functions, imports, etc.
    """
    start_time = time.time()
    logger.info(f"Starting code structure analysis", file_path=file_path)
    
    try:
        # Import here to avoid circular imports
        from .tools import analyze_code_structure as _analyze_structure
        result = await _analyze_structure(file_path)
        duration = time.time() - start_time
        logger.log_performance("analyze_code_structure", duration, file_path=file_path)
        return result
    except Exception as e:
        logger.error(f"Structure analysis failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


@handle_error
async def analyze_code_metrics(file_path: str) -> str:
    """
    Calculate comprehensive code metrics.
    
    Returns metrics like LOC, complexity, maintainability index, etc.
    """
    start_time = time.time()
    logger.info(f"Starting code metrics analysis", file_path=file_path)
    
    try:
        from .tools import analyze_code_metrics as _analyze_metrics
        result = await _analyze_metrics(file_path)
        duration = time.time() - start_time
        logger.log_performance("analyze_code_metrics", duration, file_path=file_path)
        return result
    except Exception as e:
        logger.error(f"Metrics analysis failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


@handle_error
async def analyze_security_issues(file_path: str) -> str:
    """
    Analyze code for security vulnerabilities using bandit and custom checks.
    """
    start_time = time.time()
    logger.info(f"Starting security analysis", file_path=file_path)
    
    try:
        result = security_analyzer.analyze_security_issues(file_path)
        duration = time.time() - start_time
        logger.log_performance("analyze_security_issues", duration, file_path=file_path)
        return result
    except Exception as e:
        logger.error(f"Security analysis failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


@handle_error
async def detect_code_patterns(file_path: str) -> str:
    """
    Detect common code patterns and potential issues.
    """
    start_time = time.time()
    logger.info(f"Starting pattern detection", file_path=file_path)
    
    try:
        result = pattern_analyzer.detect_code_patterns(file_path)
        duration = time.time() - start_time
        logger.log_performance("detect_code_patterns", duration, file_path=file_path)
        return result
    except Exception as e:
        logger.error(f"Pattern detection failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


# Formatting and Fixing Tools

@handle_error
async def format_code(file_path: str, formatter: str = "black") -> str:
    """Format code using specified formatter (black, autopep8)."""
    start_time = time.time()
    logger.info(f"Starting code formatting", file_path=file_path, formatter=formatter)
    
    try:
        from .tools import format_code as _format_code
        result = await _format_code(file_path, formatter)
        duration = time.time() - start_time
        logger.log_performance("format_code", duration, file_path=file_path, formatter=formatter)
        return result
    except Exception as e:
        logger.error(f"Code formatting failed: {str(e)}", file_path=file_path, formatter=formatter, exc_info=True)
        raise


@handle_error
async def fix_code_issues(file_path: str, auto_fix: bool = False) -> str:
    """Identify and optionally auto-fix common code issues."""
    start_time = time.time()
    logger.info(f"Starting code issue fixing", file_path=file_path, auto_fix=auto_fix)
    
    try:
        from .tools import fix_code_issues as _fix_issues
        result = await _fix_issues(file_path, auto_fix)
        duration = time.time() - start_time
        logger.log_performance("fix_code_issues", duration, file_path=file_path, auto_fix=auto_fix)
        return result
    except Exception as e:
        logger.error(f"Code issue fixing failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


@handle_error
async def optimize_imports(file_path: str) -> str:
    """Optimize and sort imports using isort."""
    start_time = time.time()
    logger.info(f"Starting import optimization", file_path=file_path)
    
    try:
        from .tools import optimize_imports as _optimize_imports
        result = await _optimize_imports(file_path)
        duration = time.time() - start_time
        logger.log_performance("optimize_imports", duration, file_path=file_path)
        return result
    except Exception as e:
        logger.error(f"Import optimization failed: {str(e)}", file_path=file_path, exc_info=True)
        raise


# Server Management Tools

@handle_error
async def get_server_status() -> str:
    """Get comprehensive server status and statistics."""
    try:
        cache_stats = cache_manager.get_stats()
        
        status = {
            "server": {
                "name": config.name,
                "version": config.version,
                "uptime": time.time() - start_time,
                "status": "running"
            },
            "configuration": {
                "cache_backend": config.cache.backend,
                "max_workers": config.tools.max_workers,
                "timeout": config.tools.timeout,
                "log_level": config.logging.level
            },
            "cache": cache_stats,
            "analyzers": {
                "quality": "active",
                "security": "active", 
                "pattern": "active"
            }
        }
        
        return create_success_response(status, "Server status retrieved successfully")
        
    except Exception as e:
        logger.error(f"Failed to get server status: {str(e)}", exc_info=True)
        raise


@handle_error
async def clear_cache() -> str:
    """Clear all cached analysis results."""
    try:
        cache_manager.clear()
        logger.info("Cache cleared by user request")
        return create_success_response({"cache_cleared": True}, "Cache cleared successfully")
    except Exception as e:
        logger.error(f"Failed to clear cache: {str(e)}", exc_info=True)
        raise


@handle_error
async def get_cache_stats() -> str:
    """Get cache statistics."""
    try:
        stats = cache_manager.get_stats()
        return create_success_response(stats, "Cache statistics retrieved successfully")
    except Exception as e:
        logger.error(f"Failed to get cache stats: {str(e)}", exc_info=True)
        raise


# Batch Processing Tools

@handle_error
async def batch_analyze_files(file_paths: list, analysis_types: list = None) -> str:
    """
    Analyze multiple files in batch with progress tracking.
    
    Args:
        file_paths: List of file paths to analyze
        analysis_types: Types of analysis to perform (quality, security, patterns)
    """
    if analysis_types is None:
        analysis_types = ["quality", "security", "patterns"]
    
    logger.info(f"Starting batch analysis", 
               file_count=len(file_paths), 
               analysis_types=analysis_types)
    
    results = {
        "batch_id": f"batch_{int(time.time())}",
        "total_files": len(file_paths),
        "analysis_types": analysis_types,
        "results": [],
        "summary": {
            "successful": 0,
            "failed": 0,
            "total_duration": 0
        }
    }
    
    start_time = time.time()
    
    # Process files in batches
    batch_size = config.tools.batch_size
    for i in range(0, len(file_paths), batch_size):
        batch_files = file_paths[i:i + batch_size]
        
        # Create tasks for this batch
        tasks = []
        for file_path in batch_files:
            for analysis_type in analysis_types:
                if analysis_type == "quality":
                    tasks.append(("quality", file_path, analyze_code_quality(file_path)))
                elif analysis_type == "security":
                    tasks.append(("security", file_path, analyze_security_issues(file_path)))
                elif analysis_type == "patterns":
                    tasks.append(("patterns", file_path, detect_code_patterns(file_path)))
        
        # Execute batch
        batch_results = await asyncio.gather(*[task[2] for task in tasks], return_exceptions=True)
        
        # Process results
        for idx, result in enumerate(batch_results):
            analysis_type, file_path, _ = tasks[idx]
            
            if isinstance(result, Exception):
                results["results"].append({
                    "file_path": file_path,
                    "analysis_type": analysis_type,
                    "success": False,
                    "error": str(result)
                })
                results["summary"]["failed"] += 1
            else:
                results["results"].append({
                    "file_path": file_path,
                    "analysis_type": analysis_type,
                    "success": True,
                    "result": result
                })
                results["summary"]["successful"] += 1
    
    results["summary"]["total_duration"] = time.time() - start_time
    
    logger.info(f"Batch analysis completed",
               successful=results["summary"]["successful"],
               failed=results["summary"]["failed"],
               duration=results["summary"]["total_duration"])
    
    return create_success_response(results, "Batch analysis completed")


def main():
    """Initialize and run the enhanced code analysis server."""
    global start_time
    start_time = time.time()
    
    mcp = FastMCP(name=config.name)
    
    # Register analysis tools
    mcp.tool()(analyze_code_quality)
    mcp.tool()(analyze_code_structure) 
    mcp.tool()(analyze_code_metrics)
    mcp.tool()(analyze_security_issues)
    mcp.tool()(detect_code_patterns)
    
    # Register formatting tools
    mcp.tool()(format_code)
    mcp.tool()(fix_code_issues)
    mcp.tool()(optimize_imports)
    
    # Register server management tools
    mcp.tool()(get_server_status)
    mcp.tool()(clear_cache)
    mcp.tool()(get_cache_stats)
    mcp.tool()(batch_analyze_files)
    
    # Import and register remaining tools from legacy tools.py
    try:
        from .tools import (
            extract_code_elements, generate_code_summary, execute_code_safely,
            generate_test_cases, suggest_refactoring, validate_syntax,
            compare_code_files, get_code_dependencies
        )
        
        # Register remaining tools
        mcp.tool()(extract_code_elements)
        mcp.tool()(generate_code_summary)
        mcp.tool()(execute_code_safely)
        mcp.tool()(generate_test_cases)
        mcp.tool()(suggest_refactoring)
        mcp.tool()(validate_syntax)
        mcp.tool()(compare_code_files)
        mcp.tool()(get_code_dependencies)
        
        logger.info("All tools registered successfully", total_tools=16)
        
    except ImportError as e:
        logger.warning(f"Could not import legacy tools: {e}")
    
    # Log startup completion
    logger.info("Enhanced Code Analysis Server startup completed", 
               cache_backend=config.cache.backend,
               workers=config.tools.max_workers,
               log_level=config.logging.level)
    
    mcp.run(show_banner=config.show_banner)


if __name__ == "__main__":
    main()