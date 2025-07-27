#!/usr/bin/env python3
"""
Comprehensive test suite for StructureAnalyzer
Tests AST-based code structure analysis with detailed coverage
Target coverage: ~95% of structure_analyzer.py (81 statements)
"""

import pytest
import json
import ast
from unittest.mock import Mock, patch, mock_open
from pathlib import Path

# Import test target
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from code_analysis.analyzers.structure_analyzer import StructureAnalyzer


class TestStructureAnalyzerInitialization:
    """Test StructureAnalyzer initialization."""
    
    @patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__')
    def test_init(self, mock_base_init):
        """Test StructureAnalyzer initialization."""
        mock_base_init.return_value = None
        analyzer = StructureAnalyzer()
        
        # Verify BaseAnalyzer was initialized (StructureAnalyzer doesn't override __init__)
        mock_base_init.assert_called_once()


class TestAnalyzeStructure:
    """Test the main analyze_structure method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
            
            # Mock required attributes
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
    
    def test_analyze_structure_simple_code(self):
        """Test analyze_structure with simple Python code."""
        simple_code = '''
def hello_world():
    """A simple function."""
    return "Hello, World!"

class TestClass:
    """A test class."""
    def method1(self, arg1):
        return arg1 * 2

import os
from sys import path
x = 42
'''
        self.analyzer._read_file_safely.return_value = simple_code
        
        result = self.analyzer.analyze_structure('/test/file.py')
        
        # Verify file validation was called
        self.analyzer.validate_file_path.assert_called_once_with('/test/file.py')
        
        # Parse result and verify structure
        structure = json.loads(result)
        
        assert structure['file'] == '/test/file.py'
        assert 'classes' in structure
        assert 'functions' in structure
        assert 'imports' in structure
        assert 'variables' in structure
        assert 'complexity' in structure
        
        # Verify classes
        assert len(structure['classes']) == 1
        test_class = structure['classes'][0]
        assert test_class['name'] == 'TestClass'
        assert test_class['docstring'] == 'A test class.'
        assert len(test_class['methods']) == 1
        
        # Verify functions (top-level only)
        assert len(structure['functions']) == 1
        hello_func = structure['functions'][0]
        assert hello_func['name'] == 'hello_world'
        assert hello_func['docstring'] == 'A simple function.'
        assert hello_func['returns_value'] is True
        
        # Verify imports
        assert len(structure['imports']) == 2
        
        # Verify variables
        assert len(structure['variables']) == 1
        assert structure['variables'][0]['name'] == 'x'
    
    def test_analyze_structure_complex_code(self):
        """Test analyze_structure with complex Python code."""
        complex_code = '''
import json
from typing import Dict, List, Optional

class ComplexClass:
    def __init__(self, name: str):
        self.name = name
        self.data = []
    
    def process_data(self, items: List[int]) -> Dict[str, int]:
        """Process data with conditional logic."""
        result = {}
        for item in items:
            if item > 0:
                if item % 2 == 0:
                    result['even'] = result.get('even', 0) + 1
                else:
                    result['odd'] = result.get('odd', 0) + 1
            elif item < 0:
                result['negative'] = result.get('negative', 0) + 1
        return result

def utility_function(a, b, c=None):
    """A utility function with multiple parameters."""
    if a and b:
        return a + b
    return None

y = [1, 2, 3]
z = {"key": "value"}
'''
        self.analyzer._read_file_safely.return_value = complex_code
        
        result = self.analyzer.analyze_structure('/test/complex.py')
        structure = json.loads(result)
        
        # Verify complex class structure
        assert len(structure['classes']) == 1
        complex_class = structure['classes'][0]
        assert complex_class['name'] == 'ComplexClass'
        assert len(complex_class['methods']) == 2  # __init__ and process_data
        
        # Check method details
        method_names = [m['name'] for m in complex_class['methods']]
        assert '__init__' in method_names
        assert 'process_data' in method_names
        
        # Verify complexity calculation
        complexity = structure['complexity']
        assert complexity['total_complexity'] > 1  # Should have some complexity
        assert len(complexity['functions']) >= 2  # Class methods + function
    
    def test_analyze_structure_empty_code(self):
        """Test analyze_structure with empty code."""
        self.analyzer._read_file_safely.return_value = ""
        
        result = self.analyzer.analyze_structure('/test/empty.py')
        structure = json.loads(result)
        
        assert structure['classes'] == []
        assert structure['functions'] == []
        assert structure['imports'] == []
        assert structure['variables'] == []
        assert structure['complexity']['total_complexity'] == 0
    
    def test_analyze_structure_syntax_error(self):
        """Test analyze_structure with syntax error in code."""
        invalid_code = "def invalid_function(\n    pass"  # Missing closing parenthesis
        self.analyzer._read_file_safely.return_value = invalid_code
        
        result = self.analyzer.analyze_structure('/test/invalid.py')
        error_result = json.loads(result)
        
        assert 'error' in error_result
        assert 'Structure analysis failed' in error_result['error']
    
    def test_analyze_structure_file_read_error(self):
        """Test analyze_structure when file reading fails."""
        self.analyzer._read_file_safely.side_effect = Exception("File read failed")
        
        result = self.analyzer.analyze_structure('/test/nonexistent.py')
        error_result = json.loads(result)
        
        assert 'error' in error_result
        assert 'Structure analysis failed' in error_result['error']


class TestExtractClasses:
    """Test _extract_classes method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_extract_classes_single_class(self):
        """Test extracting a single class."""
        code = '''
class TestClass:
    """A test class with docstring."""
    def method1(self):
        pass
    
    def method2(self, arg):
        return arg
'''
        tree = ast.parse(code)
        classes = self.analyzer._extract_classes(tree)
        
        assert len(classes) == 1
        test_class = classes[0]
        assert test_class['name'] == 'TestClass'
        assert test_class['docstring'] == 'A test class with docstring.'
        assert len(test_class['methods']) == 2
    
    def test_extract_classes_multiple_classes(self):
        """Test extracting multiple classes."""
        code = '''
class FirstClass:
    pass

class SecondClass:
    def method(self):
        pass
'''
        tree = ast.parse(code)
        classes = self.analyzer._extract_classes(tree)
        
        assert len(classes) == 2
        assert classes[0]['name'] == 'FirstClass'
        assert classes[1]['name'] == 'SecondClass'
        assert len(classes[0]['methods']) == 0
        assert len(classes[1]['methods']) == 1
    
    def test_extract_classes_no_classes(self):
        """Test extracting from code with no classes."""
        code = "x = 1\ndef function():\n    pass"
        tree = ast.parse(code)
        classes = self.analyzer._extract_classes(tree)
        
        assert classes == []


