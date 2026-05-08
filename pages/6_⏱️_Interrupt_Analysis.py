"""打断分析页面"""

import streamlit as st

from wcl_raid_tool.analysis.interrupts import InterruptAnalyzer
from wcl_raid_tool.session_state import (
    get_client,
    get_report,
    get_selected_fights,
    get_selected_player_id,
    init_session,
    is_ready,
    set_analysis_result,
)
from wcl_raid_tool.visualization.charts import ChartGenerator
from wcl_raid_tool.visualization.export import ChartExporter

init_session()

st.title("⏱️ 打断分析")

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

if st.button("▶ 执行打断分析", type="primary", use_container_width=True):
    with st.spinner("正在获取打断事件..."):
        fight_data = []
        progress = st.progress(0)
        for i, fight in enumerate(fights):
            events = client.get_interrupt_events(report.code, fight, source_id=player_id)
            fight_data.append({"fight": fight, "events": events})
            progress.progress((i + 1) / len(fights))

        per_fight_df, stats = InterruptAnalyzer.multi_fight_summary(fight_data)

        all_events = []
        for fd in fight_data:
            all_events.extend(fd["events"])

        by_target_df = InterruptAnalyzer.interrupts_by_target(all_events, actors_dict)
        by_ability_df = InterruptAnalyzer.interrupts_by_ability(all_events)

        set_analysis_result("interrupt_per_fight_df", per_fight_df)
        set_analysis_result("interrupt_stats", stats)
        set_analysis_result("interrupt_by_target_df", by_target_df)
        set_analysis_result("interrupt_by_ability_df", by_ability_df)

    st.success("分析完成！")

# ── 显示结果 ──────────────────────────────────────────────

per_fight_df = st.session_state.get("wcl_analysis_results", {}).get("interrupt_per_fight_df")
istats = st.session_state.get("wcl_analysis_results", {}).get("interrupt_stats")
by_target_df = st.session_state.get("wcl_analysis_results", {}).get("interrupt_by_target_df")
by_ability_df = st.session_state.get("wcl_analysis_results", {}).get("interrupt_by_ability_df")

if per_fight_df is None:
    st.info("点击上方按钮开始分析")
    st.stop()

# 摘要指标
st.markdown("### 📊 摘要指标")

total_interrupts = int(istats.get("total", 0))
avg_interrupts = istats.get("mean", 0)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("总打断次数", total_interrupts)
with c2:
    st.metric("场均打断", f"{avg_interrupts:.1f}")
with c3:
    st.metric("统计战斗数", int(istats.get("count", 0)))
with c4:
    st.metric("打断目标数", len(by_target_df))

st.markdown("---")

# 图表 1: 每场战斗打断柱状图
st.markdown("### 📊 每场战斗打断次数")
fig1 = ChartGenerator.interrupt_per_fight_bar(per_fight_df)
st.plotly_chart(fig1, use_container_width=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.download_button("下载 PNG", ChartExporter.to_png_bytes(fig1), file_name="interrupts_per_fight.png", mime="image/png")
with c2:
    st.download_button("下载 SVG", ChartExporter.to_svg_bytes(fig1), file_name="interrupts_per_fight.svg", mime="image/svg+xml")
with c3:
    st.download_button("下载 CSV", ChartExporter.df_to_csv_bytes(per_fight_df), file_name="interrupts_per_fight.csv", mime="text/csv")

st.markdown("---")

# 图表 2: 被断法技能分布饼图
st.markdown("### 🍩 被断法技能分布")
fig2 = ChartGenerator.interrupt_by_ability_pie(by_ability_df)
st.plotly_chart(fig2, use_container_width=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.download_button("下载 PNG", ChartExporter.to_png_bytes(fig2), file_name="interrupts_by_ability.png", mime="image/png")
with c2:
    st.download_button("下载 SVG", ChartExporter.to_svg_bytes(fig2), file_name="interrupts_by_ability.svg", mime="image/svg+xml")
with c3:
    st.download_button("下载 CSV", ChartExporter.df_to_csv_bytes(by_ability_df), file_name="interrupts_by_ability.csv", mime="text/csv")

# 数据表格
st.markdown("---")
st.markdown("### 📋 每场战斗打断详情")
st.dataframe(per_fight_df, use_container_width=True, hide_index=True)

col_left, col_right = st.columns(2)
with col_left:
    st.markdown("#### 按目标统计")
    st.dataframe(by_target_df, use_container_width=True, hide_index=True)
with col_right:
    st.markdown("#### 按技能统计")
    st.dataframe(by_ability_df, use_container_width=True, hide_index=True)
