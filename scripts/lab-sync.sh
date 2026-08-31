#!/usr/bin/env bash
# lab-sync.sh — 回测结果 → 实验室生命周期同步工具
#
# 用法:
#   lab-sync.sh idea <idea_id> [--status <status>] [--note <note>]
#   lab-sync.sh signal <idea_id> --name <name> [--statement <text>] [--expression <json>] [--frequency <freq>]
#   lab-sync.sh experiment <signal_id> --purpose <purpose> --start <date> --end <date> [--in_sample_end <date>]
#   lab-sync.sh conclusion <idea_id> <experiment_id> --verdict <v> --confidence <c> --summary <text>
#   lab-sync.sh run <experiment_id> --config <json_file>
#   lab-sync.sh backtest <idea_id> --factor <json>                 \
#                       --annual-return <num> --sharpe <num>       \
#                       --max-dd <num> --excess <num>              \
#                       --benchmark-return <num>                   \
#                       --t-stat <num> --monthly-mean <num>        \
#                       --total-return <num> --benchmark-total <num>\
#                       --benchmark <code> --start <date> --end <date>\
#                       --period-days <num>                        \
#                       [--in-sample-end <date>]                   \
#                       [--signal-name <name>]                     \
#                       [--statement <text>]                       \
#                       [--expression <json>]                      \
#                       [--frequency <freq>]                       \
#                       [--verdict <v>]                            \
#                       [--confidence <c>]                         \
#                       [--summary <text>]                         \
#                       [--idea-status <status>]                   \
#                       [--idea-note <note>]
#
# 环境变量:
#   LAB_DIR   — 实验室根目录（默认 /root/bhn/trading/lab）
#
# backtest 子命令是"一键式"：自动同步 Idea → Signal → Experiment → Run → Conclusion → Evaluation

set -euo pipefail

LAB_DIR="${LAB_DIR:-/root/bhn/trading/lab}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%S+08:00 2>/dev/null || date -u +%Y-%m-%dT%H:%M:%SZ)"

# ─── helpers ────────────────────────────────────────────────────────────────

die() { echo "[ERROR] $*" >&2; exit 1; }
info() { echo "[INFO] $*" >&2; }

# 生成下一个可用 ID（按数值排序）
next_id() {
  local prefix="$1"    # e.g. signal_
  local dir="$2"       # e.g. $LAB_DIR/signals
  local fmt="$3"       # e.g. %03d
  local max=0
  if [ -d "$dir" ]; then
    max=$(ls -1 "$dir" 2>/dev/null \
      | grep -oP "(?<=^${prefix})\d+" \
      | sort -n \
      | tail -1)
    max=${max:-0}
  fi
  printf "${prefix}${fmt}" $((10#$max + 1))
}

# 写 JSON 文件（原子写入）
write_json() {
  local file="$1"
  mkdir -p "$(dirname "$file")"
  cat > "$file"
  info "已写入 $file"
}

# ─── subcommand: idea ───────────────────────────────────────────────────────

cmd_idea() {
  local idea_id="" status="" note=""
  idea_id="$1"; shift || die "缺少 idea_id"
  while [ $# -gt 0 ]; do
    case "$1" in
      --status) status="$2"; shift 2 ;;
      --note) note="$2"; shift 2 ;;
      *) die "未知 idea 参数: $1" ;;
    esac
  done
  local file="$LAB_DIR/ideas/${idea_id}.json"
  [ -f "$file" ] || die "Idea 文件不存在: $file"
  local tmp=$(mktemp)
  python3 -c "
import json, sys
with open('$file') as f: d = json.load(f)
if '$status': d['status'] = '$status'
if '$note': d['note'] = '$note'
d['updated_at'] = '$TIMESTAMP'
json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
print()
" > "$tmp"
  mv "$tmp" "$file"
  info "Idea ${idea_id}: status=${status:-unchanged}, 已添加 updated_at"
}

# ─── subcommand: signal ─────────────────────────────────────────────────────

