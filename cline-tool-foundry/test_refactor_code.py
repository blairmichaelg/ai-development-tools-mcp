# Test file for semantic refactoring
import os
import sys
import unused_module_import  # This should be detected as unused

# Unused variable at module level
UNUSED_CONSTANT = "not used anywhere"

def duplicate_logic_1(a, b):
    """First function with duplicate logic."""
    result = a + b + 10
    print(f"Processing: {result}")
    return result

def duplicate_logic_2(x, y):
    """Second function with identical logic - should suggest extract method."""
    result = x + y + 10
    print(f"Processing: {result}")
    return result

def function_with_unused_vars(param1, param2, param3):
    """Function with unused parameters and variables."""
    unused_local_var = "never used"
    another_unused = 42
    
    # Only using param1
    return param1 * 2

class ExampleClass:
    """Class for testing code summary generation."""
    
    def __init__(self, value):
        self.value = value
        self.unused_attribute = "not used"
    
    def method_one(self, input_data):
        """Method with input and output."""
        processed = input_data * self.value
        return processed
    
    def unused_method(self):
        """Method that's never called."""
        return "unused"

def complex_function_for_summary(data: list, multiplier: int = 2) -> list:
    """Complex function for testing code summary generation."""
    results = []
    for item in data:
        processed = item * multiplier
        results.append(processed)
    return results

# Unused function
def dead_code_function():
    """This function is never called anywhere."""
    print("Dead code")
    return None