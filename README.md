# WCL Raid Data Mining Tool ⚔️

基于 Warcraft Logs API 的团队战斗日志深度分析工具。提供多场战斗的伤害/治疗/Buff/打断统计分析，以及交互式图表可视化与数据导出。

## 功能特性

- **伤害分析**: 多场战斗平均伤害、DPS 趋势、技能伤害分布、敌方目标伤害排名
- **治疗分析**: 多场战斗治疗统计、HPS、技能分布、过量治疗率
- **Buff 分析**: Buff 覆盖率计算、多场对比、自动发现可用 Buff
- **打断分析**: 打断次数统计、按目标/技能分布
- **可视化图表**: 柱状图、饼图、折线图（Plotly 交互式图表）
- **数据导出**: 图表导出为 PNG / SVG / HTML，数据导出为 CSV

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 获取 WCL API 凭证

前往 [Warcraft Logs API Clients](https://www.warcraftlogs.com/api/clients/) 注册一个应用，获取 Client ID 和 Client Secret。

### 3. 启动工具

```bash
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`。

### 4. 使用流程

1. 在 **设置** 页面输入 API 凭证
2. 在 **战报查看** 页面输入 WCL 战报代码（从 URL 中获取，如 `https://www.warcraftlogs.com/reports/<CODE>`）
3. 选择要分析的战斗和玩家
4. 进入各分析页面查看数据和图表

### 环境变量（可选）

在项目根目录创建 `.env` 文件：

```
WCL_CLIENT_ID=your_client_id
WCL_CLIENT_SECRET=your_client_secret
```

## 项目结构

```
WCLRaidDataMining/
├── app.py                         # Streamlit 入口
├── pages/                         # 分析页面
│   ├── 1_🔑_Settings.py           # API 凭证管理
│   ├── 2_📋_Report_Viewer.py      # 战报/战斗/玩家选择
│   ├── 3_⚔️_Damage_Analysis.py    # 伤害分析
│   ├── 4_💚_Healing_Analysis.py   # 治疗分析
│   ├── 5_✨_Buff_Analysis.py      # Buff 分析
│   └── 6_⏱️_Interrupt_Analysis.py # 打断分析
├── wcl_raid_tool/                 # 核心库
│   ├── api/                       # WCL API 客户端
│   │   ├── auth.py                # OAuth 2.0 认证
│   │   ├── client.py              # GraphQL 客户端
│   │   └── queries.py             # GraphQL 查询模板
│   ├── models/                    # Pydantic 数据模型
│   ├── analysis/                  # 分析引擎
│   │   ├── damage.py              # 伤害分析器
│   │   ├── healing.py             # 治疗分析器
│   │   ├── buffs.py               # Buff 分析器
│   │   ├── interrupts.py          # 打断分析器
│   │   └── statistics.py          # 统计计算器
│   ├── visualization/             # 可视化
│   │   ├── charts.py              # Plotly 图表生成
│   │   └── export.py              # 图表/数据导出
│   └── cache/                     # 缓存管理
│       └── manager.py             # 磁盘缓存
├── requirements.txt
└── pyproject.toml
```

## 技术栈

| 组件 | 技术 |
|------|------|
| UI 框架 | Streamlit |
| 图表 | Plotly + Kaleido |
| HTTP 客户端 | httpx |
| 数据模型 | Pydantic v2 |
| 数据处理 | pandas |
| 缓存 | diskcache |
| 认证 | WCL OAuth 2.0 (Client Credentials) |

## 缓存说明

API 响应会缓存到 `~/.wcl_raid_tool/cache/` 目录：
- 战报元数据缓存 1 小时
- 事件数据缓存 24 小时

可在设置页面清除缓存。
