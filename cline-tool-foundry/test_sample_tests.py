#!/usr/bin/env python3
"""Test file for test_sample_module.py to test the test runner server."""

import pytest
from test_sample_module import add_numbers, multiply_numbers, divide_numbers, Calculator

class TestBasicFunctions:
    """Test the basic mathematical functions."""
    
    def test_add_numbers_positive(self):
        """Test adding positive numbers."""
        assert add_numbers(2, 3) == 5
        assert add_numbers(10, 15) == 25
    
    def test_add_numbers_negative(self):
        """Test adding negative numbers."""
        assert add_numbers(-2, -3) == -5
        assert add_numbers(-10, 15) == 5
    
    def test_multiply_numbers(self):
        """Test multiplication."""
        assert multiply_numbers(3, 4) == 12
        assert multiply_numbers(-2, 5) == -10
        assert multiply_numbers(0, 100) == 0
    
    def test_divide_numbers(self):
        """Test division."""
        assert divide_numbers(10, 2) == 5.0
        assert divide_numbers(7, 2) == 3.5
    
    def test_divide_by_zero(self):
        """Test division by zero raises exception."""
        with pytest.raises(ValueError, match="Cannot divide by zero"):
            divide_numbers(10, 0)

class TestCalculator:
    """Test the Calculator class."""
    
    def test_calculator_add(self):
        """Test calculator addition."""
        calc = Calculator()
        result = calc.calculate(5, 3, "add")
        assert result == 8
        assert "5 add 3 = 8" in calc.get_history()
    
    def test_calculator_multiply(self):
        """Test calculator multiplication."""
        calc = Calculator()
        result = calc.calculate(4, 6, "multiply")
        assert result == 24
        assert "4 multiply 6 = 24" in calc.get_history()
    
    def test_calculator_divide(self):
        """Test calculator division."""
        calc = Calculator()
        result = calc.calculate(15, 3, "divide")
        assert result == 5.0
        assert "15 divide 3 = 5.0" in calc.get_history()
    
    def test_calculator_unknown_operation(self):
        """Test calculator with unknown operation."""
        calc = Calculator()
        with pytest.raises(ValueError, match="Unknown operation: subtract"):
            calc.calculate(10, 5, "subtract")
    
    def test_calculator_history(self):
        """Test calculator history tracking."""
        calc = Calculator()
        calc.calculate(2, 3, "add")
        calc.calculate(4, 5, "multiply")
        
        history = calc.get_history()
        assert len(history) == 2
        assert "2 add 3 = 5" in history
        assert "4 multiply 5 = 20" in history

class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_large_numbers(self):
        """Test with large numbers."""
        result = add_numbers(999999, 1)
        assert result == 1000000
    
    def test_zero_operations(self):
        """Test operations with zero."""
        assert add_numbers(0, 0) == 0
        assert multiply_numbers(0, 100) == 0
        assert divide_numbers(0, 5) == 0.0
        
    def test_floating_point_precision(self):
        """Test floating point operations."""
        # This test might fail due to floating point precision
        result = divide_numbers(1, 3)
        assert abs(result - 0.3333333333333333) < 1e-15

# One test that will deliberately fail for testing purposes
def test_deliberate_failure():
    """This test will fail to demonstrate error reporting."""
    assert 1 == 2, "This is a deliberate test failure"