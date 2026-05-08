"""通用统计计算工具"""

from __future__ import annotations

import statistics
from typing import Dict, List, Optional

import pandas as pd


class StatisticsCalculator:
    """统计计算器：均值、中位数、标准差、百分位数、排名"""

    @staticmethod
    def compute_summary(values: List[float]) -> Dict[str, float]:
        """计算一组数值的统计摘要"""
        if not values:
            return {
                "count": 0, "mean": 0, "median": 0,
                "std_dev": 0, "min": 0, "max": 0,
                "total": 0,
            }
        return {
            "count": len(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0,
            "min": min(values),
            "max": max(values),
            "total": sum(values),
        }

    @staticmethod
    def rank_by(items: List[tuple], value_index: int = 1, ascending: bool = False) -> pd.DataFrame:
        """按数值对项目排名，返回带排名的 DataFrame"""
        sorted_items = sorted(items, key=lambda x: x[value_index], reverse=not ascending)
        result = []
        for rank, item in enumerate(sorted_items, 1):
            row = list(item)
            result.append([rank] + row)
        columns = ["排名"] + [f"项目{i}" for i in range(len(items[0]))] if items else []
        return pd.DataFrame(result, columns=columns if result else ["排名", "名称", "数值"])

    @staticmethod
    def build_multi_fight_table(per_fight_data: List[dict]) -> pd.DataFrame:
        """将每场战斗的数据表与统计摘要行合并"""
        if not per_fight_data:
            return pd.DataFrame()
        df = pd.DataFrame(per_fight_data)
        # 数值列统计
        numeric_cols = df.select_dtypes(include=["number"]).columns
        if numeric_cols.empty:
            return df

        summary_rows = {}
        for col in numeric_cols:
            vals = df[col].dropna().tolist()
            if vals:
                summary_rows[f"平均 {col}"] = [statistics.mean(vals)]
                summary_rows[f"中位 {col}"] = [statistics.median(vals)]

        return df
