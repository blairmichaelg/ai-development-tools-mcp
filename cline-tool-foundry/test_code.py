# Test file for code analysis
def hello_world():
    print("Hello, World!")
    x=1+2   # Poor formatting
    return x

# Function with issues
def bad_function(a,b,c):
    unused_var = 42
    print(f"Sum: {a+b}")
    return a+b  # Missing c parameter usage