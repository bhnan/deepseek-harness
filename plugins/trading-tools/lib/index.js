/**
 * @bhn/trading-tools — 把 A 股数据访问 CLI（/root/bhn/trading/tools/）注册为 DSH 原生工具。
 *
 * 用法：Agent 在 skill 流程之外，直接以工具方式调用（如 trading_dates、trading_series）。
 * 每个命令一个工具：handler 用 .venv python 执行 `python -m tools <cmd> ...`，返回 stdout JSON。
 * 除两个受控写入工具外，其余工具只读。受控写入只能创建可审计的组合账本记录。
 */
import { execFileSync } from "node:child_process";
import { defineTool } from "@deepseek-ai/dsh-tools";
import z from "@deepseek-ai/schemastery";

const name = "trading-tools";
const inject = ["tools"];

const Config = z.object({
  repoRoot: z.string().default("/root/bhn/trading"),
  timeoutMs: z.number().default(60000),
});

// 工具定义表：每个命令的参数（flag 与 CLI 对齐）
const S = { type: "string" };
const N = { type: "number" };
const P = (flag, required = false, description = "") => ({ flag, required, description });

const COMMANDS = [
  {
    cmd: "dates", tool: "trading_dates",
    description: "取最近 N 个有数据的交易日，或 [start,end] 区间内有数据的交易日。N 缺省 5；asof 指定锚点日期。",
    params: {
      dates: P("--dates", false, "最近 N 个交易日（缺省 5）"),
      start: P("--start", false, "区间起点 YYYY-MM-DD（与 end 同用）"),
      end: P("--end", false, "区间终点 YYYY-MM-DD（与 start 同用）"),
      asof: P("--asof", false, "按该日期取最近数据（默认今天）"),
    },
  },
  {
    cmd: "latest", tool: "trading_latest",
    description: "最近有数据交易日（自动回退）。",
    params: { asof: P("--asof") },
  },
  {
    cmd: "market", tool: "trading_market",
    description: "某日大盘快照：5 大指数（最新价/涨跌幅/成交额）+ 市场宽度（涨跌家数/涨跌停/两市成交额）。",
    params: { date: P("--date", true, "交易日 YYYY-MM-DD") },
  },
  {
    cmd: "sectors", tool: "trading_sectors",
    description: "某日申万一级行业快照，按涨跌幅排序；top/bottom 截断（缺省返回全量 31 个）。",
    params: {
      date: P("--date", true),
      top: P("--top", false, "前 N 名（涨跌幅最大）"),
      bottom: P("--bottom", false, "后 N 名（涨跌幅最小）"),
    },
  },
  {
    cmd: "universe", tool: "trading_universe",
    description: "某日股票集合单日快照（组合/信号候选）：成分股行情 + 集合统计（涨跌家数/平均/加权/top/bottom）。symbols 逗号分隔，可传名称。",
    params: {
      date: P("--date", true),
      symbols: P("--symbols", true, "逗号分隔代码/名称"),
      weights: P("--weights", false, "逗号分隔权重（缺省等权）"),
      label: P("--label", false, "集合名"),
    },
  },
  {
    cmd: "stock", tool: "trading_stock",
    description: "某日单只个股快照：最新价/涨跌幅/昨收/开高低/量额。",
    params: { date: P("--date", true), code: P("--code", true, "代码或名称") },
  },
  {
    cmd: "review", tool: "trading_review",
    description: "某日盘后复盘：summary/regime/trend/risk_level/市场/板块/新闻要点/watch_points。",
    params: { date: P("--date", true) },
  },
  {
    cmd: "events", tool: "trading_events",
    description: "某日公告/快讯（自选范围公告 + 全局快讯）。",
    params: { date: P("--date", true) },
  },
  {
    cmd: "signals", tool: "trading_signals",
    description: "某日策略信号扫描结果（status/参与扫描策略数/各策略信号）。",
    params: { date: P("--date", true) },
  },
  {
    cmd: "portfolio-create", tool: "trading_create_composition",
    description: "受控写入：用明确持仓清单（股票与数量）创建手工持仓组合；成本统一读取 cost_date 的收盘价，不接受调用方给出的价格或权重。",
    timeout: 30000,
    params: {
      request: P("--request", true, "JSON: {id,name,cost_date,positions:[{symbol,quantity,name?}]}"),
    },
  },
  {
    cmd: "portfolio-create-from-strategy", tool: "trading_create_composition_from_strategy",
    description: "受控写入：从指定日期已归档的策略信号创建模拟组合。候选只能来自归档策略信号，信号日收盘决定、下一交易日开盘成交。",
    timeout: 30000,
    params: {
      strategy_id: P("--strategy-id", true, "归档信号中的策略 ID"),
      signal_date: P("--signal-date", true, "信号交易日 YYYY-MM-DD"),
    },
  },
  {
    cmd: "stock-news", tool: "trading_stock_news",
    description: "某股区间相关公告 + 快讯（按代码/简称匹配），时间线输出。",
    params: {
      code: P("--code", true),
      dates: P("--dates", false, "最近 N 个交易日"),
      start: P("--start"), end: P("--end"), asof: P("--asof"),
    },
  },
  {
    cmd: "financials", tool: "trading_financials",
    description: "某股 PIT 利润表：最近 N 期（缺省 4）营收/净利/扣非/同比/EPS，含 notice_date 时点。",
    params: { code: P("--code", true), reports: P("--reports", false, "报告期数（缺省 4）") },
  },
  {
    cmd: "valuation", tool: "trading_valuation",
    description: "某股估值：PE_TTM/PB/总市值 逐日序列 + period 统计 + coverage（数据陈旧度）。",
    params: {
      code: P("--code", true),
      dates: P("--dates"), start: P("--start"), end: P("--end"), asof: P("--asof"),
    },
  },
  {
    cmd: "series", tool: "trading_series",
    description: "周期视图（层3）：把 N 天变成一个周期——stats（首尾/高低/涨跌天数/波动/持续性）或 bars（K线）。view 为 JSON：{type:index|sector|stock|universe, symbols, weights?, label?}。",
    params: {
      view: P("--view", true, "JSON 视图定义"),
      dates: P("--dates", false, "最近 N 个交易日（缺省 5）"),
      start: P("--start"), end: P("--end"), asof: P("--asof"),
      mode: P("--mode", false, "stats 或 bars（缺省 stats）"),
      granularity: P("--granularity", false, "day/week/month（缺省 day）"),
      top: P("--top", false, "universe set_top/bottom N（缺省 5）"),
    },
  },
  {
    cmd: "review-digest", tool: "trading_review_digest",
    description: "复盘周期汇总：逐日复盘 + regime/trend/risk 演变（转向/是否一致/风险升级）。",
    params: { dates: P("--dates"), start: P("--start"), end: P("--end"), asof: P("--asof") },
  },
  {
    cmd: "stock-profile", tool: "trading_stock_profile",
    description: "个股综合分析包（可选便利）：一次拿 price stats + K线 + 新闻 + 财报 + 估值 + 最新快照；blocks 可裁剪。",
    params: {
      code: P("--code", true),
      dates: P("--dates"), asof: P("--asof"),
      blocks: P("--blocks", false, "逗号分隔: price,bars,news,financials,valuation,snapshot"),
    },
  },
  {
    cmd: "backtest-factor", tool: "trading_backtest_factor",
    description: "T1 因子模板回测：因子 DSL({metric,args}) 对 B1 池/自定义池做横截面排序，持 TopN（desc=动量 asc=反转），输出年化/超额/夏普/回撤/月度超额t/样本内外。save=true 正式落盘 lab/runs（不可变）。全池年回测约 10s。",
    timeout: 180000,
    params: {
      factor: P("--factor", true, '因子 JSON: {"metric":"return|volatility|high_gap|pos_ratio|volume_ratio|beta|resid_momentum|...", "args":{"window":N}}'),
      rebalance: P("--rebalance", false, "daily/weekly/monthly（缺省 monthly）"),
      top_n: P("--top-n", false, "持有只数（缺省 5）"),
      order: P("--order", false, "desc=动量（强者优先） asc=反转（弱者优先）"),
      universe: P("--universe", false, "b1（缺省）或逗号分隔代码"),
      pos_filter: P("--pos-filter", false, "只持因子值>0（布尔）"),
      filter: P("--filter", false, "可选 DSL 布尔筛选 JSON"),
      start: P("--start"), end: P("--end"),
      in_sample_end: P("--in-sample-end", false, "样本内外分段截止"),
      benchmark: P("--benchmark", false, "基准指数（缺省 sh000905 中证500）"),
      experiment_id: P("--experiment-id", false, "落盘目录名（缺省 adhoc）"),
      save: P("--save", false, "true=正式落盘 lab（布尔）"),
    },
  },
  {
    cmd: "lab-sync", tool: "trading_lab_sync",
    description: "实验室生命周期同步：把因子回测/验证结果写入 lab/，自动创建或更新 Idea→Signal→Experiment→Run→Evaluation→Conclusion 全链路。backtest 子命令一键完成全部 6 步。也可单独更新某一步（idea/signal/experiment/run/evaluation/conclusion）。返回 JSON 含创建的各对象 ID。",
    timeout: 30000,
    params: {
      action_name: P("action_name", true, "子动作: backtest（全链路一键同步）| idea（更新 Idea）| signal（创建 Signal）| experiment（创建 Experiment）| run（创建 Run）| evaluation（创建 Evaluation）| conclusion（创建 Conclusion）"),
      primary_id: P("primary_id", false, "主 id：backtest/idea/signal 用 idea_id；experiment 用 signal_id；run/evaluation 用 experiment_id"),
      secondary_id: P("secondary_id", false, "次 id：仅 conclusion 需要，传 experiment_id"),
      data: P("--data", true, 'JSON 参数串：所有参数放这里。backtest 用法示例：{"factor":{"metric":"return","args":{"window":5}},"start":"2020-01-02","end":"2026-08-28","annual_return":0.2672,"sharpe":0.907,"excess":0.2039,"max_drawdown":0.4151,"benchmark_return":0.0633,"total_return":3.5488,"benchmark_total":0.4808,"monthly_excess_t":2.1996,"monthly_excess_mean":0.01654,"benchmark":"sh000905","trading_days":1614,"signal_name":"short_term_reversal_5d","statement":"短期反转...","verdict":"inconclusive","confidence":"medium","summary":"...","idea_status":"testing","idea_note":"...","supporting_evidence":["..."],"limitations":["..."],"applicable_conditions":["..."],"failure_conditions":["..."],"next_experiments":["..."]}'),
    },
  },
];

