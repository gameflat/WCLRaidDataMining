"""Buff 分析页面"""

import streamlit as st

from wcl_raid_tool.analysis.buffs import BuffAnalyzer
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

st.title("✨ Buff 分析")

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

# ── 步骤 1: 先获取数据发现可用 Buff ─────────────────────

st.markdown("### 🔍 发现 Buff")

if st.button("🔍 获取 Buff 数据", use_container_width=True):
    with st.spinner("正在获取 Buff 事件（可能需要一些时间）..."):
        all_buff_events = []
        progress = st.progress(0)
        for i, fight in enumerate(fights):
            events = client.get_buff_events(report.code, fight, target_id=player_id)
            all_buff_events.append({"fight": fight, "events": events})
            progress.progress((i + 1) / len(fights))

        # 发现所有 Buff
        merged = []
        for fd in all_buff_events:
            merged.extend(fd["events"])
        available_buffs_df = BuffAnalyzer.find_buffs(merged, target_id=player_id)

        set_analysis_result("buff_all_events", all_buff_events)
        set_analysis_result("buff_available", available_buffs_df)

    st.success(f"发现 {len(available_buffs_df)} 种 Buff")
    st.rerun()

available_df = st.session_state.get("wcl_analysis_results", {}).get("buff_available")
all_buff_events = st.session_state.get("wcl_analysis_results", {}).get("buff_all_events")

if available_df is None or available_df.empty:
    st.info("点击上方按钮获取 Buff 数据")
    st.stop()

# ── 步骤 2: 选择 Buff 并分析覆盖率 ──────────────────────

st.markdown("### 📊 选择 Buff 查看覆盖率")

buff_options = {row["技能名称"]: row["技能ID"] for _, row in available_df.iterrows()}

selected_buff_name = st.selectbox(
    "选择要分析的 Buff",
    options=list(buff_options.keys()),
)

if selected_buff_name:
    buff_id = buff_options[selected_buff_name]

    if st.button("📊 计算覆盖率", type="primary", use_container_width=True):
        fight_data = []
        for fd in all_buff_events:
            fight = fd["fight"]
            all_evts = fd["events"]
            filtered = [e for e in all_evts if e.ability_id == buff_id]
            fight_data.append({"fight": fight, "events": filtered})

        per_fight_df, stats = BuffAnalyzer.multi_fight_uptime(buff_id, fight_data)

        set_analysis_result("buff_per_fight_df", per_fight_df)
        set_analysis_result("buff_stats", stats)
        st.rerun()

# ── 显示结果 ──────────────────────────────────────────────

per_fight_df = st.session_state.get("wcl_analysis_results", {}).get("buff_per_fight_df")
buff_stats = st.session_state.get("wcl_analysis_results", {}).get("buff_stats")

if per_fight_df is None:
    st.info("选择 Buff 后点击「计算覆盖率」")
    st.stop()

st.markdown("---")

# 摘要指标
st.markdown("### 📊 覆盖率摘要")
if buff_stats:
    mean_pct = buff_stats.get("mean", 0)
    median_pct = buff_stats.get("median", 0)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("平均覆盖率", f"{mean_pct:.1f}%")
    with c2:
        st.metric("中位覆盖率", f"{median_pct:.1f}%")
    with c3:
        st.metric("统计战斗数", int(buff_stats.get("count", 0)))

st.markdown("---")

# 图表: 覆盖率柱状图
st.markdown(f"### 📊 Buff 覆盖率: {selected_buff_name}")
fig = ChartGenerator.buff_uptime_bar(per_fight_df)
st.plotly_chart(fig, use_container_width=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.download_button("下载 PNG", ChartExporter.to_png_bytes(fig), file_name="buff_uptime.png", mime="image/png")
with c2:
    st.download_button("下载 SVG", ChartExporter.to_svg_bytes(fig), file_name="buff_uptime.svg", mime="image/svg+xml")
with c3:
    st.download_button("下载 CSV", ChartExporter.df_to_csv_bytes(per_fight_df), file_name="buff_uptime.csv", mime="text/csv")

# 数据表格
st.markdown("### 📋 覆盖率详细数据")
st.dataframe(per_fight_df, use_container_width=True, hide_index=True)
