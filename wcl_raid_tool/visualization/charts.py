"""Plotly 图表生成器"""

from __future__ import annotations

from typing import List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# 统一配色方案
COLORS = px.colors.qualitative.Dark24
GOLD = "#C9A93A"
RED = "#E74C3C"
GREEN = "#2ECC71"
BLUE = "#3498DB"


class ChartGenerator:
    """生成各种 Plotly 图表"""

    @staticmethod
    def _dark_layout(fig: go.Figure, title: str, xaxis_title: str = "", yaxis_title: str = "") -> go.Figure:
        """应用统一的暗色主题布局"""
        fig.update_layout(
            template="plotly_dark",
            title=dict(text=title, font=dict(size=18, color=GOLD)),
            xaxis_title=xaxis_title,
            yaxis_title=yaxis_title,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#FAFAFA"),
            margin=dict(l=40, r=40, t=60, b=40),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        return fig

    # ── 伤害图表 ─────────────────────────────────────

    @staticmethod
    def damage_per_fight_bar(df: pd.DataFrame) -> go.Figure:
        """每场战斗伤害柱状图（带均值参考线）"""
        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=df["战斗"], y=df["总伤害"],
            name="总伤害",
            marker_color=GOLD,
            text=df["显示伤害"],
            textposition="outside",
            hovertemplate="%{x}<br>总伤害: %{text}<br>DPS: %{customdata}",
            customdata=df["DPS"],
        ))

        if len(df) > 1:
            avg_damage = df["总伤害"].mean()
            fig.add_hline(
                y=avg_damage, line_dash="dash", line_color=RED,
                annotation=dict(text=f"均值", font=dict(color=RED)),
            )

        ChartGenerator._dark_layout(fig, "每场战斗伤害对比", "战斗", "总伤害")
        return fig

    @staticmethod
    def dps_line_chart(df: pd.DataFrame) -> go.Figure:
        """DPS 趋势折线图"""
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df["战斗"], y=df["DPS"],
            mode="lines+markers",
            name="DPS",
            line=dict(color=GOLD, width=3),
            marker=dict(size=10, color=GOLD),
            hovertemplate="%{x}<br>DPS: %{y:.1f}",
        ))

        if len(df) > 1:
            avg_dps = df["DPS"].mean()
            fig.add_hline(
                y=avg_dps, line_dash="dash", line_color=RED,
                annotation=dict(text=f"均值: {avg_dps:.1f}", font=dict(color=RED)),
            )

        ChartGenerator._dark_layout(fig, "DPS 趋势", "战斗", "DPS")
        return fig

    @staticmethod
    def ability_damage_pie(df: pd.DataFrame, top_n: int = 10) -> go.Figure:
        """技能伤害占比饼图"""
        top = df.head(top_n)
        other_damage = df["总伤害"].iloc[top_n:].sum() if len(df) > top_n else 0

        labels = list(top["技能名称"])
        values = list(top["总伤害"])
        if other_damage > 0:
            labels.append("其他")
            values.append(other_damage)

        fig = go.Figure(data=[go.Pie(
            labels=labels, values=values,
            hole=0.4,
            marker=dict(colors=COLORS[:len(labels)]),
            textinfo="label+percent",
            hovertemplate="%{label}<br>伤害: %{value}<br>占比: %{percent}",
        )])

        ChartGenerator._dark_layout(fig, "技能伤害分布")
        return fig

    @staticmethod
    def target_damage_bar(df: pd.DataFrame) -> go.Figure:
        """敌方目标伤害排名（横向柱状图）"""
        display_df = df.head(15)
        fig = go.Figure(data=[go.Bar(
            y=display_df["目标名称"], x=display_df["总伤害"],
            orientation="h",
            marker_color=RED,
            text=display_df["显示伤害"],
            textposition="outside",
            hovertemplate="%{y}<br>伤害: %{text}<br>占比: %{customdata}%",
            customdata=display_df["占比"],
        )])

        fig.update_layout(yaxis=dict(autorange="reversed"))  # 最多伤害在上方
        ChartGenerator._dark_layout(fig, "敌方目标伤害排名 (Top 15)", "总伤害", "目标")
        return fig

    # ── 治疗图表 ─────────────────────────────────────

    @staticmethod
    def healing_per_fight_bar(df: pd.DataFrame) -> go.Figure:
        """每场战斗治疗柱状图"""
        fig = go.Figure(data=[
            go.Bar(
                x=df["战斗"], y=df["有效治疗"],
                name="有效治疗",
                marker_color=GREEN,
                text=df["显示有效治疗"],
                textposition="outside",
            ),
            go.Bar(
                x=df["战斗"], y=df["总治疗"] - df["有效治疗"],
                name="过量治疗",
                marker_color=RED,
                textposition="inside",
            ),
        ])

        fig.update_layout(barmode="stack")
        ChartGenerator._dark_layout(fig, "每场战斗治疗对比", "战斗", "治疗量")
        return fig

    @staticmethod
    def ability_healing_pie(df: pd.DataFrame, top_n: int = 10) -> go.Figure:
        """技能治疗占比饼图"""
        top = df.head(top_n)
        other = df["有效治疗"].iloc[top_n:].sum() if len(df) > top_n else 0

        labels = list(top["技能名称"])
        values = list(top["有效治疗"])
        if other > 0:
            labels.append("其他")
            values.append(other)

        fig = go.Figure(data=[go.Pie(
            labels=labels, values=values,
            hole=0.4,
            marker=dict(colors=COLORS[:len(labels)]),
            textinfo="label+percent",
        )])

        ChartGenerator._dark_layout(fig, "治疗技能分布")
        return fig

    # ── Buff 图表 ────────────────────────────────────

    @staticmethod
    def buff_uptime_bar(df: pd.DataFrame) -> go.Figure:
        """Buff 覆盖率柱状图"""
        fig = go.Figure(data=[go.Bar(
            x=df["战斗"], y=df["覆盖率(%)"],
            name="覆盖率",
            marker_color=BLUE,
            text=[f"{v}%" for v in df["覆盖率(%)"]],
            textposition="outside",
            hovertemplate="%{x}<br>覆盖率: %{y}%<br>活跃时间: %{customdata}s",
            customdata=df["活跃时间(s)"],
        )])

        if len(df) > 1:
            avg = df["覆盖率(%)"].mean()
            fig.add_hline(
                y=avg, line_dash="dash", line_color=RED,
                annotation=dict(text=f"均值: {avg:.1f}%", font=dict(color=RED)),
            )

        ChartGenerator._dark_layout(fig, "Buff 覆盖率对比", "战斗", "覆盖率 (%)")
        fig.update_layout(yaxis=dict(range=[0, 105]))
        return fig

    # ── 打断图表 ─────────────────────────────────────

    @staticmethod
    def interrupt_per_fight_bar(df: pd.DataFrame) -> go.Figure:
        """每场战斗打断次数柱状图"""
        fig = go.Figure(data=[go.Bar(
            x=df["战斗"], y=df["打断次数"],
            name="打断次数",
            marker_color=GOLD,
            text=df["打断次数"],
            textposition="outside",
        )])

        ChartGenerator._dark_layout(fig, "每场战斗打断次数", "战斗", "打断次数")
        return fig

    @staticmethod
    def interrupt_by_ability_pie(df: pd.DataFrame) -> go.Figure:
        """被断法技能分布饼图"""
        if df.empty:
            fig = go.Figure()
            ChartGenerator._dark_layout(fig, "被断法技能分布")
            return fig

        fig = go.Figure(data=[go.Pie(
            labels=df["技能名称"], values=df["打断次数"],
            hole=0.4,
            marker=dict(colors=COLORS[:len(df)]),
            textinfo="label+value",
        )])

        ChartGenerator._dark_layout(fig, "被断法技能分布")
        return fig
