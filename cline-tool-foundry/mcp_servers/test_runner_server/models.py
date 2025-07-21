from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class TestFailureDetail(BaseModel):
    test_name: str
    message: str
    traceback: Optional[str] = None


class TestRunResult(BaseModel):
    passed: int
    failed: int
    errors: int
    skipped: int
    details: List[TestFailureDetail]


class FileCoverage(BaseModel):
    file_path: str
    covered_lines: int
    total_lines: int
    percent_covered: float
    missing_lines: List[int]
    uncovered_branches: List[Dict[str, Any]]  # Represents branches not taken


class CoverageReport(BaseModel):
    total_percent_covered: float
    file_summaries: List[FileCoverage]
    raw_data: Dict[str, Any]  # For more detailed or specific coverage data if needed