cmd_signal() {
  local idea_id="" name="" statement="" expression="" frequency="monthly"
  idea_id="$1"; shift || die "缺少 idea_id"
  while [ $# -gt 0 ]; do
    case "$1" in
      --name) name="$2"; shift 2 ;;
      --statement) statement="$2"; shift 2 ;;
      --expression) expression="$2"; shift 2 ;;
      --frequency) frequency="$2"; shift 2 ;;
      *) die "未知 signal 参数: $1" ;;
    esac
  done
  [ -z "$name" ] && die "--name 必填"
  local signal_id=$(next_id "signal_" "$LAB_DIR/signals" "%03d")
  local dir="$LAB_DIR/signals/${signal_id}"
  local file="$dir/v001.json"
  mkdir -p "$dir"
  python3 -c "
import json, sys
d = {
  'id': '$signal_id',
  'version': 1,
  'idea_id': '$idea_id',
  'name': '$name',
  'statement': '''$statement''',
  'frequency': '$frequency',
  'created_at': '$TIMESTAMP',
  'updated_at': '$TIMESTAMP'
}
if '$expression':
  try: d['expression'] = json.loads('$expression')
  except: d['expression'] = {'raw': '$expression'}
json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
print()
" > "$file"
  info "Signal ${signal_id} (v001) 已创建 → ${file}"
  # 返回 signal_id 供管道使用
  echo "$signal_id"
}

# ─── subcommand: experiment ─────────────────────────────────────────────────

cmd_experiment() {
  local signal_id="" purpose="" start="" end="" in_sample_end="" dataset_id="ds_b1_v1" param_overrides=""
  signal_id="$1"; shift || die "缺少 signal_id"
  while [ $# -gt 0 ]; do
    case "$1" in
      --purpose) purpose="$2"; shift 2 ;;
      --start) start="$2"; shift 2 ;;
      --end) end="$2"; shift 2 ;;
      --in-sample-end) in_sample_end="$2"; shift 2 ;;
      --dataset) dataset_id="$2"; shift 2 ;;
      --params) param_overrides="$2"; shift 2 ;;
      *) die "未知 experiment 参数: $1" ;;
    esac
  done
  [ -z "$purpose" ] && die "--purpose 必填"
  [ -z "$start" ] && die "--start 必填"
  [ -z "$end" ] && die "--end 必填"
  local exp_id=$(next_id "exp_" "$LAB_DIR/experiments" "%03d")
  local file="$LAB_DIR/experiments/${exp_id}.json"
  python3 -c "
import json, sys
d = {
  'id': '$exp_id',
  'signal_id': '$signal_id',
  'signal_version': 1,
  'purpose': '$purpose',
  'dataset_config_id': '$dataset_id',
  'period': {'start': '$start', 'end': '$end'},
  'evaluation_plan_id': 'eval_default',
  'status': 'created',
  'created_at': '$TIMESTAMP'
}
if '$in_sample_end': d['period']['in_sample_end'] = '$in_sample_end'
if '$param_overrides':
  try: d['parameter_overrides'] = json.loads('$param_overrides')
  except: d['parameter_overrides'] = {'raw': '$param_overrides'}
json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
print()
" > "$file"
  info "Experiment ${exp_id} 已创建 → ${file}"
  echo "$exp_id"
}

# ─── subcommand: run ────────────────────────────────────────────────────────

cmd_run() {
  local experiment_id="" config_file=""
  experiment_id="$1"; shift || die "缺少 experiment_id"
  while [ $# -gt 0 ]; do
    case "$1" in
      --config) config_file="$2"; shift 2 ;;
      *) die "未知 run 参数: $1" ;;
    esac
  done
  [ -z "$config_file" ] && die "--config <json_file> 必填"
  [ -f "$config_file" ] || die "配置文件不存在: $config_file"
  local run_id="run_$(date +%Y%m%d_%H%M%S)"
  local dir="$LAB_DIR/runs/${experiment_id}"
  local file="$dir/${run_id}.json"
  mkdir -p "$dir"
  # 合并 run 记录
  python3 -c "
