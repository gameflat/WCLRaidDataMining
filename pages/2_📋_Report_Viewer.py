"""战报查看页面：输入战报代码、选择战斗和玩家"""

import streamlit as st

from wcl_raid_tool.api.client import WCLAPIError
from wcl_raid_tool.models import Fight, Report
from wcl_raid_tool.session_state import (
    get_auth,
    get_client,
    get_report,
    get_selected_fights,
    get_selected_player_id,
    init_session,
    set_report,
    set_selected_fights,
    set_selected_player_id,
)

init_session()

st.title("📋 战报查看")

client = get_client()

if not client:
    st.warning("请先在 **🔑 设置** 页面配置 WCL API 凭证")
    st.stop()

# ── 输入战报代码 ──────────────────────────────────────────

with st.form("report_form"):
    col1, col2 = st.columns([3, 1])
    with col1:
        report_code = st.text_input(
            "战报代码",
            placeholder="例如: a1b2C3d4E5f6G7h8 (WCL 战报 URL 中的代码)",
            label_visibility="collapsed",
        )
    with col2:
        fetch_clicked = st.form_submit_button("🔍 获取战报", use_container_width=True)

if fetch_clicked and report_code:
    with st.spinner("正在获取战报数据..."):
        try:
            report = client.get_report(report_code.strip())
            set_report(report)
            set_selected_fights([])
            set_selected_player_id(None)
            st.success(f"成功获取战报: **{report.title}**")
            st.rerun()
        except WCLAPIError as e:
            st.error(f"获取失败: {e}")

report = get_report()

if report is None:
    st.info("请输入 WCL 战报代码以开始分析。\n\n战报代码可以从 WCL 战报 URL 中获取：`https://www.warcraftlogs.com/reports/<CODE>`")
    st.stop()

# ── 战报信息 ──────────────────────────────────────────────

st.markdown("---")
st.markdown("### 📊 战报信息")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("战报名称", report.title)
with col2:
    zone_name = report.zone.name if report.zone else "未知"
    st.metric("副本", zone_name)
with col3:
    st.metric("总战斗数", len(report.fights))

# ── 战斗选择 ──────────────────────────────────────────────

st.markdown("---")
st.markdown("### ⚔️ 选择战斗")

# 过滤出 Boss 战斗（有 encounterID 的）
boss_fights = [f for f in report.fights if f.encounter_id]
if not boss_fights:
    boss_fights = report.fights

fight_options = {f.display_name: f for f in boss_fights}
selected_fight_names = st.multiselect(
    "选择要分析的战斗（可多选，建议选择同一 Boss 的多场战斗进行对比）",
    options=list(fight_options.keys()),
    default=[list(fight_options.keys())[0]] if fight_options else [],
)

selected_fights = [fight_options[name] for name in selected_fight_names]
set_selected_fights(selected_fights)

if selected_fights:
    fight_data = []
    for f in selected_fights:
        from wcl_raid_tool.utils import format_duration_ms
        fight_data.append({
            "战斗": f.name,
            "结果": f.result,
            "用时": format_duration_ms(f.duration_ms),
            "Boss 血量": f"{f.boss_percentage:.0f}%" if f.boss_percentage else "N/A",
        })
    st.dataframe(fight_data, use_container_width=True, hide_index=True)

# ── 玩家选择 ──────────────────────────────────────────────

st.markdown("---")
st.markdown("### 🎮 选择玩家")

players = report.player_actors
player_options = {f"{p.name}-{p.server}": p for p in players if p.server}
# 也包含没有服务器的玩家
for p in players:
    key = p.display_name
    if key not in player_options:
        player_options[key] = p

if player_options:
    selected_player_name = st.selectbox(
        "选择要分析的玩家",
        options=list(player_options.keys()),
        index=None,
        placeholder="点击选择玩家...",
    )

    if selected_player_name:
        player = player_options[selected_player_name]
        set_selected_player_id(player.id)
        st.success(f"已选择玩家: **{player.display_name}** (ID: {player.id}, 职业: {player.sub_type or '未知'})")
    else:
        set_selected_player_id(None)
else:
    st.warning("该战报中没有找到玩家数据")

# ── 状态概览 ──────────────────────────────────────────────

st.markdown("---")

ready = all([
    get_auth() is not None,
    report is not None,
    len(selected_fights) > 0,
    get_selected_player_id() is not None,
])

if ready:
    st.success("✅ 准备就绪！请前往各分析页面查看详细数据和图表。")
else:
    missing = []
    if not get_auth():
        missing.append("API 凭证")
    if not report:
        missing.append("战报数据")
    if len(selected_fights) == 0:
        missing.append("战斗选择")
    if not get_selected_player_id():
        missing.append("玩家选择")
    st.info(f"还需要配置: {', '.join(missing)}")
