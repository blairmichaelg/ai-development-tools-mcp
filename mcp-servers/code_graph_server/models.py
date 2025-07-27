from typing import Literal, Optional

from pydantic import BaseModel, Field


class SymbolDefinition(BaseModel):
    """Represents the full definition of a code symbol."""

    file_path: str
    signature: str
    docstring: Optional[str] = None
    code_block: str


class Reference(BaseModel):
    """Represents a single reference to a code symbol."""

    file_path: str
    line_number: int
    code_line: str
    reference_type: Literal["definition", "call", "import", "read", "write"]


class MermaidGraph(BaseModel):
    """Represents a graph in Mermaid diagram format."""

    graph_string: str = Field(description="A Mermaid.js compatible graph string.")


class SymbolHit(BaseModel):
    """Represents a single hit from a semantic search."""

    file_path: str
    symbol: str
    code_snippet: str
    confidence_score: float


class IndexStatus(BaseModel):
    """Represents the current status of the code index."""

    status: Literal["idle", "indexing"]
    files_indexed: int
    last_updated: str