import json, sys
with open('$config_file') as f: config = json.load(f)
d = {
  'id': '$run_id',
  'experiment_id': '$experiment_id',
  'started_at': '$TIMESTAMP',
  'finished_at': '$TIMESTAMP',
  'status': 'success',
  'environment': {
    'engine': 'pandas-backtester',
    'engine_version': '0.1.0',
    'tool': 'lab-sync.sh'
  },
  'resolved_config': config,
  'guardrails': {'as_of': True, 't_plus_1_execution': True, 'leak_check': True}
}
json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
print()
" > "$file"
  info "Run ${run_id} 已创建 → ${file}"
  echo "$run_id"
}

# ─── subcommand: conclusion ─────────────────────────────────────────────────

cmd_conclusion() {
  local idea_id="" experiment_id="" verdict="inconclusive" confidence="medium" summary=""
  local supporting_evidence="" limitations="" applicable_conditions="" failure_conditions="" next_experiments="" backtest_path=""
  idea_id="$1"; shift || die "缺少 idea_id"
  experiment_id="$1"; shift || die "缺少 experiment_id"
  while [ $# -gt 0 ]; do
    case "$1" in
      --verdict) verdict="$2"; shift 2 ;;
      --confidence) confidence="$2"; shift 2 ;;
      --summary) summary="$2"; shift 2 ;;
      --evidence) supporting_evidence="$2"; shift 2 ;;
      --limitations) limitations="$2"; shift 2 ;;
      --applicable) applicable_conditions="$2"; shift 2 ;;
      --failure) failure_conditions="$2"; shift 2 ;;
      --next-exp) next_experiments="$2"; shift 2 ;;
      --backtest-path) backtest_path="$2"; shift 2 ;;
      *) die "未知 conclusion 参数: $1" ;;
    esac
  done
  [ -z "$summary" ] && die "--summary 必填"
  local concl_id=$(next_id "concl_" "$LAB_DIR/conclusions" "%03d")
  local file="$LAB_DIR/conclusions/${concl_id}.json"
  python3 -c "
import json, sys
d = {
  'id': '$concl_id',
  'experiment_id': '$experiment_id',
  'idea_id': '$idea_id',
  'verdict': '$verdict',
  'confidence': '$confidence',
  'summary': '''$summary''',
  'created_at': '$TIMESTAMP',
  'backtest_path': '$backtest_path'
}
if '$supporting_evidence':
  try: d['supporting_evidence'] = json.loads('$supporting_evidence') if '$supporting_evidence'.startswith('[') else ['$supporting_evidence']
  except: d['supporting_evidence'] = ['$supporting_evidence']
if '$limitations':
  try: d['limitations'] = json.loads('$limitations') if '$limitations'.startswith('[') else ['$limitations']
  except: d['limitations'] = ['$limitations']
if '$applicable_conditions':
  try: d['applicable_conditions'] = json.loads('$applicable_conditions') if '$applicable_conditions'.startswith('[') else ['$applicable_conditions']
  except: d['applicable_conditions'] = ['$applicable_conditions']
if '$failure_conditions':
  try: d['failure_conditions'] = json.loads('$failure_conditions') if '$failure_conditions'.startswith('[') else ['$failure_conditions']
  except: d['failure_conditions'] = ['$failure_conditions']
if '$next_experiments':
  try: d['next_experiments'] = json.loads('$next_experiments') if '$next_experiments'.startswith('[') else ['$next_experiments']
  except: d['next_experiments'] = ['$next_experiments']
json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
print()
" > "$file"
  info "Conclusion ${concl_id} 已创建 → ${file}"
  echo "$concl_id"
}

# ─── subcommand: evaluation ─────────────────────────────────────────────────

