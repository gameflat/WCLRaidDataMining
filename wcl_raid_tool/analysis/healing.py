"""治疗分析器"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

from ..models.events import HealingEvent
from ..models.fight import Fight
from ..utils import format_number
from .statistics import StatisticsCalculator


class HealingAnalyzer:
    """治疗分析：总治疗、HPS、技能分布、有效治疗率、多场对比"""

    @staticmethod
    def total_healing(events: List[HealingEvent]) -> int:
        return sum(e.amount for e in events)

    @staticmethod
    def effective_healing(events: List[HealingEvent]) -> int:
        return sum(e.effective_healing for e in events)

    @staticmethod
    def hps(events: List[HealingEvent], fight_duration_seconds: float) -> float:
        if fight_duration_seconds <= 0:
            return 0.0
        return HealingAnalyzer.effective_healing(events) / fight_duration_seconds

    @staticmethod
    def overheal_rate(events: List[HealingEvent]) -> float:
        """过量治疗比例"""
        total = sum(e.amount for e in events)
        if total <= 0:
            return 0.0
        overheal_total = sum(e.overheal or 0 for e in events)
        return overheal_total / total

    @staticmethod
    def healing_by_ability(events: List[HealingEvent]) -> pd.DataFrame:
        """按技能统计治疗分布"""
        if not events:
            return pd.DataFrame(columns=["技能名称", "技能ID", "总治疗", "有效治疗", "次数", "过量率", "占比"])

        groups: Dict[int, dict] = {}
        total_eff = 0
        for e in events:
            aid = e.ability.id if e.ability else 0
            aname = e.ability.name if e.ability else "未知"
            if aid not in groups:
                groups[aid] = {"name": aname, "id": aid, "total": 0, "effective": 0, "overheal": 0, "count": 0}
            groups[aid]["total"] += e.amount
            groups[aid]["effective"] += e.effective_healing
            groups[aid]["overheal"] += (e.overheal or 0)
            groups[aid]["count"] += 1
            total_eff += e.effective_healing

        rows = []
        for g in sorted(groups.values(), key=lambda x: x["effective"], reverse=True):
            oh_rate = (g["overheal"] / g["total"] * 100) if g["total"] > 0 else 0
            pct = (g["effective"] / total_eff * 100) if total_eff > 0 else 0
            rows.append({
                "技能名称": g["name"],
                "技能ID": g["id"],
                "总治疗": g["total"],
                "显示总治疗": format_number(g["total"]),
                "有效治疗": g["effective"],
                "显示有效治疗": format_number(g["effective"]),
                "次数": g["count"],
                "过量率": round(oh_rate, 1),
                "占比": round(pct, 1),
            })

        return pd.DataFrame(rows)

    @staticmethod
    def multi_fight_summary(
        fight_data: List[dict],
    ) -> tuple[pd.DataFrame, dict]:
        """多场战斗治疗汇总"""
        rows = []
        heal_values = []
        hps_values = []

        for entry in fight_data:
            fight: Fight = entry["fight"]
            events: List[HealingEvent] = entry["events"]
            total = HealingAnalyzer.total_healing(events)
            eff = HealingAnalyzer.effective_healing(events)
            heal_hps = HealingAnalyzer.hps(events, fight.duration_seconds)
            oh_rate = HealingAnalyzer.overheal_rate(events)

            rows.append({
                "战斗": fight.name,
                "用时": f"{fight.duration_seconds:.0f}s",
                "总治疗": total,
                "显示总治疗": format_number(total),
                "有效治疗": eff,
                "显示有效治疗": format_number(eff),
                "HPS": round(heal_hps, 1),
                "过量率": f"{oh_rate * 100:.1f}%",
                "治疗次数": len(events),
            })
            heal_values.append(eff)
            hps_values.append(heal_hps)

        df = pd.DataFrame(rows)
        stats = {
            "healing": StatisticsCalculator.compute_summary(heal_values),
            "hps": StatisticsCalculator.compute_summary(hps_values),
        }
        return df, stats
