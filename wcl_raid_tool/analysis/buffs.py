"""Buff 分析器"""

from __future__ import annotations

from typing import Dict, List, Optional

import pandas as pd

from ..models.events import BuffEvent
from ..models.fight import Fight
from .statistics import StatisticsCalculator


class BuffAnalyzer:
    """Buff 分析：覆盖率计算、多场对比"""

    @staticmethod
    def compute_uptime(
        events: List[BuffEvent],
        fight_start: int,
        fight_end: int,
    ) -> float:
        """
        计算 Buff 在战斗中的总活跃时间（秒）。

        算法：
        1. 按时间戳排序事件
        2. apply/refresh 开始或延长活跃区间
        3. remove/expire 结束活跃区间
        4. 累计所有活跃区间时长
        """
        if not events:
            return 0.0

        fight_duration_ms = fight_end - fight_start
        if fight_duration_ms <= 0:
            return 0.0

        sorted_events = sorted(events, key=lambda e: e.timestamp)
        active_intervals: List[tuple[int, int]] = []
        current_start: Optional[int] = None
        current_stack: int = 0

        for event in sorted_events:
            if event.is_apply or event.is_refresh:
                if current_stack == 0 and event.is_apply:
                    current_start = event.timestamp

                if event.stack is not None:
                    current_stack = event.stack
                elif event.is_apply:
                    current_stack += 1

            elif event.is_remove:
                if event.stack is not None:
                    current_stack = event.stack
                else:
                    current_stack = max(0, current_stack - 1)

                if current_stack <= 0 and current_start is not None:
                    active_intervals.append((current_start, event.timestamp))
                    current_start = None
                    current_stack = 0

        # 战斗结束时仍然活跃
        if current_start is not None and current_stack > 0:
            active_intervals.append((current_start, fight_end))

        total_active_ms = sum(end - start for start, end in active_intervals)
        return total_active_ms / 1000.0

    @staticmethod
    def find_buffs(
        events: List[BuffEvent],
        target_id: Optional[int] = None,
    ) -> pd.DataFrame:
        """从事件中发现所有不同的 Buff 技能"""
        buffs: Dict[int, dict] = {}
        for e in events:
            if target_id is not None and e.target_id != target_id:
                continue
            aid = e.ability_id
            if aid == 0:
                continue
            if aid not in buffs:
                buffs[aid] = {
                    "技能ID": aid,
                    "技能名称": e.ability_name,
                    "事件数": 0,
                }
            buffs[aid]["事件数"] += 1

        return pd.DataFrame(
            sorted(buffs.values(), key=lambda x: x["事件数"], reverse=True)
        )

    @staticmethod
    def all_uptimes(
        events_by_buff: Dict[int, List[BuffEvent]],
        fight: Fight,
    ) -> pd.DataFrame:
        """计算所有 Buff 的覆盖率"""
        rows = []
        fight_duration_s = fight.duration_seconds

        for ability_id, evts in events_by_buff.items():
            name = evts[0].ability_name if evts else "未知"
            uptime_s = BuffAnalyzer.compute_uptime(
                evts, fight.start_time, fight.end_time
            )
            pct = (uptime_s / fight_duration_s * 100) if fight_duration_s > 0 else 0
            rows.append({
                "技能名称": name,
                "技能ID": ability_id,
                "活跃时间(s)": round(uptime_s, 1),
                "覆盖率": round(pct, 1),
                "事件数": len(evts),
            })

        return pd.DataFrame(
            sorted(rows, key=lambda x: x["覆盖率"], reverse=True)
        )

    @staticmethod
    def multi_fight_uptime(
        buff_ability_id: int,
        fight_data: List[dict],
    ) -> tuple[pd.DataFrame, dict]:
        """
        多场战斗中指定 Buff 的覆盖率对比

        fight_data: [{"fight": Fight, "events": [BuffEvent]}, ...]
        """
        rows = []
        uptime_values = []

        for entry in fight_data:
            fight: Fight = entry["fight"]
            events: List[BuffEvent] = entry["events"]
            filtered = [e for e in events if e.ability_id == buff_ability_id]
            uptime_s = BuffAnalyzer.compute_uptime(
                filtered, fight.start_time, fight.end_time
            )
            pct = (uptime_s / fight.duration_seconds * 100) if fight.duration_seconds > 0 else 0

            rows.append({
                "战斗": fight.name,
                "用时": f"{fight.duration_seconds:.0f}s",
                "活跃时间(s)": round(uptime_s, 1),
                "覆盖率(%)": round(pct, 1),
                "事件数": len(filtered),
            })
            uptime_values.append(pct)

        df = pd.DataFrame(rows)
        stats = StatisticsCalculator.compute_summary(uptime_values)
        return df, stats
