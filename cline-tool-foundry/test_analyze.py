import os
import sys
import unused_import
import json  # This will be used


def bad_function(a, b, c):
    # Poor formatting and unused variables
    unused_var = 42
    x = a + b
    print(f"Result: {x}")
    return x  # Missing c parameter usage


def good_function(data):
    """Well documented function."""
    return json.dumps(data)


# Long line that violates PEP8
very_long_line_that_exceeds_the_standard_88_character_limit_and_should_be_flagged_by_flake8_linter = (
    "test"
)
