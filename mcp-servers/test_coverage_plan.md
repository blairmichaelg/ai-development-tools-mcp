# MCP Servers Test Coverage Plan - Target: 85%

## Current Status Assessment

### 1. Critique-Refine Server
- **Current Coverage**: 39%
- **Issues**: Cache manager errors, integration test failures
- **Action Required**: Fix fixtures, improve core module coverage

### 2. Code-Analysis Server  
- **Current Coverage**: 0%
- **Issues**: No tests running
- **Action Required**: Create comprehensive test suite

### 3. Doc-Validation Server
- **Current Coverage**: Unknown
- **Issues**: Import errors in test files
- **Action Required**: Fix imports, expand test coverage

### 4. Memory Server
- **Current Coverage**: Unknown
- **Action Required**: Assess and create tests

### 5. Semantic-Refactor Server
- **Current Coverage**: Unknown  
- **Action Required**: Assess and create tests

### 6. Test-Runner Server
- **Current Coverage**: Unknown
- **Action Required**: Assess and create tests

### 7. Code-Graph Server
- **Current Coverage**: Unknown
- **Action Required**: Assess and create tests

## Implementation Strategy

### Phase 1: Fix Existing Test Issues
1. Fix critique-refine cache manager fixture issues
2. Fix doc-validation import errors
3. Ensure all existing tests pass

### Phase 2: Assess Missing Coverage
1. Run coverage on all servers to establish baselines
2. Identify untested modules and functions
3. Prioritize critical paths and core functionality

### Phase 3: Implement Missing Tests
1. Create unit tests for core modules (aim for 90%+)
2. Create integration tests for MCP tool functions (aim for 80%+)
3. Create error handling tests (aim for 85%+)
4. Add performance regression tests where applicable

### Phase 4: Validation
1. Verify 85% coverage across all servers
2. Ensure all tests pass consistently
3. Set up pre-commit hooks for coverage maintenance

## Test Categories per Server

### Core Test Requirements:
- **Unit Tests**: Individual functions, classes, methods
- **Integration Tests**: MCP tool functionality end-to-end  
- **Error Handling Tests**: Exception paths, invalid inputs
- **Configuration Tests**: Settings, environment variables
- **Mock Tests**: External dependencies (AI APIs, file systems)

### Success Criteria:
- All servers achieve ≥85% test coverage
- All tests pass consistently
- Critical paths have ≥95% coverage
- Error handling paths have ≥80% coverage