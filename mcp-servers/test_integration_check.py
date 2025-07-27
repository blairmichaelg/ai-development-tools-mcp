#!/usr/bin/env python3
"""
Integration test for the new test runner server
"""

def test_simple_addition():
    """Simple test to verify basic functionality."""
    assert 2 + 2 == 4

def test_string_operations():
    """Test string operations."""
    assert "hello".upper() == "HELLO"
    assert len("test") == 4

def test_list_operations():
    """Test list operations."""
    my_list = [1, 2, 3]
    assert len(my_list) == 3
    assert 2 in my_list

if __name__ == "__main__":
    import pytest
    pytest.main([__file__])