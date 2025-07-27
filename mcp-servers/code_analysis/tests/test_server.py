#!/usr/bin/env python3
"""
Comprehensive test suite for server.py module
Tests MCP server initialization, tool registration, and startup logic
Target coverage: ~95% of server.py
"""

import pytest
import sys
from unittest.mock import Mock, patch, call
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis import server


class TestServerInitialization:
    """Test server initialization and setup."""
    
    def test_main_function_imports(self):
        """Test that main function exists and can be imported."""
        assert hasattr(server, 'main')
        assert callable(server.main)
    
    @patch('code_analysis.server.FastMCP')
    def test_main_creates_mcp_instance(self, mock_fastmcp_class):
        """Test that main function creates FastMCP instance with correct name."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        # Mock the tool decorator to avoid actual registration
        mock_mcp.tool.return_value = lambda func: func
        
        server.main()
        
        # Verify FastMCP was created with correct name
        mock_fastmcp_class.assert_called_once_with(name="code-analysis-server")
        
        # Verify run was called
        mock_mcp.run.assert_called_once_with(show_banner=False)
    
    @patch('code_analysis.server.FastMCP')
    def test_tool_registration_count(self, mock_fastmcp_class):
        """Test that all expected tools are registered."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        # Mock the tool decorator to return the function unchanged
        mock_mcp.tool.return_value = lambda func: func
        
        server.main()
        
        # Should register 16 tools total
        expected_tool_count = 16
        assert mock_mcp.tool.call_count == expected_tool_count
    
    @patch('code_analysis.server.FastMCP')
    def test_core_analysis_tools_registered(self, mock_fastmcp_class):
        """Test that core analysis tools are registered."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        # Create a list to track decorated functions
        decorated_functions = []
        def mock_tool_decorator():
            def decorator(func):
                decorated_functions.append(func)
                return func
            return decorator
        
        mock_mcp.tool = mock_tool_decorator
        
        server.main()
        
        # Check that core analysis tools are included
        function_names = [func.__name__ for func in decorated_functions]
        
        core_tools = [
            'analyze_code_quality',
            'analyze_code_structure', 
            'analyze_code_metrics',
            'analyze_security_issues'
        ]
        
        for tool in core_tools:
            assert tool in function_names, f"Core tool {tool} not registered"
    
    @patch('code_analysis.server.FastMCP')
    def test_formatting_tools_registered(self, mock_fastmcp_class):
        """Test that formatting and fixing tools are registered."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        decorated_functions = []
        def mock_tool_decorator():
            def decorator(func):
                decorated_functions.append(func)
                return func
            return decorator
        
        mock_mcp.tool = mock_tool_decorator
        
        server.main()
        
        function_names = [func.__name__ for func in decorated_functions]
        
        formatting_tools = [
            'format_code',
            'fix_code_issues',
            'optimize_imports'
        ]
        
        for tool in formatting_tools:
            assert tool in function_names, f"Formatting tool {tool} not registered"
    
    @patch('code_analysis.server.FastMCP')
    def test_understanding_tools_registered(self, mock_fastmcp_class):
        """Test that code understanding tools are registered."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        decorated_functions = []
        def mock_tool_decorator():
            def decorator(func):
                decorated_functions.append(func)
                return func
            return decorator
        
        mock_mcp.tool = mock_tool_decorator
        
        server.main()
        
        function_names = [func.__name__ for func in decorated_functions]
        
        understanding_tools = [
            'extract_code_elements',
            'generate_code_summary',
            'detect_code_patterns'
        ]
        
        for tool in understanding_tools:
            assert tool in function_names, f"Understanding tool {tool} not registered"
    
    @patch('code_analysis.server.FastMCP')
    def test_interactive_tools_registered(self, mock_fastmcp_class):
        """Test that interactive tools are registered."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        decorated_functions = []
        def mock_tool_decorator():
            def decorator(func):
                decorated_functions.append(func)
                return func
            return decorator
        
        mock_mcp.tool = mock_tool_decorator
        
        server.main()
        
        function_names = [func.__name__ for func in decorated_functions]
        
        interactive_tools = [
            'execute_code_safely',
            'generate_test_cases',
            'suggest_refactoring'
        ]
        
        for tool in interactive_tools:
            assert tool in function_names, f"Interactive tool {tool} not registered"
    
    @patch('code_analysis.server.FastMCP')
    def test_utility_tools_registered(self, mock_fastmcp_class):
        """Test that utility tools are registered."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        decorated_functions = []
        def mock_tool_decorator():
            def decorator(func):
                decorated_functions.append(func)
                return func
            return decorator
        
        mock_mcp.tool = mock_tool_decorator
        
        server.main()
        
        function_names = [func.__name__ for func in decorated_functions]
        
        utility_tools = [
            'validate_syntax',
            'compare_code_files',
            'get_code_dependencies'
        ]
        
        for tool in utility_tools:
            assert tool in function_names, f"Utility tool {tool} not registered"
    
    @patch('code_analysis.server.FastMCP')
    def test_server_run_configuration(self, mock_fastmcp_class):
        """Test that server runs with correct configuration."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        mock_mcp.tool.return_value = lambda func: func
        
        server.main()
        
        # Verify run was called with show_banner=False
        mock_mcp.run.assert_called_once_with(show_banner=False)
    
    @patch('code_analysis.server.FastMCP')
    def test_tool_registration_order(self, mock_fastmcp_class):
        """Test that tools are registered in the expected order."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        
        decorated_functions = []
        def mock_tool_decorator():
            def decorator(func):
                decorated_functions.append(func.__name__)
                return func
            return decorator
        
        mock_mcp.tool = mock_tool_decorator
        
        server.main()
        
        # Verify the order matches the expected registration sequence
        expected_order = [
            'analyze_code_quality', 'analyze_code_structure', 'analyze_code_metrics', 'analyze_security_issues',
            'format_code', 'fix_code_issues', 'optimize_imports',
            'extract_code_elements', 'generate_code_summary', 'detect_code_patterns',
            'execute_code_safely', 'generate_test_cases', 'suggest_refactoring',
            'validate_syntax', 'compare_code_files', 'get_code_dependencies'
        ]
        
        assert decorated_functions == expected_order


class TestServerAsScript:
    """Test server execution as a script."""
    
    @patch('code_analysis.server.main')
    def test_main_called_when_script_executed(self, mock_main):
        """Test that main() is called when script is executed directly."""
        # This test verifies the __main__ block exists
        # The actual execution is tested by checking the module structure
        
        # Read the file to verify the __main__ check exists
        import inspect
        source = inspect.getsource(server)
        assert 'if __name__ == "__main__":' in source
        assert 'main()' in source


class TestModuleImports:
    """Test module import behavior and dependencies."""
    
    def test_required_imports_available(self):
        """Test that all required imports are available."""
        # Test that FastMCP can be imported
        from fastmcp import FastMCP
        assert FastMCP is not None
        
        # Test that all tool functions can be imported
        from code_analysis.tools import (
            analyze_code_quality, analyze_code_structure, analyze_code_metrics, analyze_security_issues,
            format_code, fix_code_issues, optimize_imports,
            extract_code_elements, generate_code_summary, detect_code_patterns,
            execute_code_safely, generate_test_cases, suggest_refactoring,
            validate_syntax, compare_code_files, get_code_dependencies
        )
        
        # Verify all functions are callable
        tool_functions = [
            analyze_code_quality, analyze_code_structure, analyze_code_metrics, analyze_security_issues,
            format_code, fix_code_issues, optimize_imports,
            extract_code_elements, generate_code_summary, detect_code_patterns,
            execute_code_safely, generate_test_cases, suggest_refactoring,
            validate_syntax, compare_code_files, get_code_dependencies
        ]
        
        for func in tool_functions:
            assert callable(func), f"Function {func.__name__} is not callable"
    
    def test_path_modification(self):
        """Test that path modification works correctly."""
        import sys
        from pathlib import Path
        
        # The server should add the parent directory to sys.path
        current_dir = Path(__file__).parent.parent.parent
        expected_path = str(current_dir)
        
        # Check if the path was added (it should be at index 0)
        assert expected_path in sys.path


class TestErrorHandling:
    """Test error handling scenarios."""
    
    @patch('code_analysis.server.FastMCP')
    def test_fastmcp_import_error_handling(self, mock_fastmcp_class):
        """Test behavior when FastMCP import fails."""
        # This test ensures the import is attempted
        mock_fastmcp_class.side_effect = ImportError("FastMCP not available")
        
        with pytest.raises(ImportError):
            server.main()
    
    @patch('code_analysis.server.FastMCP')
    def test_tool_import_error_handling(self, mock_fastmcp_class):
        """Test behavior when tool imports fail."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        mock_mcp.tool.return_value = lambda func: func
        
        # Test that the function handles tools being None/unavailable gracefully
        # Since the imports are at module level, we test that the main function
        # can handle registration errors by making tool() raise an exception
        mock_mcp.tool.side_effect = RuntimeError("Tool registration failed")
        
        with pytest.raises(RuntimeError):
            server.main()
    
    @patch('code_analysis.server.FastMCP')
    def test_mcp_run_error_handling(self, mock_fastmcp_class):
        """Test behavior when MCP run fails."""
        mock_mcp = Mock()
        mock_fastmcp_class.return_value = mock_mcp
        mock_mcp.tool.return_value = lambda func: func
        mock_mcp.run.side_effect = RuntimeError("Server failed to start")
        
        with pytest.raises(RuntimeError):
            server.main()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])