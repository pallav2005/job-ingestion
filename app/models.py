"""
Normalized job record.

We keep this as a plain dataclass (not a Pydantic model or ORM class)
because the shape is simple and a dataclass is the easiest thing to
explain line-by-line: it's just a typed dict with a constructor.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Job:
    title: str
    company: str
    url: str
    location: Optional[str] = None
    source: str = "remotive"
    description: Optional[str] = None
