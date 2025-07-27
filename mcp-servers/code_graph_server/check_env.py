import sys
import os

print(f"Python executable: {sys.executable}")
print(f"sys.path: {sys.path}")

try:
    import fastmcp
    print(f"fastmcp version: {fastmcp.__version__}")
    print(f"fastmcp location: {fastmcp.__file__}")
except ImportError:
    print("Error: fastmcp not found in this environment.")
except Exception as e:
    print(f"An unexpected error occurred: {e}")
