from pydantic import BaseModel
from typing import List, Optional


class SymbolLocation(BaseModel):
    file_path: str
    line: int
    column: int
    symbol: str
    context: Optional[str] = None


class RefactoringOpportunity(BaseModel):
    file_path: str
    line_start: int
    line_end: int
    pattern_name: str
    description: str
    suggested_change: str


class CodeSummary(BaseModel):
    entity_name: str
    entity_type: str
    description: str
    complexity_score: int
    maintainability_score: float
    suggestions: List[str]
