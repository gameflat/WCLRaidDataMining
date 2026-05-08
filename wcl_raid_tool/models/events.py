from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class Ability(BaseModel):
    """技能/法术"""
    id: int
    name: str
    game_id: Optional[int] = None  # WCL API 返回字段名为 gameID


class DamageEvent(BaseModel):
    """伤害事件"""
    timestamp: int
    source_id: int = 0
    target_id: int = 0
    ability: Optional[Ability] = None
    amount: int = 0
    hit_type: Optional[int] = None    # 0=普通, 1=暴击, 2=偏斜等
    tick: Optional[bool] = None
    critical: Optional[bool] = None
    absorbed: Optional[int] = None
    mitigated: Optional[int] = None

    @property
    def is_critical(self) -> bool:
        return bool(self.critical)


class HealingEvent(BaseModel):
    """治疗事件"""
    timestamp: int
    source_id: int = 0
    target_id: int = 0
    ability: Optional[Ability] = None
    amount: int = 0
    overheal: Optional[int] = None
    tick: Optional[bool] = None
    critical: Optional[bool] = None
    absorbed: Optional[int] = None

    @property
    def effective_healing(self) -> int:
        """有效治疗 = 总治疗 - 过量治疗"""
        return max(0, self.amount - (self.overheal or 0))

    @property
    def overheal_percent(self) -> float:
        if self.amount <= 0:
            return 0.0
        return (self.overheal or 0) / self.amount


class BuffEvent(BaseModel):
    """Buff/Debuff 事件"""
    timestamp: int
    type: str = ""           # WCL API: "applybuff", "removebuff", "refreshbuff"
    source_id: int = 0
    target_id: int = 0
    ability: Optional[Ability] = None
    ability_game_id: Optional[int] = None  # WCL Buff 事件使用 abilityGameID
    stack: Optional[int] = None
    target_instance: Optional[int] = None  # 同名 NPC 的实例号

    @property
    def is_apply(self) -> bool:
        return "apply" in self.type

    @property
    def is_remove(self) -> bool:
        return "remove" in self.type or "expire" in self.type

    @property
    def is_refresh(self) -> bool:
        return "refresh" in self.type

    @property
    def ability_id(self) -> int:
        """获取技能 ID（优先使用 ability 对象，fallback 到 game ID）"""
        if self.ability and self.ability.id:
            return self.ability.id
        return self.ability_game_id or 0

    @property
    def ability_name(self) -> str:
        """获取技能名称"""
        if self.ability and self.ability.name:
            return self.ability.name
        if self.ability_game_id:
            return f"技能 #{self.ability_game_id}"
        return "未知"


class DeathEvent(BaseModel):
    """死亡事件"""
    timestamp: int
    source_id: int = 0       # 击杀者 (0 表示环境伤害)
    target_id: int = 0       # 死亡者
    ability: Optional[Ability] = None
    killing_blow: bool = False


class InterruptEvent(BaseModel):
    """打断事件"""
    timestamp: int
    source_id: int = 0       # 打断者
    target_id: int = 0       # 被断法者
    ability: Optional[Ability] = None  # 被断法的技能
