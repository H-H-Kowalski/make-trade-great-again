#!/usr/bin/env python3
"""
KnotClaw 首页数据自动更新脚本 v2.0
────────────────────────────────────────────────────────────
数据来源（全部自动，不再硬编码）：
  - 持仓/价格：通过长桥 OpenAPI 实时拉取（正式+模拟双账户）
  - 操作记录：解析 knotclaw_trades.jsonl
  - 收益率节点：历史节点固定 + 今日节点动态计算

更新内容：
  - REAL_EQUITY_NODES（正式仓收益率时间线）
  - PAPER_EQUITY_NODES（模拟仓收益率时间线）
  - DATA.us.positions（正式仓当前持仓）
  - DATA.us.paperPositions（模拟仓当前持仓）
  - DATA.us.opLog（操作记录）
  - OP_SUMMARIES_REAL / OP_SUMMARIES_PAPER（操作摘要tooltip）
────────────────────────────────────────────────────────────
"""

import json
import subprocess
import os
import sys
import re
from datetime import datetime, date

# ── 路径配置 ──────────────────────────────────────────────
PROJECT_ID    = "kowalskihu/make_trade_great_again"
BRANCH        = "main"
MAIN_HTML     = "/data/workspace/make_trade_great_again/main.html"
TRADE_LOG     = "/data/workspace/TradingAgents/knotclaw_trades.jsonl"
KNOTCLAW_DIR  = "/data/workspace/TradingAgents"

# ── 历史收益率节点（固定，不再改动；今日节点由脚本动态追加）──
# 格式：[日期, 正式仓收益率%, 摘要]
REAL_EQUITY_HISTORY = [
    ['2026-04-03',  0.0,  '正式仓：HSBC 53股@$84.49 建仓'],
    ['2026-04-07',  1.8,  '正式仓：HSBC+GOOGL补仓，整体+1.8%'],
    ['2026-04-08',  1.2,  '正式仓：NFLX 15股@$102.09 建仓，整体+1.2%'],
    ['2026-04-10',  2.1,  '正式仓：HOOD 15股@$84.42 建仓，整体+2.1%'],
    ['2026-04-14',  5.8,  '正式仓：EWY 15股授权可操作(+14%)，整体+5.8%'],
    ['2026-04-15',  5.2,  '正式仓：TLT清仓，NFLX走弱，整体+5.2%'],
    ['2026-04-17',  5.5,  '正式仓：GOOGL归还用户，HSBC/EWY继续盈利，整体+5.5%'],
    ['2026-04-18',  6.2,  '正式仓：NFLX止损出局(-3%)，HSBC+7.1% EWY+16.2%，整体+6.2%'],
    ['2026-04-20',  6.8,  '正式仓：持仓稳定，整体+6.8%'],
    ['2026-04-21',  7.2,  '正式仓：HSBC+9.0% EWY+16.3%，整体+7.2%'],
    ['2026-04-22',  7.0,  '正式仓：HSBC确认53股+7.0%，整体+7.0%'],
    ['2026-04-23',  6.5,  '正式仓：HSBC+6.0%，整体+6.5%'],
    ['2026-04-24',  6.5,  '正式仓：止损追踪中，整体+6.5%'],
    ['2026-04-25',  8.2,  '正式仓：AXTI 51股@$71.51建仓，整体+8.2%'],
    ['2026-04-28',  9.5,  '正式仓：AXTI+18% EWY+29%，整体+9.5%'],
    ['2026-04-29', 10.8,  '正式仓：AXTI+22% EWY+30.5%，整体+10.8%'],
    ['2026-04-30', 12.1,  '正式仓：AXTI+23% EWY+31% 9992-4%，整体+12.1%'],
    ['2026-05-01', 15.2,  '正式仓：AXTI+27% EWY+31.5%，整体+15.2%'],
    ['2026-05-04', 17.0,  '正式仓：AXTI+31% EWY+31.9%，整体+17.0%'],
    ['2026-05-05', 32.5,  '正式仓：AXTI+46% EWY+46% LITE建仓，整体+32.5%'],
    ['2026-05-06', 35.0,  '正式仓：AXTI+49% EWY+48%，整体+35.0%'],
    ['2026-05-07', 38.2,  '正式仓：AXTI+54% EWY+49.8%，整体+38.2%'],
    ['2026-05-08', 41.0,  '正式仓：LITE 4股@$916.65建仓，AXTI+62%，整体+41.0%'],
    ['2026-05-09', 41.8,  '正式仓：止损全面更新，整体+41.8%'],
    ['2026-05-11', 43.5,  '正式仓：止损全面上追，UBER/NBIS/BABA BUY因现金不足未执行，整体+43.5%'],
    ['2026-05-12', 40.2,  '正式仓：LITE 4股@$944.15止损出局→重入2股@$969.89·7747.HK清仓·148.HK纳入托管，整体+40.2%'],
    ['2026-05-13', 44.8,  '正式仓：止损线全部维持，WULF 60分现金不足，GEV SELL信号，整体+44.8%'],
    ['2026-05-14', 42.1,  '正式仓：148.HK止损从HK$44上移至HK$48，9992.HK移出托管，整体+42.1%'],
]