class TestExtractClassMethods:
    """Test _extract_class_methods method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_extract_class_methods_with_args(self):
        """Test extracting methods with various argument patterns."""
        code = '''
class TestClass:
    def method1(self):
        """Method with no args."""
        pass
    
    def method2(self, arg1, arg2):
        """Method with positional args."""
        return arg1 + arg2
    
    def method3(self, arg1, arg2=None):
        """Method with default args."""
        pass
'''
        tree = ast.parse(code)
        class_node = tree.body[0]  # Get the class node
        methods = self.analyzer._extract_class_methods(class_node)
        
        assert len(methods) == 3
        
        # Check method1
        method1 = methods[0]
        assert method1['name'] == 'method1'
        assert method1['args'] == ['self']
        assert method1['docstring'] == 'Method with no args.'
        
        # Check method2
        method2 = methods[1]
        assert method2['name'] == 'method2'
        assert method2['args'] == ['self', 'arg1', 'arg2']
        assert method2['docstring'] == 'Method with positional args.'
        
        # Check method3
        method3 = methods[2]
        assert method3['name'] == 'method3'
        assert method3['args'] == ['self', 'arg1', 'arg2']
    
    def test_extract_class_methods_no_methods(self):
        """Test extracting from class with no methods."""
        code = '''
class EmptyClass:
    """Class with no methods."""
    x = 1  # Class variable
'''
        tree = ast.parse(code)
        class_node = tree.body[0]
        methods = self.analyzer._extract_class_methods(class_node)
        
        assert methods == []


class TestExtractFunctions:
    """Test _extract_functions method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_extract_functions_top_level(self):
        """Test extracting top-level functions."""
        code = '''
def func1():
    """Function 1."""
    return True

def func2(arg1, arg2):
    """Function 2."""
    pass

class TestClass:
    def method(self):
        return False
'''
        tree = ast.parse(code)
        functions = self.analyzer._extract_functions(tree)
        
        # Should only get top-level functions, not class methods
        assert len(functions) == 2
        assert functions[0]['name'] == 'func1'
        assert functions[1]['name'] == 'func2'
        
        # Check function details
        assert functions[0]['returns_value'] is True
        assert functions[1]['returns_value'] is False
        assert functions[1]['args'] == ['arg1', 'arg2']
    
    def test_extract_functions_no_functions(self):
        """Test extracting from code with no top-level functions."""
        code = '''
class TestClass:
    def method(self):
        pass

x = 1
'''
        tree = ast.parse(code)
        functions = self.analyzer._extract_functions(tree)
        
        assert functions == []


