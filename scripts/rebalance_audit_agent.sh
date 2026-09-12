#!/bin/bash
# 调仓审计 Agent 任务：headless agent 核查每日调仓是否真实执行，异常时用工具修复并出报告。
#
# 触发：cron（data/cron/tasks.json 的 rebalance-audit-agent 任务，每交易日 17:45，
#        数据管道 16:45 之后约 1 小时——settle/扫描/排队此时均应已完成）
# 原理：dsh --profile headless 一次性 agent —— 常规调仓是数据管道里的确定性代码
#       （settle 成交 → 信号扫描排队），不需要 LLM 插在资金路径里；本任务的价值是
#       独立核查"调仓有没有真的发生"，并用受控工具修复可自愈的异常（僵尸订单、
#       扫描失败重试），把不可自愈的失败写成结构化报告。
#
# 用法：bash scripts/rebalance_audit_agent.sh [YYYY-MM-DD]   （缺省 = 最新数据日）
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -n "${1:-}" ]; then
  DATE="$1"
else
  # 先登录获取 session cookie（auth-basic 插件需要认证）
  COOKIE_JAR=$(mktemp /tmp/rebalance-audit-cookies.XXXXXX)
  trap 'rm -f "$COOKIE_JAR"' EXIT
  curl -s -X POST http://127.0.0.1:3080/api/auth/login \
    -H 'Content-Type: application/json' \
    -d '{"username":"admin","password":"deepseek-harness-2024"}' \
    -c "$COOKIE_JAR" > /dev/null
  DATE=$(curl -s -b "$COOKIE_JAR" http://127.0.0.1:3080/api/trading/latest.json | python3 -c "import sys,json; print(json.load(sys.stdin).get('date',''))")
fi
if [ -z "$DATE" ]; then
  echo "rebalance-audit-agent: 无法确定数据日" >&2
  exit 1
fi

# 数据管道尚未产出当日数据 → 审计无意义，直接跳过（不报错，cron 日志留痕即可）
if [ ! -f "data/signals/$DATE/signals.json" ]; then
  echo "rebalance-audit-agent: data/signals/$DATE/signals.json 未生成（管道未跑完），跳过"
  exit 0
fi

mkdir -p data/portfolio/audit

PROMPT="你是 A 股模拟盘调仓审计员。数据日：${DATE}（盘后，当日管道已运行）。

背景：策略组合的调仓由每日 16:45 数据管道确定性执行——先按 execution_date==当日 用开盘价成交在途订单（settle），再跑信号扫描：扫描日（weekly=每周第一个交易日，monthly=每月第一个交易日）选股并把新订单排队到下一交易日开盘（queue），非扫描日沿用已执行组合。你不需要也不得亲手执行买卖；你的职责是核查调仓是否真实发生、修复可自愈的异常、报告不可自愈的失败。

工作目录 /root/bhn/trading。逐步执行：

1. 确认管道完成：读 data/cron/logs/daily-pipeline-${DATE}.log 的最后 30 行。若出现 portfolio/signals 步骤 FAILED，记录原因。

2. 逐个核查 data/portfolio/compositions/*.json（status=active 的），对每个组合判定：
   a) 僵尸订单：pending_order 存在且 execution_date <= ${DATE} → 永远不会被成交。修复（唯一允许的删除性操作）：用 .venv/bin/python 调 pipeline.portfolio_book.PortfolioBook.cancel_pending（data_root=仓库 data/，market=pipeline.portfolio_market.SnapshotMarket），reason 写明发现时间与 execution_date。修复后重新读文件确认 pending_order 为 null 且 cancelled_orders 留痕。
   b) 在途订单正常形态：pending_order.signal_date 是扫描日且 execution_date 是其下一交易日且 > ${DATE} → 状态 'queued_ok'。
   c) 漏成交：pending_order.execution_date == ${DATE} 仍存在 → 16:45 的 settle 失败。读当日 a_spot（data/market/${DATE}/a_spot.json）核对缺哪些标的的开盘价，写进报告（不要手工取消，下一扫描日 queue_strategy 会自动归档自愈）。
   d) 扫描日检查：判断 ${DATE} 是否为 weekly/monthly 扫描日（weekly=与上一交易日不同 ISO 周，monthly=不同月，日历用 data/calendar/trade_dates.json）。若是某组合策略的扫描日且该组合既无 pending_order、positions 的 entry_date 又早于扫描日 → 扫描排队失败。读 data/signals/${DATE}/signals.json 里该策略的 signal_note 定位原因；若原因为瞬时数据问题，允许修复：用 .venv/bin/python 重跑 from pipeline.collect_signals import collect_signals; collect_signals('${DATE}')，然后复查 pending_order 是否生成。同一组合只重试一次。
   e) 净值连续性：nav_history 最后一条 date 应为 ${DATE}；若缺，检查 data/market/${DATE}/a_spot.json 是否存在并在报告注明（不手工补）。

3. 把审计结果写入 data/portfolio/audit/${DATE}.json（缩进 1），结构：
   {\"date\": \"${DATE}\", \"audited_at\": ISO时间, \"compositions\": [{\"id\", \"status\": \"ok|queued_ok|fixed_stale_pending|settle_failed|scan_failed|nav_missing\", \"detail\", \"action\"}], \"summary\": 一句话}

约束：只允许上述两类写操作（cancel_pending、collect_signals 重试）；绝不修改持仓/净值/价格/交易记录，不创建或删除组合，不改动 lab 注册表。全部完成输出一行：调仓审计完成 ${DATE}：<各组合状态摘要>"

OUTPUT=$(dsh --profile headless "$PROMPT" 2>&1)
echo "rebalance-audit-agent: $DATE done"
echo "$OUTPUT" | tail -8
exit 0