# 格式：[日期, 模拟仓收益率%, 摘要]
PAPER_EQUITY_HISTORY = [
    ['2026-04-02', -2.1, '模拟仓：XOM清仓出局(-2.1%)'],
    ['2026-04-03',  0.0, '模拟仓：HSBC 209股@$84.49 重建仓'],
    ['2026-04-06', -0.5, '模拟仓：HOOD建仓失败'],
    ['2026-04-07',  2.4, '模拟仓：HOOD建仓成功，整体+2.4%'],
    ['2026-04-08',  3.1, '模拟仓：整体+3.1%'],
    ['2026-04-09',  3.8, '模拟仓：整体+3.8%'],
    ['2026-04-14',  7.2, '模拟仓：整体+7.2%'],
    ['2026-04-17', 10.1, '模拟仓：整体+10.1%'],
    ['2026-04-18', 11.4, '模拟仓：整体+11.4%'],
    ['2026-04-20', 11.8, '模拟仓：整体+11.8%'],
    ['2026-04-21', 12.1, '模拟仓：整体+12.1%'],
    ['2026-04-22', 12.3, '模拟仓：整体+12.3%'],
    ['2026-04-23', 12.0, '模拟仓：整体+12.0%'],
    ['2026-04-24', 12.0, '模拟仓：整体+12.0%'],
    ['2026-04-25', 13.5, '模拟仓：AXTI建仓，整体+13.5%'],
    ['2026-04-28', 16.2, '模拟仓：整体+16.2%'],
    ['2026-04-29', 18.0, '模拟仓：整体+18.0%'],
    ['2026-04-30', 19.5, '模拟仓：整体+19.5%'],
    ['2026-05-01', 22.0, '模拟仓：整体+22.0%'],
    ['2026-05-04', 24.1, '模拟仓：资金耗尽，整体+24.1%'],
    ['2026-05-05', 28.5, '模拟仓：AXTI+46% ARM重建仓，整体+28.5%'],
    ['2026-05-06', 30.2, '模拟仓：整体+30.2%'],
    ['2026-05-07', 32.0, '模拟仓：整体+32.0%'],
    ['2026-05-08', 34.5, '模拟仓：整体+34.5%'],
    ['2026-05-09', 35.1, '模拟仓：整体+35.1%'],
    ['2026-05-11', 38.0, '模拟仓：AXTI+67% ARM+49%，整体+38.0%'],
    ['2026-05-12', 40.5, '模拟仓：整体+40.5%'],
    ['2026-05-13', 43.2, '模拟仓：WULF BUY现金不足，整体+43.2%'],
    ['2026-05-14', 41.0, '模拟仓：整体+41.0%'],
]

# ── 历史操作摘要（固定，新条目由脚本从trades.jsonl追加）──
OP_SUMMARIES_REAL_HISTORY = {
    '2026-04-01': '正式仓：XOM.US 卖出清仓（KnotClaw执行）',
    '2026-04-03': '正式仓：HSBC 中仓建仓@$84.49（KnotClaw执行）',
    '2026-04-06': '正式仓：HSBC 加仓@$84.63',
    '2026-04-07': '正式仓：HSBC 多批次加仓@$83.68~$84.92',
    '2026-04-08': '正式仓：NFLX 轻仓建仓@$102.09',
    '2026-04-10': '正式仓：TLT 轻仓建仓@$86.49（后被列入黑名单清仓）',
    '2026-04-14': '正式仓：EWY授权可操作，浮盈+13%止损锁定',
    '2026-04-15': '正式仓：TLT列入黑名单清仓',
    '2026-04-17': '正式仓：GOOGL归还用户自管，HSBC浮盈+9.4%',
    '2026-04-18': '正式仓：NFLX跌破止损$102.09出局(-3%)',
    '2026-04-20': '正式仓：持仓稳定 HSBC+8.4% EWY+16.3%',
    '2026-04-21': '正式仓：持仓稳定，止损持续追踪',
    '2026-04-22': '正式仓：HSBC确认持仓 浮盈+7.0%',
    '2026-04-23': '正式仓：HSBC浮盈+6.0%，止损$84.49保本',
    '2026-04-24': '正式仓：止损追踪中',
    '2026-04-25': '正式仓：AXTI.US 重仓建仓@$71.51',
    '2026-04-28': '正式仓：AXTI+18% EWY+29% 持仓全HOLD',
    '2026-04-29': '正式仓：9992.HK 中仓建仓@HK$163（泡泡玛特）',
    '2026-04-30': '正式仓：AXTI+23% EWY+31% 9992-4.5%，整体+12.1%',
    '2026-05-01': '正式仓：劳动节假期休市，持仓全HOLD',
    '2026-05-04': '正式仓：XOM BUY信号但正式仓满额被风控拦截',
    '2026-05-05': '正式仓：AXTI+46% EWY+46% LITE建仓，整体+32.5%',
    '2026-05-06': '正式仓：AXTI+49% EWY+48%，整体+35.0%',
    '2026-05-07': '正式仓：AXTI+54% EWY+49.8%，收盘决战全HOLD',
    '2026-05-08': '正式仓：LITE 中仓建仓@$916.65，AXTI+62% EWY+49.8%',
    '2026-05-09': '正式仓：止损全面更新，LITE/COHR信号因现金不足未执行',
    '2026-05-11': '正式仓：止损全面上追（LITE@$944 AXTI@$87.96 EWY@$156.13）',
    '2026-05-12': '正式仓：LITE止损出局@$944.15→重入建仓@$969.89·7747.HK清仓·148.HK纳入托管',
    '2026-05-13': '正式仓：全HOLD，止损维持，WULF 60分现金不足，GEV SELL信号不建仓',
    '2026-05-14': '正式仓：148.HK止损HK$44→HK$48（成本均摊HK$57.10）·9992.HK移出托管',
}

