#!/usr/bin/env python3
"""
KnotClaw 交易分析报告生成器 v3.0
- 日报结构：【Part 1: 美股日报】+ 【Part 2: A股扫描】
- A股推荐含止损位，买入登记后持续追踪卖出时机
- 每日生成 YYYY-MM-DD.html 并上传到工蜂仓库 + 写入本地 reports/
"""

import json
import subprocess
import os
from datetime import datetime, date
import sys

PROJECT_ID = "kowalskihu/make_trade_great_again"
BRANCH = "main"
LOCAL_REPORTS_DIR = "/data/workspace/make_trade_great_again/reports"

# ─────────────────────────────────────────
# 工蜂 API 调用
# ─────────────────────────────────────────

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
        print(f"[WARN] 工蜂上传失败 {file_path}: {e}")
        return False

def save_local(filename, content):
    os.makedirs(LOCAL_REPORTS_DIR, exist_ok=True)
    path = os.path.join(LOCAL_REPORTS_DIR, filename)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"[OK] 本地保存: {path}")

# ─────────────────────────────────────────
# CSS 公共样式
# ─────────────────────────────────────────

COMMON_CSS = """
:root{
  --bg:#0a0f1e;--card:#111827;--card2:#0f172a;--border:#1e293b;--border2:#2d3748;
  --text:#e2e8f0;--muted:#64748b;--muted2:#94a3b8;
  --accent:#3b82f6;--green:#10b981;--red:#ef4444;--yellow:#f59e0b;
  --purple:#8b5cf6;--cyan:#06b6d4;--orange:#f97316;
}
*{box-sizing:border-box;margin:0;padding:0;}
body{background:var(--bg);color:var(--text);font-family:-apple-system,"PingFang SC",sans-serif;padding:20px 16px;min-height:100vh;}
.container{max-width:980px;margin:0 auto;}
a{color:var(--accent);text-decoration:none;}
/* BACK */
.back{color:var(--muted);text-decoration:none;font-size:13px;display:inline-flex;align-items:center;gap:4px;margin-bottom:20px;padding:6px 14px;border:1px solid var(--border);border-radius:7px;transition:all .2s;}
.back:hover{border-color:var(--accent);color:var(--accent);}
/* HEADER */
.report-header{margin-bottom:24px;}
.report-title{font-size:24px;font-weight:800;margin-bottom:4px;background:linear-gradient(90deg,#3b82f6,#8b5cf6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.report-sub{color:var(--muted);font-size:13px;}
/* PART DIVIDER */
.part-divider{display:flex;align-items:center;gap:12px;margin:28px 0 18px;}
.part-divider-line{flex:1;height:1px;background:var(--border);}
.part-title{font-size:17px;font-weight:800;padding:6px 18px;border-radius:20px;white-space:nowrap;}
.part-us{background:rgba(59,130,246,0.12);color:#60a5fa;border:1px solid rgba(59,130,246,0.25);}
.part-cn{background:rgba(245,158,11,0.12);color:#fbbf24;border:1px solid rgba(245,158,11,0.25);}
/* STATS ROW */
.stats-row{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px;}
.stat-card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:14px 16px;}
.stat-label{color:var(--muted);font-size:11px;margin-bottom:6px;text-transform:uppercase;letter-spacing:0.5px;}
.stat-val{font-size:16px;font-weight:700;}
/* CARD */
.card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:20px;margin-bottom:14px;transition:border-color .2s;}
.card:hover{border-color:rgba(59,130,246,0.4);}
.card-title{font-size:14px;font-weight:700;margin-bottom:14px;display:flex;align-items:center;gap:8px;}
/* TABLE */
table{width:100%;border-collapse:collapse;font-size:13px;}
th{color:var(--muted);font-weight:500;padding:8px 10px;border-bottom:1px solid var(--border);text-align:left;font-size:12px;}
td{padding:10px 10px;border-bottom:1px solid rgba(30,41,59,0.5);vertical-align:middle;}
tr:last-child td{border-bottom:none;}
tr:hover td{background:rgba(59,130,246,0.03);}
/* BADGES */
.tag{background:rgba(59,130,246,0.12);color:#60a5fa;padding:2px 8px;border-radius:4px;font-size:12px;font-weight:700;}
.tag-sim{background:rgba(139,92,246,0.12);color:#a78bfa;}
.badge{padding:3px 9px;border-radius:5px;font-size:11px;font-weight:600;}
.badge-buy{background:rgba(16,185,129,0.15);color:#10b981;}
.badge-sell{background:rgba(239,68,68,0.15);color:#ef4444;}
.badge-hold{background:rgba(100,116,139,0.15);color:#94a3b8;}
.badge-warn{background:rgba(245,158,11,0.15);color:#f59e0b;}
.badge-watch{background:rgba(6,182,212,0.15);color:#22d3ee;}
.badge-d{background:rgba(16,185,129,0.15);color:#10b981;}
.badge-p{background:rgba(245,158,11,0.15);color:#f59e0b;}
.badge-e{background:rgba(239,68,68,0.15);color:#ef4444;}
.badge-f{background:rgba(59,130,246,0.15);color:#60a5fa;}
/* PNL */
.pnl-pos{background:rgba(16,185,129,0.12);color:#10b981;padding:1px 8px;border-radius:4px;font-size:12px;font-weight:700;}
.pnl-neg{background:rgba(239,68,68,0.12);color:#ef4444;padding:1px 8px;border-radius:4px;font-size:12px;font-weight:700;}
.pnl-flat{background:rgba(100,116,139,0.12);color:#94a3b8;padding:1px 8px;border-radius:4px;font-size:12px;font-weight:700;}
/* REASON BOX */
.reason-box{background:rgba(59,130,246,0.05);border:1px solid rgba(59,130,246,0.18);border-radius:10px;padding:14px 16px;margin-top:10px;font-size:13px;line-height:1.8;color:#cbd5e1;}
.reason-box strong{color:var(--accent);}
/* CN PICK CARD */
.cn-pick{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:18px;margin-bottom:12px;transition:border-color .2s;}
.cn-pick:hover{border-color:rgba(245,158,11,0.4);}
.cn-pick-header{display:flex;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap;}
.cn-pick-ticker{font-size:16px;font-weight:800;font-family:monospace;color:#fbbf24;background:rgba(245,158,11,0.1);padding:3px 10px;border-radius:6px;}
.cn-pick-name{font-size:13px;color:var(--muted2);}
.cn-pick-price{font-size:15px;font-weight:700;}
.cn-pick-meta{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:12px 0;}
.cn-meta-item{background:rgba(255,255,255,0.03);border:1px solid var(--border);border-radius:8px;padding:10px 12px;}
.cn-meta-label{font-size:10px;color:var(--muted);margin-bottom:4px;text-transform:uppercase;letter-spacing:0.5px;}
.cn-meta-val{font-size:13px;font-weight:700;}
.cn-stoploss{color:var(--red);border-color:rgba(239,68,68,0.25)!important;background:rgba(239,68,68,0.05)!important;}
.cn-target{color:var(--green);border-color:rgba(16,185,129,0.25)!important;background:rgba(16,185,129,0.05)!important;}
.cn-horizon{color:var(--yellow);}
.cn-reason{font-size:13px;color:var(--muted2);line-height:1.8;margin-bottom:10px;}
.cn-tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;}
.cn-tag{font-size:10px;padding:2px 8px;background:rgba(255,255,255,0.05);border-radius:4px;color:var(--muted);}
/* HOLDING STATUS */
.holding-active{border-left:3px solid var(--green)!important;}
.holding-watching{border-left:3px solid var(--yellow)!important;}
.holding-exit{border-left:3px solid var(--red)!important;opacity:0.7;}
/* SCAN SUMMARY */
.scan-summary{background:rgba(245,158,11,0.04);border:1px solid rgba(245,158,11,0.15);border-radius:12px;padding:16px 18px;margin-bottom:16px;font-size:13px;line-height:1.8;color:#cbd5e1;}
.scan-summary strong{color:#fbbf24;}
/* MARKET DATA */
.mkt-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:14px;}
.mkt-item{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 14px;}
.mkt-name{font-size:11px;color:var(--muted);margin-bottom:4px;}
.mkt-val{font-size:14px;font-weight:700;}
.mkt-chg{font-size:11px;margin-top:2px;}
/* SIGNAL ROWS */
.signal-row{display:flex;align-items:flex-start;gap:10px;padding:10px 0;border-bottom:1px solid var(--border);}
.signal-row:last-child{border-bottom:none;}
.signal-icon{font-size:16px;flex-shrink:0;margin-top:2px;}
.signal-body{flex:1;}
.signal-title{font-weight:600;font-size:13px;margin-bottom:3px;}
.signal-desc{font-size:12px;color:var(--muted);line-height:1.6;}
@media(max-width:640px){
  .stats-row{grid-template-columns:repeat(2,1fr);}
  .cn-pick-meta{grid-template-columns:repeat(2,1fr);}
  .mkt-grid{grid-template-columns:repeat(2,1fr);}
}
"""

