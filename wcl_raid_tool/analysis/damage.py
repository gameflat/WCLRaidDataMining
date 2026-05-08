"""伤害分析器"""

from __future__ import annotations

from typing import Dict, List, Optional

import pandas as pd

from ..models.actor import Actor
from ..models.events import DamageEvent
from ..models.fight import Fight
from ..utils import format_number
from .statistics import StatisticsCalculator


class DamageAnalyzer:
    """伤害分析：总伤、DPS、技能分布、目标分布、多场对比"""

    @staticmethod
    def total_damage(events: List[DamageEvent]) -> int:
        return sum(e.amount for e in events)

    @staticmethod
    def dps(events: List[DamageEvent], fight_duration_seconds: float) -> float:
        if fight_duration_seconds <= 0:
            return 0.0
        return sum(e.amount for e in events) / fight_duration_seconds

    @staticmethod
    def damage_by_ability(events: List[DamageEvent]) -> pd.DataFrame:
        """按技能统计伤害分布"""
        if not events:
            return pd.DataFrame(columns=["技能名称", "技能ID", "总伤害", "次数", "占比"])

        groups: Dict[int, dict] = {}
        total = 0
        for e in events:
            aid = e.ability.id if e.ability else 0
            aname = e.ability.name if e.ability else "未知"
            if aid not in groups:
                groups[aid] = {"name": aname, "id": aid, "damage": 0, "count": 0}
            groups[aid]["damage"] += e.amount
            groups[aid]["count"] += 1
            total += e.amount

        rows = []
        for g in sorted(groups.values(), key=lambda x: x["damage"], reverse=True):
            pct = (g["damage"] / total * 100) if total > 0 else 0
            rows.append({
                "技能名称": g["name"],
                "技能ID": g["id"],
                "总伤害": g["damage"],
                "显示伤害": format_number(g["damage"]),
                "次数": g["count"],
                "占比": round(pct, 1),
            })

        return pd.DataFrame(rows)

    @staticmethod
    def damage_by_target(
        events: List[DamageEvent],
        actors: Dict[int, Actor],
    ) -> pd.DataFrame:
        """按目标统计伤害排名（仅 NPC 目标）"""
        if not events:
            return pd.DataFrame(columns=["目标名称", "目标ID", "总伤害", "次数", "占比"])

        groups: Dict[int, dict] = {}
        total = 0
        for e in events:
            tid = e.target_id
            actor = actors.get(tid)
            # 只统计 NPC 目标（敌人）
            if actor and actor.type != "NPC":
                continue
            name = actor.name if actor else f"未知 ({tid})"
            if tid not in groups:
                groups[tid] = {"name": name, "id": tid, "damage": 0, "count": 0}
            groups[tid]["damage"] += e.amount
            groups[tid]["count"] += 1
            total += e.amount

        rows = []
        for g in sorted(groups.values(), key=lambda x: x["damage"], reverse=True):
            pct = (g["damage"] / total * 100) if total > 0 else 0
            rows.append({
                "目标名称": g["name"],
                "目标ID": g["id"],
                "总伤害": g["damage"],
                "显示伤害": format_number(g["damage"]),
                "次数": g["count"],
                "占比": round(pct, 1),
            })

        return pd.DataFrame(rows)

    @staticmethod
    def multi_fight_summary(
        fight_data: List[dict],
    ) -> tuple[pd.DataFrame, dict]:
        """
        多场战斗伤害汇总

        fight_data: [{"fight": Fight, "events": [DamageEvent]}, ...]
        返回: (per_fight_df, summary_stats)
        """
        rows = []
        damage_values = []
        dps_values = []

        for entry in fight_data:
            fight: Fight = entry["fight"]
            events: List[DamageEvent] = entry["events"]
            total = DamageAnalyzer.total_damage(events)
            dmg_dps = DamageAnalyzer.dps(events, fight.duration_seconds)
            unique_abilities = len(set(e.ability.id for e in events if e.ability))

            rows.append({
                "战斗": fight.name,
                "用时": f"{fight.duration_seconds:.0f}s",
                "总伤害": total,
                "显示伤害": format_number(total),
                "DPS": round(dmg_dps, 1),
                "攻击次数": len(events),
                "使用技能数": unique_abilities,
            })
            damage_values.append(total)
            dps_values.append(dmg_dps)

        df = pd.DataFrame(rows)
        stats = {
            "damage": StatisticsCalculator.compute_summary(damage_values),
            "dps": StatisticsCalculator.compute_summary(dps_values),
        }
        return df, stats
