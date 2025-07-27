#!/usr/bin/env python3

import ast
import re
from pathlib import Path
from collections import defaultdict, Counter
from typing import Dict, List, Set, Any

class ArchitectureAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.classes = {}
        self.methods = {}
        self.imports = []
        self.global_vars = []
        self.decorators = []
        self.error_handling = []
        self.async_patterns = []
        self.type_hints = 0
        self.total_functions = 0
        self.current_class = None
        
    def visit_Import(self, node):
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node):
        module = node.module or ''
        for alias in node.names:
            self.imports.append(f"{module}.{alias.name}")
        self.generic_visit(node)
    
    def visit_ClassDef(self, node):
        old_class = self.current_class
        self.current_class = node.name
        
        self.classes[node.name] = {
            'line': node.lineno,
            'methods': [],
            'bases': [base.id if hasattr(base, 'id') else str(base) for base in node.bases],
            'decorators': [d.id if hasattr(d, 'id') else str(d) for d in node.decorator_list]
        }
        
        self.generic_visit(node)
        self.current_class = old_class
    
    def visit_FunctionDef(self, node):
        self.total_functions += 1
        
        # Check for type hints
        if node.returns or any(arg.annotation for arg in node.args.args):
            self.type_hints += 1
        
        # Check for decorators
        for decorator in node.decorator_list:
            self.decorators.append(decorator.id if hasattr(decorator, 'id') else str(decorator))
        
        # Check for async patterns
        if any(isinstance(child, ast.Await) for child in ast.walk(node)):
            self.async_patterns.append(node.name)
        
        # Store method info
        method_info = {
            'name': node.name,
            'line': node.lineno,
            'args': len(node.args.args),
            'decorators': [d.id if hasattr(d, 'id') else str(d) for d in node.decorator_list],
            'class': self.current_class
        }
        
        if self.current_class:
            self.classes[self.current_class]['methods'].append(method_info)
        
        self.methods[node.name] = method_info
        self.generic_visit(node)
    
    def visit_Try(self, node):
        self.error_handling.append({
            'line': node.lineno,
            'handlers': len(node.handlers),
            'has_finally': bool(node.finalbody),
            'has_else': bool(node.orelse)
        })
        self.generic_visit(node)
    
    def visit_Global(self, node):
        self.global_vars.extend(node.names)
        self.generic_visit(node)

