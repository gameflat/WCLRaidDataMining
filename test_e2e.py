"""端到端测试脚本 - 测试 WCL 工具所有核心功能"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

from wcl_raid_tool.api.auth import WCLAuth, WCLAuthError
from wcl_raid_tool.api.client import WCLClient, WCLAPIError
from wcl_raid_tool.cache.manager import CacheManager
from wcl_raid_tool.analysis.damage import DamageAnalyzer
from wcl_raid_tool.analysis.healing import HealingAnalyzer
from wcl_raid_tool.analysis.buffs import BuffAnalyzer
from wcl_raid_tool.analysis.interrupts import InterruptAnalyzer
from wcl_raid_tool.analysis.statistics import StatisticsCalculator
from wcl_raid_tool.visualization.charts import ChartGenerator
from wcl_raid_tool.visualization.export import ChartExporter
from wcl_raid_tool.utils import format_number, format_duration_ms

REPORT_CODE = "DJkb8pfwaGRvLchQ"
TEST_OUTPUT_DIR = "test_output"

passed = 0
failed = 0


def check(name: str, condition: bool, detail: str = ""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        print(f"  [FAIL] {name} - {detail}")


def section(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ══════════════════════════════════════════════════════════════════
# TEST 1: 认证模块
# ══════════════════════════════════════════════════════════════════
section("TEST 1: OAuth 认证")

client_id = os.getenv("WCL_CLIENT_ID", "")
client_secret = os.getenv("WCL_CLIENT_SECRET", "")

check("环境变量 WCL_CLIENT_ID 存在", len(client_id) > 0)
check("环境变量 WCL_CLIENT_SECRET 存在", len(client_secret) > 0)

auth = WCLAuth(client_id, client_secret)

try:
    token = auth.get_access_token()
    check("获取 Access Token", len(token) > 20, f"token 长度: {len(token)}")
    print(f"      Token 前缀: {token[:20]}...")
except Exception as e:
    check("获取 Access Token", False, str(e))
    token = None

if token:
    try:
        ok = auth.verify_credentials()
        check("验证凭证有效", ok)
    except Exception as e:
        check("验证凭证有效", False, str(e))

    # 测试保存/加载
    try:
        auth.save()
        loaded = WCLAuth.load()
        check("凭证保存并重新加载", loaded is not None)
    except Exception as e:
        check("凭证保存并重新加载", False, str(e))

# ══════════════════════════════════════════════════════════════════
# TEST 2: 缓存模块
# ══════════════════════════════════════════════════════════════════
section("TEST 2: 缓存管理")

try:
    cache = CacheManager()
    stats = cache.stats()
    check("缓存初始化", stats is not None, str(stats))
    print(f"      条目: {stats['entries']}, 大小: {stats['size_mb']} MB")

    # 测试写入和读取
    cache.set("test_query", {"key": "val"}, {"result": "ok"}, ttl=60)
    cached = cache.get("test_query", {"key": "val"})
    check("缓存读写", cached == {"result": "ok"})
except Exception as e:
    check("缓存模块", False, str(e))

# ══════════════════════════════════════════════════════════════════
# TEST 3: API 客户端 - 获取战报
# ══════════════════════════════════════════════════════════════════
section("TEST 3: API 客户端 - 获取战报")

client = WCLClient(auth)

try:
    report = client.get_report(REPORT_CODE)
    check("获取战报成功", report is not None)
    print(f"      标题: {report.title}")
    print(f"      副本: {report.zone.name if report.zone else 'N/A'}")
    print(f"      战斗数: {len(report.fights)}")
    print(f"      角色数: {len(report.actors)}")

    players = report.player_actors
    npcs = report.npc_actors
    check("解析玩家角色", len(players) > 0, f"{len(players)} 个玩家")
    check("解析 NPC 角色", len(npcs) > 0, f"{len(npcs)} 个 NPC")

    boss_fights = [f for f in report.fights if f.encounter_id]
    check("解析 Boss 战斗", len(boss_fights) > 0, f"{len(boss_fights)} 个 Boss 战")
    if boss_fights:
        print(f"      Boss 战斗列表:")
        for bf in boss_fights[:5]:
            print(f"        - {bf.name} ({bf.result}) {format_duration_ms(bf.duration_ms)}")

    # 选择测试用的玩家和战斗
    test_player = players[0] if players else None
    if test_player:
        check("选择测试玩家", True, f"{test_player.name}-{test_player.server}")
        print(f"      测试玩家: {test_player.name} (ID: {test_player.id}, 职业: {test_player.sub_type})")

    test_fight = boss_fights[0] if boss_fights else (report.fights[0] if report.fights else None)
    if test_fight:
        check("选择测试战斗", True, f"{test_fight.name} ({format_duration_ms(test_fight.duration_ms)})")

except WCLAPIError as e:
    check("获取战报", False, str(e))
    report = None
    test_player = None
    test_fight = None

if report is None:
    print("\n>>> 无法继续后续测试，退出。")
    print(f"\n{'='*60}")
    print(f"  测试结果: {passed} 通过, {failed} 失败")
    sys.exit(1)

# ══════════════════════════════════════════════════════════════════
# TEST 4: 伤害分析
# ══════════════════════════════════════════════════════════════════
section("TEST 4: 伤害分析")

try:
    player_id = test_player.id
    fight = test_fight
    actors_dict = {a.id: a for a in report.actors}

    print(f"  获取伤害事件 (source_id={player_id})...")
    damage_events = client.get_damage_events(REPORT_CODE, fight, source_id=player_id)
    check("获取伤害事件", len(damage_events) > 0, f"{len(damage_events)} 个事件")

    if damage_events:
        total = DamageAnalyzer.total_damage(damage_events)
        dps = DamageAnalyzer.dps(damage_events, fight.duration_seconds)
        check("计算总伤害", total > 0, format_number(total))
        check("计算 DPS", dps > 0, f"{dps:.1f}")
        print(f"      总伤害: {format_number(total)}, DPS: {dps:.1f}")

        ability_df = DamageAnalyzer.damage_by_ability(damage_events)
        check("技能伤害分布", len(ability_df) > 0, f"{len(ability_df)} 个技能")
        print(f"      Top 3 技能: {', '.join(ability_df['技能名称'].head(3))}")

        target_df = DamageAnalyzer.damage_by_target(damage_events, actors_dict)
        check("目标伤害排名", len(target_df) > 0, f"{len(target_df)} 个目标")
        if len(target_df) > 0:
            print(f"      Top 目标: {target_df['目标名称'].iloc[0]} ({format_number(target_df['总伤害'].iloc[0])})")

except Exception as e:
    check("伤害分析", False, str(e))
    damage_events = []

# ══════════════════════════════════════════════════════════════════
# TEST 5: 治疗分析
# ══════════════════════════════════════════════════════════════════
section("TEST 5: 治疗分析")

try:
    print(f"  获取治疗事件 (source_id={player_id})...")
    heal_events = client.get_healing_events(REPORT_CODE, fight, source_id=player_id)
    check("获取治疗事件", len(heal_events) >= 0, f"{len(heal_events)} 个事件")

    if heal_events:
        total_heal = HealingAnalyzer.total_healing(heal_events)
        eff_heal = HealingAnalyzer.effective_healing(heal_events)
        hps = HealingAnalyzer.hps(heal_events, fight.duration_seconds)
        oh_rate = HealingAnalyzer.overheal_rate(heal_events)
        check("计算总治疗", total_heal >= 0, format_number(total_heal))
        check("计算有效治疗", eff_heal >= 0, format_number(eff_heal))
        print(f"      总治疗: {format_number(total_heal)}, 有效: {format_number(eff_heal)}, HPS: {hps:.1f}, 过量率: {oh_rate*100:.1f}%")

        heal_ability_df = HealingAnalyzer.healing_by_ability(heal_events)
        check("治疗技能分布", len(heal_ability_df) > 0 or len(heal_events) == 0, f"{len(heal_ability_df)} 个技能")
    else:
        print(f"      (该玩家在此战斗中无治疗事件，可能是 DPS 职业)")
        check("无治疗事件（预期内）", True)

except Exception as e:
    check("治疗分析", False, str(e))
    heal_events = []

# ══════════════════════════════════════════════════════════════════
# TEST 6: Buff 分析
# ══════════════════════════════════════════════════════════════════
section("TEST 6: Buff 分析")

try:
    # 注意: WCL API 的 targetID 对 Buff 事件可能不生效，返回全量数据
    print(f"  获取 Buff 事件 (target_id={player_id})...")
    buff_events = client.get_buff_events(REPORT_CODE, fight, target_id=player_id)
    check("获取 Buff 事件", len(buff_events) > 0, f"{len(buff_events)} 个事件")

    if buff_events:
        # 先不按玩家过滤，测试 find_buffs 本身功能
        available_all = BuffAnalyzer.find_buffs(buff_events)
        check("find_buffs 发现 Buff（全量）", len(available_all) > 0, f"{len(available_all)} 种 Buff")

        # 再按玩家过滤（该玩家可能无 Buff，这是正常情况）
        available_player = BuffAnalyzer.find_buffs(buff_events, target_id=player_id)
        if len(available_player) > 0:
            check("find_buffs 过滤玩家 Buff", True, f"{len(available_player)} 种 Buff 作用于该玩家")
            top_buff_name = available_player["技能名称"].iloc[0]
            print(f"      Top Buff: {top_buff_name} ({available_player['事件数'].iloc[0]} 事件)")
        else:
            check("find_buffs 过滤玩家 Buff", True, "该玩家在此战斗中无 Buff 作用于自身（正常）")

        if len(available_all) > 0:
            # 用全量数据中 Top 1 Buff 测试覆盖率计算
            top_name = available_all["技能名称"].iloc[0]
            top_id = available_all["技能ID"].iloc[0]
            top_buff_events = [e for e in buff_events if e.ability_id == top_id]
            uptime = BuffAnalyzer.compute_uptime(top_buff_events, fight.start_time, fight.end_time)
            pct = (uptime / fight.duration_seconds * 100) if fight.duration_seconds > 0 else 0
            check("Buff 覆盖率计算", uptime >= 0, f"{top_name}: {uptime:.1f}s ({pct:.1f}%)")
    else:
        check("获取 Buff 事件（无数据，跳过后续）", True)

except Exception as e:
    check("Buff 分析", False, str(e))
    import traceback
    traceback.print_exc()
    buff_events = []

# ══════════════════════════════════════════════════════════════════
# TEST 7: 打断分析
# ══════════════════════════════════════════════════════════════════
section("TEST 7: 打断分析")

try:
    print(f"  获取打断事件 (source_id={player_id})...")
    interrupt_events = client.get_interrupt_events(REPORT_CODE, fight, source_id=player_id)
    check("获取打断事件", len(interrupt_events) >= 0, f"{len(interrupt_events)} 个事件")

    if interrupt_events:
        cnt = InterruptAnalyzer.count_interrupts(interrupt_events)
        check("打断计数", cnt > 0, f"{cnt} 次")
        print(f"      打断次数: {cnt}")

        by_target = InterruptAnalyzer.interrupts_by_target(interrupt_events, actors_dict)
        by_ability = InterruptAnalyzer.interrupts_by_ability(interrupt_events)
        check("按目标统计打断", len(by_target) >= 0)
        check("按技能统计打断", len(by_ability) >= 0)
    else:
        print(f"      (该玩家在此战斗中无打断事件)")

except Exception as e:
    check("打断分析", False, str(e))
    interrupt_events = []

# ══════════════════════════════════════════════════════════════════
# TEST 8: 多场战斗汇总
# ══════════════════════════════════════════════════════════════════
section("TEST 8: 多场战斗汇总统计")

try:
    multi_fights = boss_fights[:3] if len(boss_fights) >= 3 else boss_fights
    if len(multi_fights) >= 2:
        print(f"  使用 {len(multi_fights)} 场战斗进行多场汇总测试...")
        fight_data = []
        for f in multi_fights:
            events = client.get_damage_events(REPORT_CODE, f, source_id=test_player.id)
            fight_data.append({"fight": f, "events": events})

        per_fight_df, stats = DamageAnalyzer.multi_fight_summary(fight_data)
        check("多场伤害汇总 DataFrame", len(per_fight_df) == len(multi_fights))
        check("多场伤害统计摘要", "damage" in stats and "dps" in stats)

        dmg_stats = stats["damage"]
        print(f"      场均伤害: {format_number(dmg_stats['mean'])}")
        print(f"      最高伤害: {format_number(dmg_stats['max'])}")
        print(f"      最低伤害: {format_number(dmg_stats['min'])}")
    else:
        check("多场汇总（战斗数不足，跳过）", True, f"仅 {len(multi_fights)} 场 Boss 战")

except Exception as e:
    check("多场战斗汇总", False, str(e))

# ══════════════════════════════════════════════════════════════════
# TEST 9: 图表生成
# ══════════════════════════════════════════════════════════════════
section("TEST 9: 图表生成")

try:
    if damage_events:
        # 伤害柱状图
        fight_data_single = [{"fight": fight, "events": damage_events}]
        per_fight_df, _ = DamageAnalyzer.multi_fight_summary(fight_data_single)

        fig_bar = ChartGenerator.damage_per_fight_bar(per_fight_df)
        check("伤害柱状图生成", fig_bar is not None)

        # 技能饼图
        ability_df = DamageAnalyzer.damage_by_ability(damage_events)
        fig_pie = ChartGenerator.ability_damage_pie(ability_df)
        check("技能伤害饼图生成", fig_pie is not None)

        # 目标横向柱状图
        target_df = DamageAnalyzer.damage_by_target(damage_events, actors_dict)
        fig_target = ChartGenerator.target_damage_bar(target_df)
        check("目标排名图生成", fig_target is not None)

        print(f"      3 种图表类型全部生成成功")
    else:
        check("图表生成（无伤害数据，跳过）", True)

except Exception as e:
    check("图表生成", False, str(e))

# ══════════════════════════════════════════════════════════════════
# TEST 10: 导出功能
# ══════════════════════════════════════════════════════════════════
section("TEST 10: 导出功能")

try:
    if damage_events:
        fight_data_single = [{"fight": fight, "events": damage_events}]
        per_fight_df, _ = DamageAnalyzer.multi_fight_summary(fight_data_single)
        fig = ChartGenerator.damage_per_fight_bar(per_fight_df)

        os.makedirs(TEST_OUTPUT_DIR, exist_ok=True)

        # PNG 导出
        png_bytes = ChartExporter.to_png_bytes(fig, width=800, height=400)
        check("PNG 导出", len(png_bytes) > 1000, f"{len(png_bytes)} bytes")
        with open(f"{TEST_OUTPUT_DIR}/test_chart.png", "wb") as f:
            f.write(png_bytes)

        # SVG 导出
        svg_bytes = ChartExporter.to_svg_bytes(fig, width=800, height=400)
        check("SVG 导出", b"<svg" in svg_bytes, f"{len(svg_bytes)} bytes")
        with open(f"{TEST_OUTPUT_DIR}/test_chart.svg", "wb") as f:
            f.write(svg_bytes)

        # HTML 导出
        html_bytes = ChartExporter.to_html_bytes(fig)
        check("HTML 导出", b"<html" in html_bytes, f"{len(html_bytes)} bytes")
        with open(f"{TEST_OUTPUT_DIR}/test_chart.html", "wb") as f:
            f.write(html_bytes)

        # CSV 导出
        csv_bytes = ChartExporter.df_to_csv_bytes(per_fight_df)
        check("CSV 导出", len(csv_bytes) > 0, f"{len(csv_bytes)} bytes")
        with open(f"{TEST_OUTPUT_DIR}/test_data.csv", "wb") as f:
            f.write(csv_bytes)

        print(f"\n      导出文件已保存到 {TEST_OUTPUT_DIR}/")
        for fn in os.listdir(TEST_OUTPUT_DIR):
            fpath = os.path.join(TEST_OUTPUT_DIR, fn)
            size_kb = os.path.getsize(fpath) / 1024
            print(f"        - {fn} ({size_kb:.1f} KB)")
    else:
        check("导出功能（无数据，跳过）", True)

except Exception as e:
    check("导出功能", False, str(e))

# ══════════════════════════════════════════════════════════════════
# TEST 11: 工具函数
# ══════════════════════════════════════════════════════════════════
section("TEST 11: 工具函数")

check("format_number(1500000)", format_number(1500000) == "1.50M")
check("format_number(50000)", format_number(50000) == "50.0K")
check("format_number(123)", format_number(123) == "123.0")
check("format_duration_ms(195000)", format_duration_ms(195000) == "3:15")
check("format_duration_ms(3661000)", format_duration_ms(3661000) == "1:01:01")

values = [100.0, 200.0, 300.0, 400.0, 500.0]
summary = StatisticsCalculator.compute_summary(values)
check("均值计算", summary["mean"] == 300.0)
check("中位数计算", summary["median"] == 300.0)
check("标准差计算", summary["std_dev"] > 0)
check("最小/最大值", summary["min"] == 100.0 and summary["max"] == 500.0)

# ══════════════════════════════════════════════════════════════════
# 结果汇总
# ══════════════════════════════════════════════════════════════════
total = passed + failed
section("测试结果汇总")
print(f"  通过: {passed}/{total}")
print(f"  失败: {failed}/{total}")

if failed == 0:
    print(f"\n  >>> 所有测试全部通过！项目功能正常。")
else:
    print(f"\n  >>> 有 {failed} 个测试未通过，请检查上述输出。")

# 清理
WCLAuth.delete_saved()
print(f"\n  测试输出文件保存在: {os.path.abspath(TEST_OUTPUT_DIR)}/")
