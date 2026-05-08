"""打断分析器"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

from ..models.actor import Actor
from ..models.events import InterruptEvent
from ..models.fight import Fight
from .statistics import StatisticsCalculator


class InterruptAnalyzer:
    """打断分析：打断次数、按目标/技能分布、多场对比"""

    @staticmethod
    def count_interrupts(events: List[InterruptEvent]) -> int:
        return len(events)

    @staticmethod
    def interrupts_by_target(
        events: List[InterruptEvent],
        actors: Dict[int, Actor],
    ) -> pd.DataFrame:
        """按被断法的目标（敌人）统计打断次数"""
        if not events:
            return pd.DataFrame(columns=["目标名称", "目标ID", "打断次数"])

        groups: Dict[int, dict] = {}
        for e in events:
            tid = e.target_id
            actor = actors.get(tid)
            name = actor.name if actor else f"未知 ({tid})"
            if tid not in groups:
                groups[tid] = {"name": name, "id": tid, "count": 0}
            groups[tid]["count"] += 1

        rows = sorted(groups.values(), key=lambda x: x["count"], reverse=True)
        return pd.DataFrame(rows)

    @staticmethod
    def interrupts_by_ability(events: List[InterruptEvent]) -> pd.DataFrame:
        """按被断法的技能统计"""
        if not events:
            return pd.DataFrame(columns=["技能名称", "技能ID", "打断次数"])

        groups: Dict[int, dict] = {}
        for e in events:
            aid = e.ability.id if e.ability else 0
            aname = e.ability.name if e.ability else "未知"
            if aid not in groups:
                groups[aid] = {"name": aname, "id": aid, "count": 0}
            groups[aid]["count"] += 1

        rows = sorted(groups.values(), key=lambda x: x["count"], reverse=True)
        return pd.DataFrame(
            [{"技能名称": r["name"], "技能ID": r["id"], "打断次数": r["count"]} for r in rows]
        )

    @staticmethod
    def multi_fight_summary(
        fight_data: List[dict],
    ) -> tuple[pd.DataFrame, dict]:
        """多场战斗打断汇总"""
        rows = []
        counts = []

        for entry in fight_data:
            fight: Fight = entry["fight"]
            events: List[InterruptEvent] = entry["events"]
            cnt = len(events)
            # 收集被断法的技能名
            abilities = list(set(
                e.ability.name for e in events if e.ability
            ))

            rows.append({
                "战斗": fight.name,
                "打断次数": cnt,
                "被断法技能": ", ".join(abilities[:5]) + ("..." if len(abilities) > 5 else ""),
            })
            counts.append(cnt)

        df = pd.DataFrame(rows)
        stats = StatisticsCalculator.compute_summary([float(c) for c in counts])
        return df, stats