class TestExtractImports:
    """Test _extract_imports method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_extract_imports_various_types(self):
        """Test extracting various import types."""
        code = '''
import os
import sys as system
from typing import Dict, List
from collections import defaultdict as dd
'''
        tree = ast.parse(code)
        imports = self.analyzer._extract_imports(tree)
        
        assert len(imports) == 5  # Each imported name counts separately
        
        # Check regular import
        os_import = [i for i in imports if i['module'] == 'os'][0]
        assert os_import['type'] == 'import'
        assert os_import['alias'] is None
        
        # Check aliased import
        sys_import = [i for i in imports if i['module'] == 'sys'][0]
        assert sys_import['type'] == 'import'
        assert sys_import['alias'] == 'system'
        
        # Check from imports
        dict_import = [i for i in imports if i.get('name') == 'Dict'][0]
        assert dict_import['type'] == 'from_import'
        assert dict_import['module'] == 'typing'
        
        dd_import = [i for i in imports if i.get('name') == 'defaultdict'][0]
        assert dd_import['alias'] == 'dd'
    
    def test_extract_imports_no_imports(self):
        """Test extracting from code with no imports."""
        code = "x = 1\ndef func():\n    pass"
        tree = ast.parse(code)
        imports = self.analyzer._extract_imports(tree)
        
        assert imports == []


class TestExtractVariables:
    """Test _extract_variables method."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_extract_variables_various_types(self):
        """Test extracting variables of various types."""
        code = '''
x = 42
y = "string"
z = [1, 2, 3]
data = {"key": "value"}
'''
        tree = ast.parse(code)
        variables = self.analyzer._extract_variables(tree)
        
        assert len(variables) == 4
        
        # Check variable types
        var_names = [v['name'] for v in variables]
        assert 'x' in var_names
        assert 'y' in var_names
        assert 'z' in var_names
        assert 'data' in var_names
        
        # Check value types
        x_var = [v for v in variables if v['name'] == 'x'][0]
        assert x_var['type'] == 'Constant'  # Or 'Num' in older Python versions
    
    def test_extract_variables_no_variables(self):
        """Test extracting from code with no simple assignments."""
        code = '''
def func():
    pass

class TestClass:
    pass
'''
        tree = ast.parse(code)
        variables = self.analyzer._extract_variables(tree)
        
        assert variables == []


class TestCalculateComplexity:
    """Test complexity calculation methods."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_calculate_complexity_simple(self):
        """Test complexity calculation for simple code."""
        code = '''
def simple_func():
    return True

class SimpleClass:
    def method(self):
        pass
'''
        tree = ast.parse(code)
        complexity = self.analyzer._calculate_complexity(tree)
        
        assert complexity['total_complexity'] >= 2  # At least 1 for func + 1 for method + 1 for class
        assert len(complexity['functions']) >= 2
        
        # Each should have complexity >= 1 (base complexity)
        for func_complex in complexity['functions']:
            assert func_complex['complexity'] >= 1
    
    def test_calculate_complexity_with_conditionals(self):
        """Test complexity calculation with conditional logic."""
        code = '''
def complex_func(x):
    if x > 0:
        if x % 2 == 0:
            return "positive even"
        else:
            return "positive odd"
    elif x < 0:
        return "negative"
    else:
        return "zero"
'''
        tree = ast.parse(code)
        complexity = self.analyzer._calculate_complexity(tree)
        
        assert len(complexity['functions']) == 1
        func_complex = complexity['functions'][0]
        assert func_complex['name'] == 'complex_func'
        assert func_complex['complexity'] > 1  # Should be higher due to conditionals
    
    def test_calculate_cyclomatic_complexity_loops(self):
        """Test cyclomatic complexity calculation with loops."""
        code = '''
def loop_func():
    for i in range(10):
        if i % 2 == 0:
            continue
    
    while True:
        break
'''
        tree = ast.parse(code)
        func_node = tree.body[0]
        complexity = self.analyzer._calculate_cyclomatic_complexity(func_node)
        
        # Base(1) + for(1) + if(1) + while(1) = 4
        assert complexity >= 4
    
    def test_calculate_cyclomatic_complexity_boolean_ops(self):
        """Test cyclomatic complexity with boolean operations."""
        code = '''
def bool_func(a, b, c):
    if a and b or c:
        return True
    return False
'''
        tree = ast.parse(code)
        func_node = tree.body[0]
        complexity = self.analyzer._calculate_cyclomatic_complexity(func_node)
        
        # Should account for boolean operators
        assert complexity > 1


class TestUtilityMethods:
    """Test utility methods."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
    
    def test_is_method_true(self):
        """Test _is_method returns True for class methods."""
        code = '''
class TestClass:
    def method(self):
        pass
'''
        tree = ast.parse(code)
        class_node = tree.body[0]
        method_node = class_node.body[0]
        
        is_method = self.analyzer._is_method(method_node, tree)
        assert is_method is True
    
    def test_is_method_false(self):
        """Test _is_method returns False for top-level functions."""
        code = '''
def function():
    pass

class TestClass:
    def method(self):
        pass
'''
        tree = ast.parse(code)
        function_node = tree.body[0]  # Top-level function
        
        is_method = self.analyzer._is_method(function_node, tree)
        assert is_method is False
    
    def test_has_return_value_true(self):
        """Test _has_return_value returns True for functions with return values."""
        code = '''
def func_with_return():
    return 42
'''
        tree = ast.parse(code)
        func_node = tree.body[0]
        
        has_return = self.analyzer._has_return_value(func_node)
        assert has_return is True
    
    def test_has_return_value_false_no_return(self):
        """Test _has_return_value returns False for functions without return."""
        code = '''
def func_no_return():
    pass
'''
        tree = ast.parse(code)
        func_node = tree.body[0]
        
        has_return = self.analyzer._has_return_value(func_node)
        assert has_return is False
    
    def test_has_return_value_false_empty_return(self):
        """Test _has_return_value returns False for empty return statements."""
        code = '''
def func_empty_return():
    return
'''
        tree = ast.parse(code)
        func_node = tree.body[0]
        
        has_return = self.analyzer._has_return_value(func_node)
        assert has_return is False