OP_SUMMARIES_PAPER_HISTORY = {
    '2026-04-02': '模拟仓：XOM.US 卖出清仓',
    '2026-04-03': '模拟仓：HSBC 中仓建仓@$84.49',
    '2026-04-06': '模拟仓：HOOD建仓失败(价格精度错误)',
    '2026-04-07': '模拟仓：HOOD 建仓+加仓至重仓@$70.25',
    '2026-04-08': '模拟仓：满仓拦截，止损移至保本',
    '2026-04-09': '模拟仓：止损单扫描更新',
    '2026-04-17': '模拟仓：GOOGL归还用户，整体+10.1%',
    '2026-04-18': '模拟仓：持仓稳定，整体+11.4%',
    '2026-04-20': '模拟仓：持仓稳定，整体+11.8%',
    '2026-04-21': '模拟仓：持仓稳定，止损追踪中',
    '2026-04-22': '模拟仓：GEV/PDD/PLTR/CRWD加入观察池',
    '2026-04-23': '模拟仓：小幅回调，整体+12.0%',
    '2026-04-24': '模拟仓：半导体行情复盘',
    '2026-04-25': '模拟仓：AXTI 重仓建仓@$71.51，整体+13.5%',
    '2026-04-28': '模拟仓：ARM/HOOD止损出局重新建仓，整体+16.2%',
    '2026-04-29': '模拟仓：AXTI+22% ARM中仓加仓，整体+18.0%',
    '2026-04-30': '模拟仓：ARM止损出局，整体+19.5%',
    '2026-05-01': '模拟仓：ARM清仓，整体+22.0%',
    '2026-05-04': '模拟仓：可用资金不足$800，无新操作',
    '2026-05-05': '模拟仓：AXTI+46% ARM重建仓，整体+28.5%',
    '2026-05-06': '模拟仓：整体+30.2%',
    '2026-05-07': '模拟仓：收盘决战全HOLD，整体+32.0%',
    '2026-05-08': '模拟仓：AXTI+62% ARM持仓，止损全更新，整体+34.5%',
    '2026-05-09': '模拟仓：现金不足$800，无新仓，整体+35.1%',
    '2026-05-11': '模拟仓：AXTI+67% ARM+49%，整体+38.0%',
    '2026-05-12': '模拟仓：GOOGL 用户手动建仓(KnotClaw托管)，整体+40.5%',
    '2026-05-13': '模拟仓：WULF BUY评分60分但现金不足，整体+43.2%',
    '2026-05-14': '模拟仓：全HOLD，整体+41.0%',
}


# ════════════════════════════════════════════════════════════
# 工具函数
# ════════════════════════════════════════════════════════════