const NORMAL_NUMBER_KEYS = new Set(["dates", "reports", "top", "bottom", "top_n"]);
const BOOL_KEYS = new Set(["pos_filter", "save"]);

function runCli(repoRoot, python, cmd, params, timeoutMs) {
  const entry = COMMANDS.find((c) => c.cmd === cmd);
  const argv = ["-m", "tools", cmd];
  for (const [key, def] of Object.entries(entry.params)) {
    const v = params[key];
    if (v === undefined || v === null || v === "") continue;
    if (BOOL_KEYS.has(key) || def.type === "boolean") {
      if (v === true || v === "true") argv.push(def.flag);   // store_true：只推旗标
      continue;
    }
    // 位置参数（flag 不以 -- 开头）：只推值，不推 flag 名
    if (typeof def.flag === "string" && !def.flag.startsWith("--")) {
      argv.push(String(v));
    } else {
      argv.push(def.flag, String(v));
    }
  }
  const timeout = Math.max(timeoutMs, entry.timeout || 0);
  try {
    const out = execFileSync(python, argv, {
      cwd: repoRoot, timeout, encoding: "utf8", maxBuffer: 16 * 1024 * 1024,
    });
    return JSON.parse(out);
  } catch (e) {
    const err = String(e.stderr || e.message || "").trim();
    const status = e.status != null ? e.status : 1;
    return { error: err || "trading-cli 执行失败", exit_code: status };
  }
}

function apply(ctx, config = {}) {
  const repoRoot = config.repoRoot || "/root/bhn/trading";
  const python = `${repoRoot}/.venv/bin/python`;
  const timeoutMs = config.timeoutMs || 60000;

  const disposers = COMMANDS.map((c) => {
    const parameters = {};
    for (const [key, def] of Object.entries(c.params)) {
      const type = BOOL_KEYS.has(key) ? "boolean"
        : (NORMAL_NUMBER_KEYS.has(key) || key === "top") ? "number" : "string";
      const spec = { type, description: def.description };
      if (def.required) spec.required = true;
      parameters[key] = spec;
    }
    return ctx.tools.register(defineTool({
      name: c.tool,
      description: c.description,
      parameters,
      output: {
        schema: { type: "object", additionalProperties: true },
        render: (args, value) => [{ type: "text", text: JSON.stringify(value, null, 1) }],
      },
      execute: async (args) => runCli(repoRoot, python, c.cmd, args || {}, timeoutMs),
    }));
  });

  ctx.on("dispose", () => {
    for (const d of disposers) {
      if (typeof d === "function") d();
    }
  });
}

export { Config, apply, inject, name };
export default { Config, apply, inject, name };
