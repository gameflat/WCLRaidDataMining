"""伤害分析页面"""

import streamlit as st

from wcl_raid_tool.analysis.damage import DamageAnalyzer
from wcl_raid_tool.analysis.statistics import StatisticsCalculator
from wcl_raid_tool.session_state import (
    get_client,
    get_report,
    get_selected_fights,
    get_selected_player_id,
    init_session,
    is_ready,
    set_analysis_result,
)
from wcl_raid_tool.utils import format_number
from wcl_raid_tool.visualization.charts import ChartGenerator
from wcl_raid_tool.visualization.export import ChartExporter

init_session()

st.title("⚔️ 伤害分析")

if not is_ready():
    st.warning("请先在 **📋 战报查看** 页面选择战报、战斗和玩家")
    st.stop()

client = get_client()
report = get_report()
fights = get_selected_fights()
player_id = get_selected_player_id()
actors_dict = {a.id: a for a in report.actors}
player = actors_dict.get(player_id)

st.markdown(f"**玩家:** {player.display_name if player else player_id} | **战斗:** {len(fights)} 场")

# ── 获取数据 ──────────────────────────────────────────────

if st.button("▶ 执行伤害分析", type="primary", use_container_width=True):
    with st.spinner("正在获取伤害事件..."):
        fight_data = []
        progress = st.progress(0)
        for i, fight in enumerate(fights):
            events = client.get_damage_events(report.code, fight, source_id=player_id)
            fight_data.append({"fight": fight, "events": events})
            progress.progress((i + 1) / len(fights))

        # 运行分析
        per_fight_df, stats = DamageAnalyzer.multi_fight_summary(fight_data)

        # 合并所有战斗事件进行技能和目标分析
        all_events = []
        for fd in fight_data:
            all_events.extend(fd["events"])

        ability_df = DamageAnalyzer.damage_by_ability(all_events)
        target_df = DamageAnalyzer.damage_by_target(all_events, actors_dict)

        # 保存结果
        set_analysis_result("damage_per_fight_df", per_fight_df)
        set_analysis_result("damage_stats", stats)
        set_analysis_result("damage_ability_df", ability_df)
        set_analysis_result("damage_target_df", target_df)

    st.success("分析完成！")

# ── 显示结果 ──────────────────────────────────────────────

per_fight_df = st.session_state.get("wcl_analysis_results", {}).get("damage_per_fight_df")
stats = st.session_state.get("wcl_analysis_results", {}).get("damage_stats")
ability_df = st.session_state.get("wcl_analysis_results", {}).get("damage_ability_df")
target_df = st.session_state.get("wcl_analysis_results", {}).get("damage_target_df")

if per_fight_df is None:
    st.info("点击上方按钮开始分析")
    st.stop()

# 摘要指标
st.markdown("### 📊 摘要指标")
dmg_stats = stats.get("damage", {})
dps_stats = stats.get("dps", {})

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("总伤害", format_number(dmg_stats.get("total", 0)))
with c2:
    st.metric("平均 DPS", f"{dps_stats.get('mean', 0):.1f}")
with c3:
    st.metric("中位伤害", format_number(dmg_stats.get("median", 0)))
with c4:
    st.metric("标准差", f"{dmg_stats.get('std_dev', 0):.0f}")

st.markdown("---")

# 图表 1: 每场战斗伤害柱状图
st.markdown("### 📊 每场战斗伤害对比")
fig1 = ChartGenerator.damage_per_fight_bar(per_fight_df)
st.plotly_chart(fig1, use_container_width=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.download_button(
        "下载 PNG", ChartExporter.to_png_bytes(fig1),
        file_name="damage_per_fight.png", mime="image/png",
    )
with c2:
    st.download_button(
        "下载 SVG", ChartExporter.to_svg_bytes(fig1),
        file_name="damage_per_fight.svg", mime="image/svg+xml",
    )
with c3:
    st.download_button(
        "下载 CSV", ChartExporter.df_to_csv_bytes(per_fight_df),
        file_name="damage_per_fight.csv", mime="text/csv",
    )

st.markdown("---")

# 图表 2: 技能伤害分布饼图
st.markdown("### 🍩 技能伤害分布")
fig2 = ChartGenerator.ability_damage_pie(ability_df)
st.plotly_chart(fig2, use_container_width=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.download_button(
        "下载 PNG", ChartExporter.to_png_bytes(fig2),
        file_name="damage_by_ability.png", mime="image/png",
    )
with c2:
    st.download_button(
        "下载 SVG", ChartExporter.to_svg_bytes(fig2),
        file_name="damage_by_ability.svg", mime="image/svg+xml",
    )
with c3:
    st.download_button(
        "下载 CSV", ChartExporter.df_to_csv_bytes(ability_df.head(20)),
        file_name="damage_by_ability.csv", mime="text/csv",
    )

st.markdown("---")

# 图表 3: 敌方目标伤害排名
st.markdown("### 🎯 敌方目标伤害排名")
fig3 = ChartGenerator.target_damage_bar(target_df)
st.plotly_chart(fig3, use_container_width=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.download_button(
        "下载 PNG", ChartExporter.to_png_bytes(fig3),
        file_name="damage_by_target.png", mime="image/png",
    )
with c2:
    st.download_button(
        "下载 SVG", ChartExporter.to_svg_bytes(fig3),
        file_name="damage_by_target.svg", mime="image/svg+xml",
    )
with c3:
    st.download_button(
        "下载 CSV", ChartExporter.df_to_csv_bytes(target_df),
        file_name="damage_by_target.csv", mime="text/csv",
    )

# ── 数据表格 ──────────────────────────────────────────────

st.markdown("---")
st.markdown("### 📋 每场战斗详细数据")
st.dataframe(per_fight_df, use_container_width=True, hide_index=True)

with st.expander("📋 技能伤害详细数据"):
    st.dataframe(ability_df, use_container_width=True, hide_index=True)

with st.expander("📋 目标伤害详细数据"):
    st.dataframe(target_df, use_container_width=True, hide_index=True)
