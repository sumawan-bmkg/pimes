"""
Flow — tensor flow types flowing through the pipeline: tensor types with channel mapping.

"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ChannelMapping:
    """Maps channel index to physical component.

    0 → "H"
    1 → "D"
    2 → "Z"
    3 → "Z/H"    (future LAWS)
    4 → "PC3_H"   (future)
    """
    index: int
    name: str
    description: str = ""

    def to_dict(self) -> dict:
        return {"index": self.index, "name": self.name, "description": self.description}