# ─────────────────────────────────────────
# HTML 生成器
# ─────────────────────────────────────────

def generate_daily_html(report_data: dict) -> str:
    today = report_data.get('date', date.today().strftime('%Y-%m-%d'))
    weekday_map = ['周一','周二','周三','周四','周五','周六','周日']
    dt = datetime.strptime(today, '%Y-%m-%d')
    weekday = weekday_map[dt.weekday()]

    # ── 美股数据
    us = report_data.get('us', {})
    market_mood = us.get('market_mood', '中性')
    mood_color = {'极度恐惧':'#ef4444','恐惧':'#f97316','中性':'#6366f1','贪婪':'#22c55e','极度贪婪':'#10b981'}.get(market_mood, '#6366f1')
    spx_chg = us.get('spx_chg', '0.00%')
    ndx_chg = us.get('ndx_chg', '0.00%')
    vix = us.get('vix', '-')
    market_note = us.get('market_note', '')

    real_positions = us.get('real_positions', [])   # 正式仓持仓
    paper_positions = us.get('paper_positions', []) # 模拟仓持仓
    real_ops = us.get('real_ops', [])               # 正式仓操作
    paper_ops = us.get('paper_ops', [])             # 模拟仓操作
    op_logic = us.get('op_logic', '')               # 操作逻辑

    # ── A股数据
    cn = report_data.get('cn', {})
    sse_chg = cn.get('sse_chg', '-')
    north_flow = cn.get('north_flow', '-')
    volume_vs_avg = cn.get('volume_vs_avg', '-')    # 成交量 vs 20日均
    limit_up_count = cn.get('limit_up_count', '-')  # 涨停数
    market_scan_note = cn.get('scan_note', '')       # A股大盘扫描总结
    cn_picks = cn.get('picks', [])                   # A股推荐股票列表
    cn_watchlist_status = cn.get('watchlist_status', [])  # 已持仓A股状态更新

    # ─────────────────────────────────
    # 辅助渲染
    # ─────────────────────────────────

    def pnl_chip(pnl):
        if pnl > 0.05: return f'<span class="pnl-pos">+{pnl:.1f}%</span>'
        if pnl < -0.05: return f'<span class="pnl-neg">{pnl:.1f}%</span>'
        return f'<span class="pnl-flat">{pnl:+.1f}%</span>'

    def chg_color(chg_str):
        if chg_str and chg_str.startswith('+'):
            return 'var(--green)'
        elif chg_str and chg_str.startswith('-'):
            return 'var(--red)'
        return 'var(--muted2)'

    def drive_badge(dtype):
        m = {'D':'badge-d D需求','P':'badge-p P政策','E':'badge-e E情绪','F':'badge-f F资金'}
        if dtype in m:
            cls, txt = m[dtype].split(' ', 1)
            return f'<span class="badge {cls}">{txt}</span>'
        return ''

    def render_positions(positions, is_paper=False):
        if not positions:
            return '<tr><td colspan="6" style="text-align:center;color:var(--muted);padding:20px">暂无持仓</td></tr>'
        rows = ''
        for p in positions:
            pnl = p.get('pnl_pct', 0)
            ticker_cls = 'tag tag-sim' if is_paper else 'tag'
            sl = p.get('stop_loss', '')
            sl_str = f'<span style="color:var(--red);font-size:11px">{sl}</span>' if sl else '<span style="color:var(--muted);font-size:11px">-</span>'
            rows += f"""<tr>
              <td><span class="{ticker_cls}">{p.get('ticker','')}</span></td>
              <td style="color:var(--muted);font-size:12px">{p.get('shares','')}</td>
              <td style="font-family:monospace;font-size:12px">{p.get('cost','')}</td>
              <td style="font-family:monospace;font-size:12px">{p.get('price','')}</td>
              <td>{pnl_chip(pnl)}</td>
              <td>{sl_str}</td>
            </tr>"""
        return rows

    def render_ops(ops):
        if not ops:
            return '<tr><td colspan="5" style="text-align:center;color:var(--muted);padding:16px">今日无操作</td></tr>'
        rows = ''
        for op in ops:
            action = op.get('action', 'HOLD')
            badge_cls = {'BUY':'badge-buy','SELL':'badge-sell','HOLD':'badge-hold','WARN':'badge-warn'}.get(action.upper(), 'badge-hold')
            dtype = op.get('drive_type', '')
            rows += f"""<tr>
              <td><span class="tag">{op.get('ticker','')}</span></td>
              <td><span class="badge {badge_cls}">{action}</span> {drive_badge(dtype)}</td>
              <td style="font-size:12px;color:var(--muted2)">{op.get('reason','')}</td>
              <td style="font-size:12px">{op.get('result','')}</td>
              <td style="font-size:11px;color:var(--muted)">{op.get('price','')}</td>
            </tr>"""
        return rows

    def render_cn_pick(pick, idx):
        status = pick.get('status', 'watch')   # watch / holding / exit
        status_cls = {'holding':'holding-active','watch':'holding-watching','exit':'holding-exit'}.get(status,'holding-watching')
        status_txt = {'holding':'🟢 持仓中','watch':'👁️ 观察中','exit':'🔴 已出局'}.get(status,'👁️ 观察中')
        price_str = f"¥{pick.get('price',0):.2f}" if pick.get('price') else '-'
        sl = pick.get('stop_loss','')
        target = pick.get('target','')
        horizon = pick.get('horizon','中线')
        drive_type = pick.get('drive_type','D')
        entry_note = pick.get('entry_note','')  # 买入条件
        exit_note = pick.get('exit_note','')    # 卖出条件/触发信号
        
        # 止损位必填校验
        sl_display = f'¥{sl}' if sl else '⚠️ 待设置'
        sl_cls = 'cn-stoploss' if sl else 'cn-meta-item'
        
        entry_block = f'<div class="reason-box" style="border-color:rgba(16,185,129,0.2);background:rgba(16,185,129,0.03)"><strong style="color:var(--green)">📥 买入条件：</strong>{entry_note}</div>' if entry_note else ''
        exit_block = f'<div class="reason-box" style="border-color:rgba(245,158,11,0.2);background:rgba(245,158,11,0.03);margin-top:8px"><strong style="color:var(--yellow)">📤 卖出信号：</strong>{exit_note}</div>' if exit_note else ''
        
        tags_html = ''.join([f'<span class="cn-tag">{t}</span>' for t in pick.get('tags', [])])
        
        return f"""<div class="cn-pick {status_cls}">
          <div class="cn-pick-header">
            <span class="cn-pick-ticker">{pick.get('ticker','')}</span>
            <span class="cn-pick-name">{pick.get('name','')}</span>
            <span class="cn-pick-price" style="color:{chg_color(pick.get('chg',''))}">{price_str} <span style="font-size:12px">{pick.get('chg','')}</span></span>
            {drive_badge(drive_type)}
            <span class="badge {'badge-hold' if status=='watch' else 'badge-buy' if status=='holding' else 'badge-sell'}">{status_txt}</span>
          </div>
          <div class="cn-pick-meta">
            <div class="cn-meta-item cn-stoploss">
              <div class="cn-meta-label">🛑 止损位</div>
              <div class="cn-meta-val" style="color:var(--red)">{sl_display}</div>
            </div>
            <div class="cn-meta-item cn-target">
              <div class="cn-meta-label">🎯 目标位</div>
              <div class="cn-meta-val" style="color:var(--green)">{f'¥{target}' if target else '-'}</div>
            </div>
            <div class="cn-meta-item">
              <div class="cn-meta-label">⏱ 预期持仓</div>
              <div class="cn-meta-val cn-horizon">{horizon}</div>
            </div>
          </div>
          <div class="cn-reason">{pick.get('reason','')}</div>
          {entry_block}
          {exit_block}
          <div class="cn-tags">{tags_html}</div>
        </div>"""

    # ─────────────────────────────────
    # 组装 HTML
    # ─────────────────────────────────

    real_pos_html = render_positions(real_positions, False)
    paper_pos_html = render_positions(paper_positions, True)
    real_ops_html = render_ops(real_ops)
    paper_ops_html = render_ops(paper_ops)
    cn_picks_html = ''.join([render_cn_pick(p, i) for i, p in enumerate(cn_picks)])
    
    if not cn_picks:
        cn_picks_html = '<div style="text-align:center;padding:24px;color:var(--muted)">今日A股无强推标的</div>'

    # watchlist status (已持仓A股的盯盘状态)
    watchlist_rows = ''
    for ws in cn_watchlist_status:
        action = ws.get('action','持有')
        action_color = {'持有':'var(--muted2)','加仓':'var(--green)','减仓':'var(--yellow)','止损':'var(--red)','止盈':'var(--cyan)'}.get(action,'var(--muted2)')
        watchlist_rows += f"""<tr>
          <td><span style="color:#fbbf24;font-weight:700">{ws.get('ticker','')}</span></td>
          <td style="font-family:monospace;font-size:12px">¥{ws.get('price',0):.2f}</td>
          <td>{pnl_chip(ws.get('pnl_pct',0))}</td>
          <td style="color:var(--red);font-size:12px">¥{ws.get('stop_loss','')}</td>
          <td><span style="color:{action_color};font-weight:600">{action}</span></td>
          <td style="font-size:12px;color:var(--muted)">{ws.get('note','')}</td>
        </tr>"""

    logic_block = f'<div class="reason-box"><strong>🧠 今日操作逻辑：</strong>{op_logic}</div>' if op_logic else ''
    scan_block = f'<div style="background:rgba(245,158,11,0.05);border:1px solid rgba(245,158,11,0.15);border-radius:8px;padding:10px 14px;margin-bottom:14px;font-size:12px;color:#cbd5e1;line-height:1.7"><span style="color:#fbbf24;font-weight:700;margin-right:8px">📊 大盘摘要</span>{market_scan_note}</div>' if market_scan_note else ''
    market_note_block = f'<div class="reason-box" style="margin-bottom:14px">{market_note}</div>' if market_note else ''

    real_count = len([o for o in real_ops if o.get('action','').upper() not in ('','HOLD')])
    paper_count = len([o for o in paper_ops if o.get('action','').upper() not in ('','HOLD')])
    cn_pick_count = len(cn_picks)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KnotClaw · {today} {weekday}</title>
