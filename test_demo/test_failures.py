"""
Demo tests with various types of failures for testing the AI analysis.
"""

import pytest


def test_assertion_failure():
    """This test will fail with an assertion error."""
    result = 2 + 2
    assert result == 5, "Math is broken!"


def test_import_failure():
    """This test will fail with an import error."""
    import nonexistent_module
    assert True


def test_type_error():
    """This test will fail with a type error."""
    result = "hello" + 42
    assert result == "hello42"


def test_attribute_error():
    """This test will fail with an attribute error."""
    my_string = "hello"
    length = my_string.length()  # Should be len(my_string)
    assert length == 5


def test_passing():
    """This test should pass."""
    assert 1 + 1 == 2


def test_zero_division():
    """This test will fail with a division error."""
    result = 10 / 0
    assert result == float('inf')