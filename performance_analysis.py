#!/usr/bin/env python3

import ast
import re
from pathlib import Path

def analyze_performance_issues(content):
    """Analyze potential performance bottlenecks."""
    issues = {}
    
    # String concatenation in loops
    string_concat_pattern = r'for\s+\w+\s+in\s+[^:]+:\s*[^}]*\+='
    issues['string_concatenation_in_loops'] = len(re.findall(string_concat_pattern, content, re.MULTILINE | re.DOTALL))
    
    # Inefficient lookups
    issues['list_contains_checks'] = len(re.findall(r'if\s+\w+\s+in\s+\[[^\]]*\]', content))
    issues['dict_key_checks'] = len(re.findall(r'if\s+\w+\s+in\s+\w+\.keys\(\)', content))
    
    # Repeated computations
    issues['repeated_len_calls'] = len(re.findall(r'len\([^)]+\)', content))
    issues['repeated_datetime_now'] = len(re.findall(r'datetime\.now\(\)', content))
    
    # File I/O in loops
    issues['file_io_operations'] = len(re.findall(r'with\s+open\(|\.read\(\)|\.write\(\)', content))
    
    # Deep nesting
    deep_nesting = 0
    for line in content.split('\n'):
        indent_level = (len(line) - len(line.lstrip())) // 4
        if indent_level > 4:
            deep_nesting += 1
    issues['deep_nesting_lines'] = deep_nesting
    
    # Index rebuilding
    issues['index_rebuilds'] = len(re.findall(r'\.clear\(\)|_update_indexes', content))
    
    return issues

def analyze_memory_usage(content):
    """Analyze potential memory usage issues."""
    issues = {}
    
    # Large data structures
    issues['dict_comprehensions'] = len(re.findall(r'\{[^}]*for [^}]*\}', content))
    issues['list_comprehensions'] = len(re.findall(r'\[[^\]]*for [^\]]*\]', content))
    
    # In-memory caching without limits
    if 'cache' in content.lower() and 'limit' not in content.lower():
        issues['unlimited_caching'] = 1
    else:
        issues['unlimited_caching'] = 0
    
    # Global state accumulation
    issues['global_variables'] = len(re.findall(r'global\s+\w+', content))
    
    # Large object serialization
    issues['json_dumps_calls'] = len(re.findall(r'json\.dumps?\(', content))
    
    return issues

def analyze_concurrency_issues(content):
    """Analyze concurrency and thread safety issues."""
    issues = {}
    
    # Thread safety
    issues['threading_usage'] = len(re.findall(r'threading\.|Thread\(', content))
    issues['lock_usage'] = len(re.findall(r'\.lock|RLock\(|Lock\(', content))
    issues['global_state_access'] = len(re.findall(r'global\s+\w+', content))
    
    # Async patterns
    issues['async_functions'] = len(re.findall(r'async def', content))
    issues['await_calls'] = len(re.findall(r'await\s+', content))
    
    # Background tasks
    issues['daemon_threads'] = len(re.findall(r'daemon=True', content))
    
    return issues

def main():
    file_path = Path('C:/Users/Michael/projects/mcp-servers/memory_graph_server/main.py')
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print('MEMORY GRAPH SERVER - PERFORMANCE ANALYSIS')
    print('==========================================')
    print()
    
    # Performance issues
    perf_issues = analyze_performance_issues(content)
    print('PERFORMANCE BOTTLENECKS:')
    print('-' * 40)
    for issue, count in perf_issues.items():
        if count > 0:
            print(f'{issue.replace("_", " ").title()}: {count}')
    print()
    
    # Memory usage
    memory_issues = analyze_memory_usage(content)
    print('MEMORY USAGE CONCERNS:')
    print('-' * 40)
    for issue, count in memory_issues.items():
        if count > 0:
            print(f'{issue.replace("_", " ").title()}: {count}')
    print()
    
    # Concurrency analysis
    concurrency_issues = analyze_concurrency_issues(content)
    print('CONCURRENCY ANALYSIS:')
    print('-' * 40)
    for issue, count in concurrency_issues.items():
        print(f'{issue.replace("_", " ").title()}: {count}')
    print()
    
    # Specific optimization opportunities
    print('OPTIMIZATION OPPORTUNITIES:')
    print('-' * 40)
    
    # Check for specific patterns in the code
    optimizations = []
    
    # Index management
    if 'self.relation_index.clear()' in content:
        optimizations.append('Index Rebuilding: Consider incremental index updates instead of full rebuilds')
    
    # Search algorithm
    if 'for entity_name, entity in self.entities.items():' in content:
        optimizations.append('Linear Search: Advanced search performs O(n) scan of all entities')
    
    # File I/O
    if content.count('json.dump') > 5:
        optimizations.append('Frequent Serialization: Consider batching or async writes')
    
    # Threading
    if 'while True:' in content and 'time.sleep' in content:
        optimizations.append('Polling Loop: Background backup task uses busy waiting')
    
    # Memory usage
    if 'asdict(entity) for entity in' in content:
        optimizations.append('Object Conversion: Frequent dataclass to dict conversions')
    
    # Caching
    if 'defaultdict' in content and 'cache' not in content.lower():
        optimizations.append('Missing Caching: No caching layer for expensive operations')
    
    for i, opt in enumerate(optimizations, 1):
        print(f'{i}. {opt}')
    
    print()
    
    # Code quality metrics
    print('CODE QUALITY METRICS:')
    print('-' * 40)
    
    total_lines = len([line for line in content.split('\n') if line.strip()])
    comment_lines = len([line for line in content.split('\n') if line.strip().startswith('#')])
    docstring_lines = len(re.findall(r'"""[^"]*"""', content, re.DOTALL))
    
    print(f'Total Lines of Code: {total_lines}')
    print(f'Comment Lines: {comment_lines}')
    print(f'Documentation Blocks: {docstring_lines}')
    print(f'Comment Ratio: {comment_lines/total_lines*100:.1f}%')
    
    # Function analysis
    functions = re.findall(r'def\s+(\w+)\s*\(', content)
    print(f'Total Functions: {len(functions)}')
    
    # Private methods
    private_methods = [f for f in functions if f.startswith('_')]
    print(f'Private Methods: {len(private_methods)} ({len(private_methods)/len(functions)*100:.1f}%)')
    
    # Error handling coverage
    try_blocks = len(re.findall(r'try:', content))
    function_count = len(functions)
    error_coverage = try_blocks / function_count * 100 if function_count > 0 else 0
    print(f'Error Handling Coverage: {error_coverage:.1f}% ({try_blocks}/{function_count})')

if __name__ == '__main__':
    main()