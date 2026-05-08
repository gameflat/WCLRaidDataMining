from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, field_validator


class Fight(BaseModel):
    id: int
    name: str
    start_time: int
    end_time: int
    kill: Optional[bool] = False
    boss_percentage: Optional[float] = None
    difficulty: Optional[int] = None
    encounter_id: Optional[int] = None

    @field_validator("kill", mode="before")
    @classmethod
    def coerce_kill_none(cls, v):
        return v if v is not None else False

    @property
    def duration_seconds(self) -> float:
        return (self.end_time - self.start_time) / 1000.0

    @property
    def duration_ms(self) -> int:
        return self.end_time - self.start_time

    @property
    def result(self) -> str:
        """战斗结果：击杀 / 灭团"""
        return "击杀" if self.kill else f"灭团 ({self.boss_percentage:.0f}%)" if self.boss_percentage else "灭团"

    @property
    def display_name(self) -> str:
        """显示名称：战斗名 + 结果 + 用时"""
        from ..utils import format_duration_ms
        return f"Fight {self.id} - {self.name} ({self.result}) {format_duration_ms(self.duration_ms)}"
