from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional

from pydantic import BaseModel

if TYPE_CHECKING:
    from .actor import Actor
    from .fight import Fight


class Zone(BaseModel):
    id: int
    name: str


class Report(BaseModel):
    code: str
    title: str
    start_time: int = 0
    end_time: int = 0
    zone: Optional[Zone] = None
    fights: List[Fight] = []
    actors: List[Actor] = []

    @property
    def player_actors(self) -> List[Actor]:
        from .actor import Actor
        return [a for a in self.actors if a.is_player]

    @property
    def npc_actors(self) -> List[Actor]:
        from .actor import Actor
        return [a for a in self.actors if a.type == "NPC"]

    def get_actor(self, actor_id: int) -> Optional[Actor]:
        from .actor import Actor
        for a in self.actors:
            if a.id == actor_id:
                return a
        return None