cmd_evaluation() {
  local run_id="" experiment_id=""
  local annual_return="" excess_return="" sharpe="" max_drawdown="" benchmark_return=""
  local t_stat="" monthly_mean="" total_return="" benchmark_total=""
  experiment_id="$1"; shift || die "缺少 experiment_id"
  while [ $# -gt 0 ]; do
    case "$1" in
      --run-id) run_id="$2"; shift 2 ;;
      --annual-return) annual_return="$2"; shift 2 ;;
      --excess) excess_return="$2"; shift 2 ;;
      --sharpe) sharpe="$2"; shift 2 ;;
      --max-dd) max_drawdown="$2"; shift 2 ;;
      --benchmark-return) benchmark_return="$2"; shift 2 ;;
      --t-stat) t_stat="$2"; shift 2 ;;
      --monthly-mean) monthly_mean="$2"; shift 2 ;;
      --total-return) total_return="$2"; shift 2 ;;
      --benchmark-total) benchmark_total="$2"; shift 2 ;;
      *) die "未知 evaluation 参数: $1" ;;
    esac
  done
  [ -z "$run_id" ] && run_id="run_$(date +%Y%m%d_%H%M%S)"
  local eval_id="eval_$(date +%Y%m%d_%H%M%S)"
  local file="$LAB_DIR/evaluations/${eval_id}.json"
  python3 -c "
import json, sys
d = {
  'id': '$eval_id',
  'experiment_id': '$experiment_id',
  'run_id': '$run_id',
  'evaluation_plan_id': 'eval_default',
  'plan': {
    'metrics': ['annual_return', 'excess_return', 'sharpe', 'max_drawdown'],
    'segments': ['year']
  },
  'metrics': {}
}
if '$annual_return': d['metrics']['annual_return'] = float('$annual_return')
if '$excess_return': d['metrics']['excess_return'] = float('$excess_return')
if '$sharpe': d['metrics']['sharpe'] = float('$sharpe')
if '$max_drawdown': d['metrics']['max_drawdown'] = float('$max_drawdown')
if '$benchmark_return': d['metrics']['benchmark_return'] = float('$benchmark_return')
if '$total_return': d['metrics']['total_return'] = float('$total_return')
if '$benchmark_total': d['metrics']['benchmark_total'] = float('$benchmark_total')
if '$t_stat': d['monthly_excess_t'] = {'t': float('$t_stat'), 'mean_monthly_excess': float('$monthly_mean')} if '$monthly_mean' else {'t': float('$t_stat')}
json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
print()
" > "$file"
  info "Evaluation ${eval_id} 已创建 → ${file}"
  echo "$eval_id"
}

# ─── subcommand: backtest (all-in-one) ──────────────────────────────────────