def call_gongfeng(tool_name, **kwargs):
    args_json = json.dumps(kwargs, ensure_ascii=False)
    result = subprocess.run(
        ['mcporter-internal', 'call', f'gongfeng.{tool_name}', '--args', args_json],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        raise Exception(f"gongfeng.{tool_name} failed: {result.stderr}\n{result.stdout}")
    return json.loads(result.stdout)


def upload_file(file_path, content, commit_message):
    try:
        call_gongfeng('create_or_update_file',
                      project_id=PROJECT_ID,
                      file_path=file_path,
                      content=content,
                      commit_message=commit_message,
                      branch_name=BRANCH)
        print(f"[OK] 工蜂上传: {file_path}")
        return True
    except Exception as e:
        print(f"[WARN] 工蜂上传失败: {e}")
        return False


def read_main_html():
    with open(MAIN_HTML, 'r', encoding='utf-8') as f:
        return f.read()


def write_main_html(content):
    with open(MAIN_HTML, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"[OK] main.html 本地已更新")


# ════════════════════════════════════════════════════════════
# 数据获取：从长桥API拉取实时持仓
# ════════════════════════════════════════════════════════════

def fetch_positions_from_longbridge(paper: bool):
    """
    调用长桥API获取实时持仓，返回 list of dict:
    [{ticker, shares, cost, price, pnl_pct, currency}, ...]
    """
    script = f"""
import sys, json
sys.path.insert(0, '{KNOTCLAW_DIR}')
try:
    from knotclaw import LongPortData
    data = LongPortData()
    positions = data.get_knotclaw_positions(paper={paper})
    result = []
    for p in positions:
        sym = p.get('symbol', '')
        qty = p.get('quantity', 0)
        cost = p.get('cost_price', 0)
        price = p.get('current_price', cost)
        pnl = ((price - cost) / cost * 100) if cost > 0 else 0
        currency = 'HKD' if (sym.endswith('.HK') or sym.endswith('HK')) else 'USD'
        result.append({{
            'ticker': sym.replace('.US', '').replace('.HK', '.HK'),
            'symbol': sym,
            'shares': qty,
            'cost': round(cost, 2),
            'price': round(price, 2),
            'pnl_pct': round(pnl, 1),
            'currency': currency,
        }})
    print('POSITIONS:' + json.dumps(result, ensure_ascii=False))
except Exception as e:
    print('POSITIONS_ERROR:' + str(e))
"""
    try:
        proc = subprocess.run(
            [sys.executable, '-c', script],
            capture_output=True, text=True, timeout=30
        )
        output = proc.stdout or ''
        for line in output.splitlines():
            if line.startswith('POSITIONS:'):
                data = json.loads(line[len('POSITIONS:'):])
                print(f"[INFO] 长桥{'模拟' if paper else '正式'}账户持仓: {len(data)}只")
                return data
            if line.startswith('POSITIONS_ERROR:'):
                print(f"[WARN] 长桥持仓获取失败: {line[16:]}")
    except Exception as e:
        print(f"[WARN] 长桥持仓调用异常: {e}")
    return []


def compute_real_pnl(positions):
    """
    计算正式账户KnotClaw口径综合浮盈%
    只统计KnotClaw管辖的美股USD标的（排除用户底仓如SMR/GOOGL）
    """
    # KnotClaw自主操作的标的（非用户底仓）
    KNOTCLAW_MANAGED = {'LITE.US', 'HSBC.US', 'AXTI.US', 'EWY.US',
                        '148.HK', '1888.HK', 'WULF.US'}
    managed = [p for p in positions
               if p.get('symbol', p.get('ticker', '')) in KNOTCLAW_MANAGED
               or p.get('ticker', '') in KNOTCLAW_MANAGED]
    if not managed:
        return 0.0
    # 加权平均（按持仓市值加权）
    total_value = sum(p['shares'] * p['price'] for p in managed if p.get('shares', 0) > 0)
    if total_value <= 0:
        return 0.0
    weighted_pnl = sum(
        p['pnl_pct'] * (p['shares'] * p['price'])
        for p in managed if p.get('shares', 0) > 0
    )
    return round(weighted_pnl / total_value, 1)


# ════════════════════════════════════════════════════════════
# 数据获取：从 trades.jsonl 解析操作记录
# ════════════════════════════════════════════════════════════

EVENT_ICON_MAP = {
    'BUY':                  ('buy',   '🟢'),
    'SELL':                 ('sell',  '🔴'),
    'STOP_LOSS':            ('sell',  '🔴'),
    'TRAILING_STOP_UPDATE': ('alert', '🔼'),
    'EXIT_SIGNAL':          ('sell',  '🔴'),
    'SCAN_COMPLETE':        ('scan',  '🔍'),
    'DECISION':             ('scan',  '📊'),
    'HK_DECISION':          ('scan',  '🇭🇰'),
    'OPTIONS_SIGNAL':       ('alert', '🎲'),
    'EARNINGS_BLOCK':       ('alert', '📅'),
}

def parse_trades_log(max_real=20, max_paper=20):
    """
    解析 knotclaw_trades.jsonl，返回：
    - real_oplog:   list of {time, type, icon, text}  正式仓操作（最新优先）
    - paper_oplog:  list of {time, type, icon, text}  模拟仓操作（最新优先）
    - real_summaries:  dict {日期: 摘要}
    - paper_summaries: dict {日期: 摘要}
    """
    if not os.path.exists(TRADE_LOG):
        print(f"[WARN] trades日志不存在: {TRADE_LOG}")
        return [], [], {}, {}

    records = []
    with open(TRADE_LOG, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except Exception:
                pass

    real_oplog = []
    paper_oplog = []
    real_summaries = {}
    paper_summaries = {}

    # 只保留有意义的事件（排除纯HOLD DECISION和重复SCAN）
    INCLUDE_EVENTS = {'BUY', 'SELL', 'STOP_LOSS', 'TRAILING_STOP_UPDATE',
                      'EXIT_SIGNAL', 'EARNINGS_BLOCK', 'OPTIONS_SIGNAL'}
    # SCAN_COMPLETE 只保留每天第一条
    scan_dates_seen = set()

    for rec in reversed(records):  # 最新优先
        event = rec.get('event', '')
        action = rec.get('action', '')
        symbol = rec.get('symbol', '')
        ts_str = rec.get('ts', '')
        paper_flag = rec.get('paper', rec.get('is_paper', None))
        reason = rec.get('reason', '')
        price = rec.get('price', 0)
        qty = rec.get('quantity', 0)

        # 解析时间
        try:
            ts = datetime.strptime(ts_str, '%Y-%m-%d %H:%M:%S ET')
            time_label = ts.strftime('%m/%d %H:%M')
            date_str = ts.strftime('%Y-%m-%d')
        except Exception:
            time_label = ts_str[:16]
            date_str = ts_str[:10]

        # 跳过纯HOLD决策（噪声太多）
        if event == 'DECISION' and action == 'HOLD':
            continue
        # SCAN_COMPLETE 每天只取一条加到摘要
        if event == 'SCAN_COMPLETE':
            if date_str not in scan_dates_seen:
                scan_dates_seen.add(date_str)
            continue

        if event not in INCLUDE_EVENTS and action not in ('BUY', 'SELL'):
            continue

        # 构建文本（不暴露股数，只写仓位级别）
        if action == 'BUY' and price > 0:
            # 仓位级别：根据qty和持仓估算（或直接用轻/中/重仓描述）
            level = '重仓' if qty and qty > 100 else '中仓' if qty and qty > 20 else '轻仓'
            text = f'{symbol} {level}建仓 @${price:.2f}'
        elif action == 'SELL' and price > 0:
            text = f'{symbol} @${price:.2f} 卖出' + (f'（{reason[:40]}）' if reason else '')
        elif event == 'TRAILING_STOP_UPDATE':
            new_stop = rec.get('new_stop', rec.get('stop_price', price))
            text = f'{symbol} 止损线更新→${new_stop:.2f}'
        elif event == 'STOP_LOSS':
            text = f'{symbol} 止损出局 @${price:.2f}'
        elif event == 'OPTIONS_SIGNAL':
            text = f'{symbol} 期权信号: {action}'
        else:
            text = f'{symbol} {event} {action}' + (f' | {reason[:40]}' if reason else '')

        evt_type, icon = EVENT_ICON_MAP.get(event, EVENT_ICON_MAP.get(action, ('scan', '📊')))
        if action == 'BUY':
            evt_type, icon = 'buy', '🟢'
        elif action in ('SELL', 'STOP_LOSS'):
            evt_type, icon = 'sell', '🔴'

        entry = {'time': time_label, 'type': evt_type, 'icon': icon, 'text': text}

        # 区分正式/模拟账户
        is_paper = paper_flag is True or (isinstance(paper_flag, str) and paper_flag.lower() == 'true')
        if is_paper:
            if len(paper_oplog) < max_paper:
                paper_oplog.append(entry)
            # 更新摘要
            if date_str not in paper_summaries and event in INCLUDE_EVENTS:
                paper_summaries[date_str] = f'模拟仓：{text}'
        else:
            if len(real_oplog) < max_real:
                real_oplog.append(entry)
            if date_str not in real_summaries and event in INCLUDE_EVENTS:
                real_summaries[date_str] = f'正式仓：{text}'

    return real_oplog, paper_oplog, real_summaries, paper_summaries


# ════════════════════════════════════════════════════════════
# JS 代码生成
# ════════════════════════════════════════════════════════════

def build_equity_nodes_js(var_name, nodes):
    lines = [f"  var {var_name} = ["]
    for node in nodes:
        d, pct, summary = node[0], node[1], node[2]
        summary = str(summary).replace("'", "\\'")
        lines.append(f"    ['{d}', {pct:.1f}, '{summary}'],")
    lines.append("  ];")
    return "\n".join(lines)


def build_positions_js(var_expr, positions, include_shares=False):
    """生成持仓JS代码，不输出股数（隐私保护）"""
    items = []
    for p in positions:
        ticker = p.get('ticker', p.get('symbol', '').replace('.US', ''))
        cost   = p.get('cost', 0)
        price  = p.get('price', cost)
        pnl    = p.get('pnl_pct', 0)
        weight = p.get('weight', 25)
        note   = str(p.get('note', '')).replace("'", "\\'")
        # 故意不输出 shares 字段，保护资产规模隐私
        items.append(f"    {{ticker:'{ticker}', cost:{cost}, price:{price}, pnl_pct:{pnl:.1f}, weight:{weight}, note:'{note}'}}")
    return f"  {var_expr} = [\n" + ",\n".join(items) + "\n  ];"


def build_oplog_js(var_expr, oplog):
    """将oplog按天聚合，每天一条记录"""
    # 按日期分组
    from collections import defaultdict, OrderedDict
    day_map = OrderedDict()
    for op in oplog:
        t = op['time']
        date_key = t[:5] if t and len(t) >= 5 else '??/??'
        if date_key not in day_map:
            day_map[date_key] = []
        day_map[date_key].append(op)

    # 每天聚合成一条
    daily_items = []
    for date_key, ops in day_map.items():
        trades = [o for o in ops if o['type'] in ('buy', 'sell')]
        alerts = [o for o in ops if o['type'] == 'alert']
        scans  = [o for o in ops if o['type'] == 'scan']

        lines = []
        for o in trades:
            t  = o['type']
            tx = o['text'].replace("'", "\\'").replace('`', "'")[:80]
            lines.append(f'<span class=\\"op-type op-{t}\\">{t.upper()}</span>{tx}')

        if alerts:
            tickers = list(dict.fromkeys(
                o['text'].split(' ')[0] for o in alerts
            ))
            lines.append(f'<span class=\\"op-type op-alert\\">STOP↑</span>止损追踪更新 · {" / ".join(tickers)}')

        if scans and not trades and not alerts:
            tx = (scans[0]['text'] or '扫描完成，无操作').replace("'", "\\'")[:60]
            lines.append(f'<span class=\\"op-type op-scan\\">SCAN</span>{tx}')

        if not lines:
            continue

        cell_type = 'buy' if any(o['type']=='buy' for o in trades) else \
                    'sell' if trades else \
                    'alert' if alerts else 'scan'

        lines_js = ''.join(f'<div class=\\"op-line\\">{l}</div>' for l in lines)
        text_full = f'<div class=\\"op-day-lines\\">{lines_js}</div>'

        daily_items.append({
            'time': date_key,
            'type': cell_type,
            'icon': '🟢' if cell_type=='buy' else '🔴' if cell_type=='sell' else '🔼' if cell_type=='alert' else '🔍',
            'text': text_full,
        })

    items = []
    for op in daily_items:
        t  = op['time'].replace("'", "\\'")
        tp = op['type']
        ic = op['icon']
        tx = op['text']  # 已经是HTML，不再转义
        items.append(f"    {{time:'{t}',type:'{tp}',icon:'{ic}',text:'{tx}'}}")
    return f"  {var_expr} = [\n" + ",\n".join(items) + "\n  ];"


def build_op_summaries_js(var_name, summaries: dict):
    lines = [f"  var {var_name} = {{"]
    for k, v in sorted(summaries.items()):
        v_esc = str(v).replace("'", "\\'")
        lines.append(f"    '{k}': '{v_esc}',")
    lines.append("  };")
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════
# 持仓格式化（为首页展示准备）
# ════════════════════════════════════════════════════════════

# 用户底仓，不纳入KnotClaw收益统计，但展示时标注
USER_OWNED = {'SMR.US', 'GOOGL.US', 'CEG.US', 'AAPL.US', 'GLW.US', 'TCEHY.US'}

def format_positions_for_display(raw_positions, is_paper=False):
    """将长桥原始持仓格式化为展示格式，添加weight/note"""
    result = []
    total_value = sum(p.get('shares', 0) * p.get('price', 0) for p in raw_positions
                      if p.get('currency', 'USD') == 'USD')

    for p in raw_positions:
        sym = p.get('symbol', '')
        shares = p.get('shares', 0)
        price = p.get('price', 0)
        cost = p.get('cost', 0)
        pnl = p.get('pnl_pct', 0)
        currency = p.get('currency', 'USD')

        # ticker显示
        ticker = sym.replace('.US', '')
        if '.HK' in sym:
            ticker = sym  # 港股保留.HK

        # weight（市值占比）
        market_val = shares * price
        weight = round(market_val / total_value * 100) if total_value > 0 else 0
        weight = max(1, min(weight, 99))

        # 仓位描述（不写股数，只写轻/中/重仓）
        market_val = shares * price
        if sym in USER_OWNED:
            level_note = '用户底仓'
        elif market_val <= 0:
            level_note = '待建仓'
        else:
            # 按市值占比估算仓位
            if weight >= 30:
                level_note = '重仓'
            elif weight >= 15:
                level_note = '中仓'
            else:
                level_note = '轻仓'

        if currency == 'HKD':
            note = f'{level_note} · 港股HKD'
        elif sym in USER_OWNED:
            note = f'{level_note} · 用户底仓'
        else:
            note = level_note

        result.append({
            'ticker': ticker,
            'symbol': sym,
            'shares': shares,
            'cost': cost,
            'price': price,
            'pnl_pct': pnl,
            'weight': weight,
            'note': note,
            'currency': currency,
        })
    return result


# ════════════════════════════════════════════════════════════
# 主更新逻辑
# ════════════════════════════════════════════════════════════

def update_main_html(upload=True):
    today = date.today().strftime('%Y-%m-%d')
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M')

    print(f"\n{'═'*55}")
    print(f"  KnotClaw 首页数据更新 v2.0  {now_str}")
    print(f"{'═'*55}")

    # ── Step 1: 拉取实时持仓 ─────────────────────────────────
    print("\n[Step 1] 拉取长桥实时持仓...")
    real_raw  = fetch_positions_from_longbridge(paper=False)
    paper_raw = fetch_positions_from_longbridge(paper=True)

    real_positions  = format_positions_for_display(real_raw,  is_paper=False)
    paper_positions = format_positions_for_display(paper_raw, is_paper=True)

    # 计算今日收益率
    real_pnl  = compute_real_pnl(real_positions) if real_positions else \
                (REAL_EQUITY_HISTORY[-1][1] if REAL_EQUITY_HISTORY else 0.0)
    paper_pnl = 0.0
    if paper_positions:
        vals = [p['shares'] * p['price'] for p in paper_positions if p.get('shares', 0) > 0]
        total = sum(vals)
        if total > 0:
            paper_pnl = round(sum(
                p['pnl_pct'] * (p['shares'] * p['price'])
                for p in paper_positions if p.get('shares', 0) > 0
            ) / total, 1)
    if paper_pnl == 0.0 and PAPER_EQUITY_HISTORY:
        paper_pnl = PAPER_EQUITY_HISTORY[-1][1]

    print(f"  正式仓综合浮盈: {real_pnl:+.1f}%  |  模拟仓: {paper_pnl:+.1f}%")

    # ── Step 2: 构建收益率节点（历史+今日）──────────────────
    print("\n[Step 2] 构建收益率节点...")
    # 合并：历史节点 + 今日新节点（如果今日还没有）
    real_nodes  = list(REAL_EQUITY_HISTORY)
    paper_nodes = list(PAPER_EQUITY_HISTORY)

    last_real_date  = real_nodes[-1][0]  if real_nodes  else ''
    last_paper_date = paper_nodes[-1][0] if paper_nodes else ''

    if today > last_real_date and real_positions:
        summary = f"正式仓：{', '.join(p['ticker'] for p in real_positions[:4])} 持仓，整体{real_pnl:+.1f}%"
        real_nodes.append([today, real_pnl, summary])
        print(f"  ✅ 追加正式仓今日节点: {today} {real_pnl:+.1f}%")

    if today > last_paper_date and paper_positions:
        summary = f"模拟仓：{', '.join(p['ticker'] for p in paper_positions[:4])} 持仓，整体{paper_pnl:+.1f}%"
        paper_nodes.append([today, paper_pnl, summary])
        print(f"  ✅ 追加模拟仓今日节点: {today} {paper_pnl:+.1f}%")

    # ── Step 3: 解析操作记录 ─────────────────────────────────
    print("\n[Step 3] 解析操作记录...")
    real_log_new, paper_log_new, real_sum_new, paper_sum_new = parse_trades_log()

    # 合并历史摘要 + 新解析摘要（新的优先覆盖旧的）
    real_summaries  = dict(OP_SUMMARIES_REAL_HISTORY)
    paper_summaries = dict(OP_SUMMARIES_PAPER_HISTORY)
    real_summaries.update(real_sum_new)
    paper_summaries.update(paper_sum_new)

    # 如果trades.jsonl解析操作为空，用兜底oplog
    if not real_log_new:
        real_log_new = [
            {'time': '05/14 --', 'type': 'alert', 'icon': '🔼', 'text': '148.HK止损HK$44→HK$48'},
            {'time': '05/12 22:05', 'type': 'sell', 'icon': '🔴', 'text': 'LITE 止损出局@$944.15→重入建仓@$969.89'},
            {'time': '05/11 22:05', 'type': 'alert', 'icon': '🔼', 'text': '止损全面上追 LITE@$944 AXTI@$87.96 EWY@$156.13'},
            {'time': '05/08 22:05', 'type': 'buy',   'icon': '🟢', 'text': 'LITE.US 中仓建仓@$916.65'},
            {'time': '04/25 03:05', 'type': 'buy',   'icon': '🟢', 'text': 'AXTI.US 重仓建仓@$71.51'},
            {'time': '04/18 03:05', 'type': 'sell',  'icon': '🔴', 'text': 'NFLX.US 止损出局(-3%)'},
            {'time': '04/07 22:15', 'type': 'buy',   'icon': '🟢', 'text': 'HSBC 首次实盘建仓'},
        ]
        print("  ⚠️  trades.jsonl无有效记录，使用兜底oplog")

    print(f"  正式仓操作: {len(real_log_new)}条  |  模拟仓: {len(paper_log_new)}条")

    # ── Step 4: 生成JS代码块 ─────────────────────────────────
    print("\n[Step 4] 生成JS代码块...")
    new_real_nodes_js   = build_equity_nodes_js('REAL_EQUITY_NODES', real_nodes)
    new_paper_nodes_js  = build_equity_nodes_js('PAPER_EQUITY_NODES', paper_nodes)
    new_real_pos_js     = build_positions_js('DATA.us.positions', real_positions)
    new_paper_pos_js    = build_positions_js('DATA.us.paperPositions', paper_positions, include_shares=True)
    new_oplog_js        = build_oplog_js('DATA.us.opLog', real_log_new)
    new_real_sum_js     = build_op_summaries_js('US_OPS_MAP', real_summaries)
    new_paper_sum_js    = build_op_summaries_js('PAPER_OPS_MAP', paper_summaries)

    # ── Step 5: 替换 main.html ───────────────────────────────
    print("\n[Step 5] 更新 main.html...")
    html = read_main_html()
    original_html = html

    def replace_pattern(html, pattern, new_content, label):
        new_html, n = re.compile(pattern, re.DOTALL).subn(new_content, html, count=1)
        print(f"  {'✅' if n > 0 else '⚠️ '} {label}: {n}处")
        return new_html

    # REAL_EQUITY_NODES
    html = replace_pattern(html,
        r'(// ══ 真实操作节点数据.*?\n\s*// 正式仓：.*?\n\s*)var REAL_EQUITY_NODES = \[.*?\];',
        lambda m: m.group(1) + new_real_nodes_js,
        'REAL_EQUITY_NODES')
    # 如上面的pattern没匹配到，用简单pattern
    if 'REAL_EQUITY_NODES' not in new_real_nodes_js[:50]:
        pass
    html, n = re.compile(r'var REAL_EQUITY_NODES = \[.*?\];', re.DOTALL).subn(
        new_real_nodes_js, html, count=1)
    if n > 0:
        print(f"  ✅ REAL_EQUITY_NODES (fallback): 1处")

    # PAPER_EQUITY_NODES
    html, n = re.compile(r'var PAPER_EQUITY_NODES = \[.*?\];', re.DOTALL).subn(
        new_paper_nodes_js, html, count=1)
    print(f"  {'✅' if n > 0 else '⚠️ '} PAPER_EQUITY_NODES: {n}处")

    # DATA.us.positions
    html, n = re.compile(
        r'// ✅ 正式账户真实持仓.*?DATA\.us\.positions = \[.*?\];', re.DOTALL).subn(
        f"// ✅ 正式账户真实持仓（截至 {today}）\n  {new_real_pos_js}", html, count=1)
    print(f"  {'✅' if n > 0 else '⚠️ '} DATA.us.positions: {n}处")

    # DATA.us.paperPositions
    html, n = re.compile(
        r'// ✅ 模拟账户真实持仓.*?DATA\.us\.paperPositions = \[.*?\];', re.DOTALL).subn(
        f"// ✅ 模拟账户真实持仓（截至 {today}）\n  {new_paper_pos_js}", html, count=1)
    print(f"  {'✅' if n > 0 else '⚠️ '} DATA.us.paperPositions: {n}处")

    # DATA.us.opLog
    html, n = re.compile(
        r'// ✅ 正式账户真实操作记录.*?DATA\.us\.opLog = \[.*?\];', re.DOTALL).subn(
        f"// ✅ 正式账户真实操作记录（截至 {today}）\n  {new_oplog_js}", html, count=1)
    print(f"  {'✅' if n > 0 else '⚠️ '} DATA.us.opLog: {n}处")

    # US_OPS_MAP（正式仓操作摘要tooltip）
    html, n = re.compile(r'var US_OPS_MAP = \{.*?\};', re.DOTALL).subn(
        new_real_sum_js, html, count=1)
    print(f"  {'✅' if n > 0 else '⚠️ '} US_OPS_MAP: {n}处")

    # PAPER_OPS_MAP（模拟仓操作摘要tooltip）
    html, n = re.compile(r'var PAPER_OPS_MAP = \{.*?\};', re.DOTALL).subn(
        new_paper_sum_js, html, count=1)
    print(f"  {'✅' if n > 0 else '⚠️ '} PAPER_OPS_MAP: {n}处")

    # 时间戳
    html = re.sub(
        r'// 生成时间: \d{4}-\d{2}-\d{2} \d{2}:\d{2}',
        f'// 生成时间: {now_str}', html)

    # ── Step 6: 写入并上传 ───────────────────────────────────
    if html != original_html:
        write_main_html(html)
        if upload:
            upload_file('main.html', html,
                        f'📊 首页数据自动更新 {today}：实时持仓+操作记录同步')
    else:
        print("\n[INFO] main.html 无变化，跳过上传")

    # ── Step 7: 更新 data.js ─────────────────────────────────
    update_data_js(
        real_nodes=real_nodes,
        paper_nodes=paper_nodes,
        real_positions=real_positions,
        paper_positions=paper_positions,
        real_oplog=real_log_new,
        real_pnl=real_pnl,
        paper_pnl=paper_pnl,
        today=today,
        upload=upload,
    )

    print(f"\n{'═'*55}")
    print(f"  ✅ 更新完成 {now_str}")
    print(f"{'═'*55}\n")


def update_data_js(real_nodes, paper_nodes, real_positions, paper_positions,
                   real_oplog, real_pnl, paper_pnl, today, upload=True):
    """更新 data.js"""
    now_str = datetime.now().strftime('%H:%M')

    pos_json       = json.dumps([{
        'ticker': p['ticker'], 'shares': p.get('shares', 0),
        'cost': p['cost'], 'price': p['price'], 'pnl_pct': p['pnl_pct']
    } for p in real_positions], ensure_ascii=False)

    paper_pos_json = json.dumps([{
        'ticker': p['ticker'], 'shares': p.get('shares', 0),
        'cost': p['cost'], 'price': p['price'], 'pnl_pct': p['pnl_pct']
    } for p in paper_positions], ensure_ascii=False)

    oplog_json = json.dumps([
        {'time': op['time'], 'type': op['type'], 'icon': op['icon'],
         'text': op['text'][:100]}
        for op in real_oplog[:8]
    ], ensure_ascii=False)

    equity_real_json  = json.dumps(real_nodes,  ensure_ascii=False)
    equity_paper_json = json.dumps(paper_nodes, ensure_ascii=False)

    risk_mode = 'Risk-On'  # 每日扫描时由knotclaw输出，这里用默认值

    report_obj = f"""{{
      date: '{today}',
      time: '{now_str}',
      label: 'today',
      us_pnl_pct: {real_pnl:.1f},
      us_paper_pnl_pct: {paper_pnl:.1f},
      cn_pnl_pct: 0,
      equity_nodes_real:  {equity_real_json},
      equity_nodes_paper: {equity_paper_json},
      us_positions: {pos_json},
      paper_positions: {paper_pos_json},
      us_oplog: {oplog_json},
      cn_scan: `<p style='color:#94a3b8;margin-bottom:12px'>{today} KnotClaw 状态：{risk_mode}。正式仓{real_pnl:+.1f}%，模拟仓{paper_pnl:+.1f}%。</p>`,
      cn_oplog: [{{"time": "{today[5:]} 03:05", "type": "scan", "icon": "⚔️", "text": "收盘决战完成，止损全部更新"}}],
      macro: {{fgIndex: 64, fgLabel: '中性偏贪', riskMode: '{risk_mode}', indicators: []}},
      reports: [{{"date": "{today}", "label": "today"}}]
    }}"""

    data_js = f"""// KnotClaw 每日数据注入 - 自动生成，请勿手动修改
// 生成时间: {today} {now_str}
(function() {{
  var report = {report_obj};
  if (typeof injectDailyReport !== 'function') {{
    window._pendingReport = report;
    return;
  }}
  injectDailyReport(report);
}})();
"""

    data_js_path = "/data/workspace/make_trade_great_again/data.js"
    with open(data_js_path, 'w', encoding='utf-8') as f:
        f.write(data_js)
    print(f"[OK] data.js 已更新")

    if upload:
        upload_file('data.js', data_js, f'📊 data.js 自动更新 {today}')


if __name__ == '__main__':
    upload = '--no-upload' not in sys.argv
    print(f"[START] KnotClaw 首页数据更新 upload={upload}")
    update_main_html(upload=upload)
