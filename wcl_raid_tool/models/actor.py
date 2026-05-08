from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class Actor(BaseModel):
    id: int
    name: str
    type: str  # "Player", "NPC", "Pet"
    server: Optional[str] = None
    sub_type: Optional[str] = None  # "DeathKnight", "Mage", etc.

    @property
    def is_player(self) -> bool:
        return self.type == "Player"

    @property
    def display_name(self) -> str:
        if self.is_player and self.server:
            return f"{self.name}-{self.server}"
        return self.name