class TestIntegration:
    """Test integration scenarios."""
    
    def setup_method(self):
        """Setup method for each test."""
        with patch('code_analysis.analyzers.structure_analyzer.BaseAnalyzer.__init__', return_value=None):
            self.analyzer = StructureAnalyzer()
            self.analyzer.validate_file_path = Mock()
            self.analyzer._read_file_safely = Mock()
    
    def test_full_structure_analysis_integration(self):
        """Test full structure analysis with realistic code."""
        realistic_code = '''
#!/usr/bin/env python3
"""
A realistic Python module for testing.
"""

import os
import sys
from typing import Dict, List, Optional
from collections import defaultdict

# Module-level constants
DEFAULT_CONFIG = {"debug": False, "max_retries": 3}
VERSION = "1.0.0"

class DataProcessor:
    """A class for processing data."""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize the processor."""
        self.config = config or DEFAULT_CONFIG
        self.data = []
        self.results = defaultdict(int)
    
    def process_items(self, items: List[int]) -> Dict[str, int]:
        """Process a list of items with complex logic."""
        for item in items:
            if item > 0:
                if item % 2 == 0:
                    self.results['even'] += 1
                else:
                    self.results['odd'] += 1
            elif item < 0:
                self.results['negative'] += 1
            else:
                self.results['zero'] += 1
        
        return dict(self.results)
    
    def reset(self):
        """Reset the processor state."""
        self.results.clear()
        self.data = []

def utility_function(data: List, threshold: int = 10) -> bool:
    """A utility function with conditional logic."""
    if not data:
        return False
    
    count = 0
    for item in data:
        if item > threshold:
            count += 1
    
    return count > len(data) // 2

def main():
    """Main function."""
    processor = DataProcessor()
    data = [1, -2, 3, 4, 0, -5]
    results = processor.process_items(data)
    print(f"Results: {results}")

if __name__ == "__main__":
    main()
'''
        self.analyzer._read_file_safely.return_value = realistic_code
        
        result = self.analyzer.analyze_structure('/test/realistic.py')
        structure = json.loads(result)
        
        # Verify comprehensive structure analysis
        assert structure['file'] == '/test/realistic.py'
        
        # Check classes
        assert len(structure['classes']) == 1
        processor_class = structure['classes'][0]
        assert processor_class['name'] == 'DataProcessor'
        assert len(processor_class['methods']) == 3  # __init__, process_items, reset
        
        # Check functions (should exclude class methods)
        assert len(structure['functions']) == 2  # utility_function, main
        func_names = [f['name'] for f in structure['functions']]
        assert 'utility_function' in func_names
        assert 'main' in func_names
        
        # Check imports (each imported name counts separately)
        assert len(structure['imports']) >= 4  # os, sys, typing imports (Dict, List, Optional), collections
        
        # Check variables
        assert len(structure['variables']) >= 2  # DEFAULT_CONFIG, VERSION
        var_names = [v['name'] for v in structure['variables']]
        assert 'DEFAULT_CONFIG' in var_names
        assert 'VERSION' in var_names
        
        # Check complexity
        complexity = structure['complexity']
        assert complexity['total_complexity'] > 5  # Should have reasonable complexity
        assert len(complexity['functions']) >= 3  # Class methods + functions


if __name__ == "__main__":
    pytest.main([__file__, "-v"])