<style>
{COMMON_CSS}
</style>
</head>
<body>
<div class="container">

  <a href="../main.html" class="back">← 返回总览</a>

  <div class="report-header">
    <div class="report-title">📅 {today}&nbsp;&nbsp;<span style="font-size:16px;font-weight:400;-webkit-text-fill-color:var(--muted)">{weekday}</span></div>
    <div class="report-sub">KnotClaw 无感情交易执行系统 · 自动生成</div>
  </div>

  <!-- 顶部数据摘要 -->
  <div class="stats-row">
    <div class="stat-card">
      <div class="stat-label">美股情绪</div>
      <div class="stat-val" style="color:{mood_color}">{market_mood}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">正式仓操作</div>
      <div class="stat-val">{real_count} 笔</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">模拟仓操作</div>
      <div class="stat-val">{paper_count} 笔</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">A股推荐</div>
      <div class="stat-val" style="color:var(--yellow)">{cn_pick_count} 只</div>
    </div>
  </div>

  <!-- ══════════════════════════════════════ -->
  <!-- PART 1: 美股日报                       -->
  <!-- ══════════════════════════════════════ -->
  <div class="part-divider">
    <div class="part-divider-line"></div>
    <span class="part-title part-us">🇺🇸 Part 1 · 美股日报</span>
    <div class="part-divider-line"></div>
  </div>

  <!-- 美股大盘 -->
  <div class="mkt-grid">
    <div class="mkt-item">
      <div class="mkt-name">S&P 500</div>
      <div class="mkt-val">SPX</div>
      <div class="mkt-chg" style="color:{chg_color(spx_chg)}">{spx_chg}</div>
    </div>
    <div class="mkt-item">
      <div class="mkt-name">Nasdaq 100</div>
      <div class="mkt-val">NDX</div>
      <div class="mkt-chg" style="color:{chg_color(ndx_chg)}">{ndx_chg}</div>
    </div>
    <div class="mkt-item">
      <div class="mkt-name">VIX 恐慌指数</div>
      <div class="mkt-val">{vix}</div>
      <div class="mkt-chg" style="color:var(--muted)">波动率</div>
    </div>
  </div>
  {market_note_block}

  <!-- 正式仓持仓快照 -->
  <div class="card">
    <div class="card-title">🔴 正式账户持仓快照 <span style="font-size:11px;color:var(--muted);font-weight:400">KnotClaw操作仓</span></div>
    <table>
      <thead><tr><th>标的</th><th>股数</th><th>成本</th><th>现价</th><th>收益率</th><th>止损位</th></tr></thead>
      <tbody>{real_pos_html}</tbody>
    </table>
  </div>

  <!-- 正式仓操作记录 -->
  <div class="card">
    <div class="card-title">📋 正式账户今日操作</div>
    <table>
      <thead><tr><th>标的</th><th>操作</th><th>原因</th><th>结果</th><th>价格</th></tr></thead>
      <tbody>{real_ops_html}</tbody>
    </table>
    {logic_block}
  </div>

  <!-- 模拟仓持仓快照 -->
  <div class="card">
    <div class="card-title">🟣 模拟账户持仓快照</div>
    <table>
      <thead><tr><th>标的</th><th>股数</th><th>成本</th><th>现价</th><th>收益率</th><th>止损位</th></tr></thead>
      <tbody>{paper_pos_html}</tbody>
    </table>
  </div>

  <!-- 模拟仓操作记录 -->
  <div class="card">
    <div class="card-title">📋 模拟账户今日操作</div>
    <table>
      <thead><tr><th>标的</th><th>操作</th><th>原因</th><th>结果</th><th>价格</th></tr></thead>
      <tbody>{paper_ops_html}</tbody>
    </table>
  </div>

  <!-- ══════════════════════════════════════ -->
  <!-- PART 2: A股扫描                        -->
  <!-- ══════════════════════════════════════ -->
  <div class="part-divider">
    <div class="part-divider-line"></div>
    <span class="part-title part-cn">🇨🇳 Part 2 · A股扫描</span>
    <div class="part-divider-line"></div>
  </div>

  <!-- A股大盘：只保留一行极简摘要，不铺大盘数据 -->
  {scan_block}

  <!-- A股已持仓盯盘状态 -->
  {"" if not cn_watchlist_status else f'''<div class="card">
    <div class="card-title">📡 A股持仓追踪 <span style="font-size:11px;color:var(--muted);font-weight:400">已建仓标的今日状态</span></div>
    <table>
      <thead><tr><th>标的</th><th>现价</th><th>浮盈</th><th>止损位</th><th>建议</th><th>说明</th></tr></thead>
      <tbody>{watchlist_rows}</tbody>
    </table>
  </div>'''}

  <!-- A股今日推荐 -->
  <div class="card">
    <div class="card-title">
      ✨ A股今日推荐
      <span style="font-size:11px;color:var(--muted);font-weight:400">每只均含止损位·买入后持续追踪</span>
      <span style="font-size:10px;padding:2px 8px;background:rgba(245,158,11,0.1);color:var(--yellow);border-radius:4px;margin-left:auto">驱动力: D需求 P政策 E情绪 F资金</span>
    </div>
    {cn_picks_html}
  </div>