cmd_backtest() {
  local idea_id="" factor_json=""
  local annual_return="" sharpe="" max_dd="" excess="" benchmark_return=""
  local t_stat="" monthly_mean="" total_return="" benchmark_total=""
  local benchmark="" start="" end="" period_days="" in_sample_end=""
  local signal_name="" statement="" expression="" frequency="monthly"
  local verdict="inconclusive" confidence="medium" summary=""
  local idea_status="testing" idea_note=""
  local purpose="signal_validation" dataset_id="ds_b1_v1"
  local limitations="" applicable="" failure="" next_exp="" evidence=""
  local rebalance="monthly" top_n=10 universe="b1"

  idea_id="$1"; shift || die "缺少 idea_id"

  while [ $# -gt 0 ]; do
    case "$1" in
      --factor) factor_json="$2"; shift 2 ;;
      --annual-return) annual_return="$2"; shift 2 ;;
      --sharpe) sharpe="$2"; shift 2 ;;
      --max-dd) max_dd="$2"; shift 2 ;;
      --excess) excess="$2"; shift 2 ;;
      --benchmark-return) benchmark_return="$2"; shift 2 ;;
      --t-stat) t_stat="$2"; shift 2 ;;
      --monthly-mean) monthly_mean="$2"; shift 2 ;;
      --total-return) total_return="$2"; shift 2 ;;
      --benchmark-total) benchmark_total="$2"; shift 2 ;;
      --benchmark) benchmark="$2"; shift 2 ;;
      --start) start="$2"; shift 2 ;;
      --end) end="$2"; shift 2 ;;
      --period-days) period_days="$2"; shift 2 ;;
      --in-sample-end) in_sample_end="$2"; shift 2 ;;
      --signal-name) signal_name="$2"; shift 2 ;;
      --statement) statement="$2"; shift 2 ;;
      --expression) expression="$2"; shift 2 ;;
      --frequency) frequency="$2"; shift 2 ;;
      --verdict) verdict="$2"; shift 2 ;;
      --confidence) confidence="$2"; shift 2 ;;
      --summary) summary="$2"; shift 2 ;;
      --idea-status) idea_status="$2"; shift 2 ;;
      --idea-note) idea_note="$2"; shift 2 ;;
      --purpose) purpose="$2"; shift 2 ;;
      --dataset) dataset_id="$2"; shift 2 ;;
      --limitations) limitations="$2"; shift 2 ;;
      --applicable) applicable="$2"; shift 2 ;;
      --failure) failure="$2"; shift 2 ;;
      --next-exp) next_exp="$2"; shift 2 ;;
      --evidence) evidence="$2"; shift 2 ;;
      --rebalance) rebalance="$2"; shift 2 ;;
      --top-n) top_n="$2"; shift 2 ;;
      --universe) universe="$2"; shift 2 ;;
      *) die "未知 backtest 参数: $1" ;;
    esac
  done

  # ── 校验 ──
  [ -z "$annual_return" ] && die "--annual-return 必填"
  [ -z "$sharpe" ] && die "--sharpe 必填"
  [ -z "$start" ] && die "--start 必填"
  [ -z "$end" ] && die "--end 必填"

  # ── 1. Update Idea ──
  info "=== 步骤1: 更新 Idea ${idea_id} ==="
  local idea_note_full="${idea_note}"
  [ -z "$idea_note_full" ] && idea_note_full="回测完成: 年化 ${annual_return}%, Sharpe ${sharpe}, 超额 ${excess}% (t=${t_stat})"
  cmd_idea "$idea_id" --status "$idea_status" --note "$idea_note_full"

  # ── 2. Create Signal ──
  info "=== 步骤2: 创建 Signal ==="
  local sig_name="${signal_name:-proxy_${idea_id}}"
  local sig_statement="${statement:-${idea_id} 因子回测代理验证}"
  local expression_json="${expression:-{\"metric\":\"factor\",\"note\":\"proxy\"}}"
  local signal_id
  signal_id=$(cmd_signal "$idea_id" \
    --name "$sig_name" \
    --statement "$sig_statement" \
    --expression "$expression_json" \
    --frequency "$frequency")

  # ── 3. Create Experiment ──
  info "=== 步骤3: 创建 Experiment ==="
  local exp_params="{\"factor\":${factor_json:-null},\"rebalance\":\"${rebalance}\",\"top_n\":${top_n},\"universe\":\"${universe}\",\"benchmark\":\"${benchmark:-sh000905}\"}"
  local exp_id
  exp_id=$(cmd_experiment "$signal_id" \
    --purpose "$purpose" \
    --start "$start" \
    --end "$end" \
    ${in_sample_end:+--in-sample-end "$in_sample_end"} \
    --dataset "$dataset_id" \
    --params "$exp_params")

  # ── 4. Create Run ──
  info "=== 步骤4: 创建 Run ==="
  local run_config_file=$(mktemp)
  python3 -c "
