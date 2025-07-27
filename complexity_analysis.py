#!/usr/bin/env python3

import ast
import sys
from pathlib import Path

class ComplexityAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.functions = []
        self.current_function = None
        self.complexity = 0
        self.class_name = None
    
    def visit_ClassDef(self, node):
        old_class = self.class_name
        self.class_name = node.name
        self.generic_visit(node)
        self.class_name = old_class
    
    def visit_FunctionDef(self, node):
        old_function = self.current_function
        old_complexity = self.complexity
        
        func_name = f"{self.class_name}.{node.name}" if self.class_name else node.name
        self.current_function = func_name
        self.complexity = 1  # Base complexity
        
        self.generic_visit(node)
        
        self.functions.append({
            'name': func_name,
            'line': node.lineno,
            'complexity': self.complexity,
            'args': len(node.args.args),
            'lines': self._count_lines(node)
        })
        
        self.current_function = old_function
        self.complexity = old_complexity
    
    def _count_lines(self, node):
        if hasattr(node, 'end_lineno') and node.end_lineno:
            return node.end_lineno - node.lineno + 1
        return 1
    
    def visit_If(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_For(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_While(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_Try(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_With(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_ExceptHandler(self, node):
        self.complexity += 1
        self.generic_visit(node)

def analyze_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    tree = ast.parse(content)
    analyzer = ComplexityAnalyzer()
    analyzer.visit(tree)
    
    return analyzer.functions

def main():
    file_path = Path('C:/Users/Michael/projects/mcp-servers/memory_graph_server/main.py')
    functions = analyze_file(file_path)
    
    print('MEMORY GRAPH SERVER - COMPLEXITY ANALYSIS')
    print('=========================================')
    print(f'Total functions analyzed: {len(functions)}')
    print()
    
    # High complexity functions (>10)
    high_complexity = [f for f in functions if f['complexity'] > 10]
    if high_complexity:
        print('HIGH COMPLEXITY FUNCTIONS (>10):')
        print('-' * 50)
        for func in sorted(high_complexity, key=lambda x: x['complexity'], reverse=True):
            print(f'{func["name"]:35} | Line {func["line"]:3} | Complexity: {func["complexity"]:2} | Lines: {func["lines"]:3}')
        print()
    
    # Medium complexity functions (6-10)
    medium_complexity = [f for f in functions if 6 <= f['complexity'] <= 10]
    if medium_complexity:
        print('MEDIUM COMPLEXITY FUNCTIONS (6-10):')
        print('-' * 50)
        for func in sorted(medium_complexity, key=lambda x: x['complexity'], reverse=True):
            print(f'{func["name"]:35} | Line {func["line"]:3} | Complexity: {func["complexity"]:2} | Lines: {func["lines"]:3}')
        print()
    
    # Large functions (>50 lines)
    large_functions = [f for f in functions if f['lines'] > 50]
    if large_functions:
        print('LARGE FUNCTIONS (>50 lines):')
        print('-' * 50)
        for func in sorted(large_functions, key=lambda x: x['lines'], reverse=True):
            print(f'{func["name"]:35} | Line {func["line"]:3} | Lines: {func["lines"]:3} | Complexity: {func["complexity"]:2}')
        print()
    
    # Summary statistics
    complexities = [f['complexity'] for f in functions]
    lines = [f['lines'] for f in functions]
    
    print('SUMMARY STATISTICS:')
    print('-' * 50)
    print(f'Average complexity: {sum(complexities)/len(complexities):.2f}')
    print(f'Max complexity: {max(complexities)}')
    print(f'Average function length: {sum(lines)/len(lines):.2f} lines')
    print(f'Max function length: {max(lines)} lines')
    print(f'Functions with complexity > 10: {len(high_complexity)}')
    print(f'Functions with > 50 lines: {len(large_functions)}')

if __name__ == '__main__':
    main()