</div>
</body>
</html>"""

    return html


# ─────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────

def generate_report(report_data: dict, upload=True):
    """生成日报并保存/上传"""
    today = report_data.get('date', date.today().strftime('%Y-%m-%d'))
    filename = f"{today}.html"
    html = generate_daily_html(report_data)

    # 本地保存
    save_local(filename, html)

    # 工蜂上传
    if upload:
        upload_file(f"reports/{filename}", html,
                    f"📊 {today} 日报：美股日报+A股扫描推荐")

    return html


# ─────────────────────────────────────────
# 示例数据结构（供参考）
# ─────────────────────────────────────────

EXAMPLE_REPORT = {
    "date": "2026-04-20",
    "us": {
        "market_mood": "恐惧",
        "spx_chg": "-0.85%",
        "ndx_chg": "-1.20%",
        "vix": "28.5",
        "market_note": "关税博弈升温，市场risk-off情绪主导，大盘回调但技术面未破关键支撑",
        "real_positions": [
            {"ticker":"HSBC.US","shares":"209","cost":"$84.49","price":"$90.40","pnl_pct":6.99,"stop_loss":"$82.00"},
            {"ticker":"HOOD.US","shares":"172","cost":"$68.50","price":"$70.25","pnl_pct":2.55,"stop_loss":"$65.00"},
            {"ticker":"EWY.US","shares":"15","cost":"$53.20","price":"$61.61","pnl_pct":15.81,"stop_loss":"$58.00"},
        ],
        "paper_positions": [
            {"ticker":"HSBC.US","shares":"209","cost":"$84.49","price":"$90.40","pnl_pct":6.99,"stop_loss":"$82.00"},
            {"ticker":"HOOD.US","shares":"172","cost":"$68.50","price":"$70.25","pnl_pct":2.55,"stop_loss":"$65.00"},
        ],
        "real_ops": [
            {"ticker":"HSBC.US","action":"HOLD","drive_type":"D","reason":"上升趋势完整，日线MACD金叉有效","result":"继续持有，止损单有效","price":"$90.40"}
        ],
        "paper_ops": [],
        "op_logic": "大盘恐惧情绪下，持有高质量盈利标的，严守止损位，等待情绪修复后的突破机会"
    },
    "cn": {
        "sse_chg": "+0.32%",
        "north_flow": "+12.3亿",
        "volume_vs_avg": "1.12x（略高）",
        "limit_up_count": "47",
        "scan_note": "北向连续2日净流入，成交量温和放大至1.12x均值，有色/稀土/AI板块领涨，市场情绪由恐惧修复至中性",
        "picks": [
            {
                "ticker": "英维克",
                "name": "002837.SZ",
                "price": 121.08,
                "chg": "+9.41%",
                "drive_type": "D",
                "status": "watch",
                "stop_loss": "108.00",
                "target": "145.00",
                "horizon": "中线 1-3个月",
                "reason": "AI数据中心液冷散热龙头，算力需求爆发驱动，技术面突破前高，量能配合良好。但估值偏高(PE 65x)，需等待回调至支撑位买入",
                "entry_note": "回调至115-118元区间、MA20支撑有效时买入；或突破125元放量确认后追入",
                "exit_note": "① 跌破止损位108元 ② PE超过75x无增长支撑 ③ 目标位145元附近分批减仓",
                "tags": ["AI基础设施","液冷散热","D型需求牛","高估值谨慎"]
            },
            {
                "ticker": "沃尔核材",
                "name": "002130.SZ",
                "price": 26.20,
                "chg": "+2.26%",
                "drive_type": "D",
                "status": "watch",
                "stop_loss": "23.50",
                "target": "32.00",
                "horizon": "中线 2-4个月",
                "reason": "核材料+特种线缆，核能产业链核心标的。MACD金叉确认，主力资金积极介入，SMR/核能受益逻辑清晰，PE 28x估值合理",
                "entry_note": "当前价位可分批建仓(50%)，止损位以下清仓；目标位32元附近减仓",
                "exit_note": "① 跌破23.50止损 ② 国内核能政策重大负面变化 ③ 32元分批止盈",
                "tags": ["核能产业链","特种线缆","MACD金叉","D型需求牛"]
            }
        ],
        "watchlist_status": []
    }
}


if __name__ == '__main__':
    # 直接运行生成示例日报
    if len(sys.argv) > 1 and sys.argv[1] == 'example':
        html = generate_report(EXAMPLE_REPORT, upload=False)
        print(f"[OK] 示例日报已生成: {EXAMPLE_REPORT['date']}.html")
    else:
        print("用法: python3 report_generator.py example")
        print("或在代码中调用 generate_report(report_data)")