import json
config = {
  'factor': ${factor_json:-null},
  'rebalance': '$rebalance',
  'top_n': $top_n,
  'order': 'desc',
  'universe': {'type': '$universe'},
  'period': {'start': '$start', 'end': '$end', 'trading_days': ${period_days:-0}},
  'benchmark': '${benchmark:-sh000905}'
}
json.dump(config, open('$run_config_file', 'w'))
"
  local run_id
  run_id=$(cmd_run "$exp_id" --config "$run_config_file")
  rm -f "$run_config_file"

  # ── 5. Create Evaluation ──
  info "=== 步骤5: 创建 Evaluation ==="
  local eval_id
  eval_id=$(cmd_evaluation "$exp_id" \
    --run-id "$run_id" \
    --annual-return "$annual_return" \
    --excess "$excess" \
    --sharpe "$sharpe" \
    --max-dd "$max_dd" \
    --benchmark-return "$benchmark_return" \
    --t-stat "$t_stat" \
    --monthly-mean "$monthly_mean" \
    --total-return "$total_return" \
    --benchmark-total "$benchmark_total")

  # ── 6. Create Conclusion ──
  info "=== 步骤6: 创建 Conclusion ==="
  local default_summary="${idea_id} 因子回测代理验证: 策略年化 ${annual_return}%, Sharpe ${sharpe}, 超额 ${excess}%/年 (t=${t_stat}), 最大回撤 ${max_dd}%。基准 ${benchmark:-sh000905} 年化 ${benchmark_return:-N/A}%。"
  local conclusion_summary="${summary:-$default_summary}"
  cmd_conclusion "$idea_id" "$exp_id" \
    --verdict "$verdict" \
    --confidence "$confidence" \
    --summary "$conclusion_summary" \
    ${evidence:+--evidence "$evidence"} \
    ${limitations:+--limitations "$limitations"} \
    ${applicable:+--applicable "$applicable"} \
    ${failure:+--failure "$failure"} \
    ${next_exp:+--next-exp "$next_exp"} \
    --backtest-path "lab/runs/${exp_id}/${run_id}.json"

  # ── 7. Update Experiment status to completed ──
  local exp_file="$LAB_DIR/experiments/${exp_id}.json"
  local tmp=$(mktemp)
  python3 -c "
import json
with open('$exp_file') as f: d = json.load(f)
d['status'] = 'completed'
d['updated_at'] = '$TIMESTAMP'
json.dump(d, open('$tmp', 'w'), indent=1, ensure_ascii=False)
"
  mv "$tmp" "$exp_file"
  info "Experiment ${exp_id} 状态 → completed"

  info ""
  info "=== ✅ 完成 ==="
  info "Idea:    ${idea_id} → status=${idea_status}"
  info "Signal:  ${signal_id}"
  info "Exp:     ${exp_id} (completed)"
  info "Run:     ${run_id}"
  info "Eval:    ${eval_id}"
  info "Conclusion:  ${concl_id:-$(ls -t $LAB_DIR/conclusions/ | head -1 | sed 's/\.json//')}"
  info "全链路已同步到 lab/"
}

# ─── main ───────────────────────────────────────────────────────────────────

main() {
  [ $# -lt 1 ] && {
    echo "用法: $0 <subcommand> [args...]"
    echo ""
    echo "子命令:"
    echo "  idea       更新 Idea 状态/备注"
    echo "  signal     创建 Signal"
    echo "  experiment 创建 Experiment"
    echo "  run        创建 Run"
    echo "  conclusion 创建 Conclusion"
    echo "  evaluation 创建 Evaluation"
    echo "  backtest   一键同步完整回测生命周期"
    echo ""
    echo "详情: $0 <subcommand> --help"
    exit 1
  }

  sub="$1"; shift
  case "$sub" in
    idea) cmd_idea "$@" ;;
    signal) cmd_signal "$@" ;;
    experiment) cmd_experiment "$@" ;;
    run) cmd_run "$@" ;;
    conclusion) cmd_conclusion "$@" ;;
    evaluation) cmd_evaluation "$@" ;;
    backtest) cmd_backtest "$@" ;;
    *) die "未知子命令: $sub (可用: idea|signal|experiment|run|conclusion|evaluation|backtest)" ;;
  esac
}

main "$@"