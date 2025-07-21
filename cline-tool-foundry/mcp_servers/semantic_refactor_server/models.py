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
    file_path: str
    entity_name: str
    summary: str
    inputs: List[str]
    outputs: List[str]
    side_effects: List[str]
