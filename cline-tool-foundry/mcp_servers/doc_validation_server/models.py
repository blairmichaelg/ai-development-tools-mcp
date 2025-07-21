from pydantic import BaseModel
from typing import Literal, Optional


class DocError(BaseModel):
    line: int
    error_type: str
    description: str


class Docstring(BaseModel):
    file_path: str
    function_name: str
    docstring_style: Literal["google", "numpy", "reST"]
    content: str
    error: Optional[str] = None