def analyze_architecture(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    tree = ast.parse(content)
    analyzer = ArchitectureAnalyzer()
    analyzer.visit(tree)
    
    return analyzer, content

def analyze_code_patterns(content):
    patterns = {
        'threading_usage': len(re.findall(r'threading\.|Thread\(', content)),
        'async_usage': len(re.findall(r'async def|await ', content)),
        'logging_calls': len(re.findall(r'logging\.\w+\(', content)),
        'json_operations': len(re.findall(r'json\.(load|dump|loads|dumps)', content)),
        'file_operations': len(re.findall(r'open\(|\.read\(\)|\.write\(\)', content)),
        'exception_catches': len(re.findall(r'except \w+:', content)),
        'dict_comprehensions': len(re.findall(r'\{[^}]*for [^}]*\}', content)),
        'list_comprehensions': len(re.findall(r'\[[^\]]*for [^\]]*\]', content)),
        'lambda_functions': len(re.findall(r'lambda ', content)),
        'f_strings': len(re.findall(r'f["\']', content)),
    }
    return patterns

def main():
    file_path = Path('C:/Users/Michael/projects/mcp-servers/memory_graph_server/main.py')
    analyzer, content = analyze_architecture(file_path)
    patterns = analyze_code_patterns(content)
    
    print('MEMORY GRAPH SERVER - ARCHITECTURE ANALYSIS')
    print('===========================================')
    print()
    
    # Class structure
    print('CLASS STRUCTURE:')
    print('-' * 40)
    for class_name, info in analyzer.classes.items():
        print(f'Class: {class_name}')
        print(f'  Line: {info["line"]}')
        print(f'  Methods: {len(info["methods"])}')
        print(f'  Base classes: {info["bases"]}')
        if info['decorators']:
            print(f'  Decorators: {info["decorators"]}')
        print()
    
    # Type hint coverage
    type_hint_coverage = (analyzer.type_hints / analyzer.total_functions * 100) if analyzer.total_functions > 0 else 0
    print(f'TYPE HINT COVERAGE: {type_hint_coverage:.1f}% ({analyzer.type_hints}/{analyzer.total_functions} functions)')
    print()
    
    # Import analysis
    print('DEPENDENCY ANALYSIS:')
    print('-' * 40)
    import_categories = defaultdict(list)
    for imp in analyzer.imports:
        if imp.startswith('typing'):
            import_categories['typing'].append(imp)
        elif imp in ['json', 'os', 'sys', 'time', 'pathlib', 'datetime', 'hashlib']:
            import_categories['stdlib'].append(imp)
        elif imp in ['threading', 'asyncio']:
            import_categories['concurrency'].append(imp)
        elif imp in ['logging']:
            import_categories['logging'].append(imp)
        elif imp in ['fastmcp']:
            import_categories['framework'].append(imp)
        else:
            import_categories['other'].append(imp)
    
    for category, imports in import_categories.items():
        print(f'{category.upper()}: {len(imports)} imports')
        for imp in sorted(set(imports)):
            print(f'  - {imp}')
        print()
    
    # Code patterns
    print('CODE PATTERNS:')
    print('-' * 40)
    for pattern, count in patterns.items():
        print(f'{pattern.replace("_", " ").title()}: {count}')
    print()
    
    # Error handling analysis
    print('ERROR HANDLING:')
    print('-' * 40)
    print(f'Try-except blocks: {len(analyzer.error_handling)}')
    total_handlers = sum(eh['handlers'] for eh in analyzer.error_handling)
    finally_blocks = sum(1 for eh in analyzer.error_handling if eh['has_finally'])
    else_blocks = sum(1 for eh in analyzer.error_handling if eh['has_else'])
    print(f'Exception handlers: {total_handlers}')
    print(f'Finally blocks: {finally_blocks}')
    print(f'Else blocks: {else_blocks}')
    print()
    
    # Design patterns detected
    print('DESIGN PATTERNS DETECTED:')
    print('-' * 40)
    
    # Singleton pattern
    if 'knowledge_graph = None' in content and 'global knowledge_graph' in content:
        print('✓ Global Instance Pattern (singleton-like)')
    
    # Factory pattern
    if 'create_' in content:
        create_methods = [m for m in analyzer.methods.keys() if m.startswith('create_')]
        print(f'✓ Factory Pattern: {len(create_methods)} create methods')
    
    # Observer pattern
    if 'index' in content and 'update' in content:
        print('✓ Index/Update Pattern (observer-like)')
    
    # Strategy pattern
    if 'format_type' in content and 'export' in content:
        print('✓ Strategy Pattern: Export format selection')
    
    # Template method
    if '_load_data' in content and '_save_data' in content:
        print('✓ Template Method: Data persistence operations')
    
    print()
    
    # Architecture concerns
    print('ARCHITECTURE CONCERNS:')
    print('-' * 40)
    
    # Monolithic class
    main_class = analyzer.classes.get('EnhancedKnowledgeGraph', {})
    if main_class and len(main_class.get('methods', [])) > 15:
        print(f'⚠ Large Class: EnhancedKnowledgeGraph has {len(main_class["methods"])} methods')
    
    # Global state
    if analyzer.global_vars:
        print(f'⚠ Global Variables: {len(analyzer.global_vars)} global variables')
    
    # Threading without proper synchronization
    if patterns['threading_usage'] > 0:
        print(f'⚠ Threading Usage: {patterns["threading_usage"]} threading operations detected')
    
    # Limited async usage
    if patterns['async_usage'] == 0:
        print('⚠ No Async Patterns: Consider async operations for I/O-bound tasks')
    
    # File I/O without proper error handling
    if patterns['file_operations'] > patterns['exception_catches']:
        print('⚠ Insufficient Error Handling: More file ops than exception handlers')
    
    print()

if __name__ == '__main__':
    main()