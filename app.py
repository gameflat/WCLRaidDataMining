"""WCL Raid Data Mining Tool - 首页入口"""

import streamlit as st

st.set_page_config(
    page_title="WCL 团队数据分析工具",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from wcl_raid_tool.session_state import init_session

init_session()

st.title("⚔️ WCL 团队数据分析工具")
st.markdown("### 基于 Warcraft Logs API 的战斗日志深度分析")

st.markdown("---")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("#### 📊 统计分析")
    st.markdown("""
    - 多场战斗平均伤害 / 治疗统计
    - 敌方单位伤害排名分析
    - Buff 持续时间统计
    - 打断次数统计
    - 死亡事件分析
    """)

with col2:
    st.markdown("#### 📈 可视化图表")
    st.markdown("""
    - 柱状图 / 饼图 / 折线图
    - 交互式 Plotly 图表
    - 悬停查看详细数据
    - 自动生成摘要指标
    """)

with col3:
    st.markdown("#### 💾 数据导出")
    st.markdown("""
    - 图表导出为 PNG / SVG
    - 交互式 HTML 导出
    - 分析数据导出为 CSV
    - 一键下载所有结果
    """)

st.markdown("---")

st.markdown("""
### 🚀 快速开始

1. 前往 **🔑 设置** 页面配置 WCL API 凭证
2. 在 **📋 战报查看** 页面输入战报代码并选择玩家
3. 进入各分析页面查看详细数据和图表
""")

st.info(
    "**WCL API 凭证获取方法**: "
    "前往 [Warcraft Logs API Clients](https://www.warcraftlogs.com/api/clients/) "
    "注册一个应用即可获得 Client ID 和 Client Secret。"
)
