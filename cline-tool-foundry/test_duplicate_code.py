# Test file with actual duplicate code for refactoring detection

def calculate_area_rectangle(length, width):
    """Calculate area of rectangle."""
    area = length * width
    print(f"Area calculated: {area}")
    return area

def calculate_area_square(side):
    """Calculate area of square - has duplicate logic."""
    area = side * side  
    print(f"Area calculated: {area}")
    return area

def process_user_data_v1(user_dict):
    """Process user data version 1."""
    if not user_dict:
        return None
    name = user_dict.get('name', 'Unknown')
    age = user_dict.get('age', 0)
    result = f"{name} is {age} years old"
    return result

def process_user_data_v2(person_dict):
    """Process user data version 2 - identical logic."""
    if not person_dict:
        return None
    name = person_dict.get('name', 'Unknown')
    age = person_dict.get('age', 0)
    result = f"{name} is {age} years old"
    return result