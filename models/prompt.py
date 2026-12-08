from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Prompt:
    id: int
    title: str
    content: str
    description: str = ""
    category_id: Optional[int] = None
    category_name: str = "Uncategorized"
    is_favorite: bool = False
    created_at: str = ""
    updated_at: str = ""
    last_used_at: Optional[str] = None
    tags: List[str] = field(default_factory=list)
