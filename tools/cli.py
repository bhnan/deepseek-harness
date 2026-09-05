"""tools CLI 命令面（spec §3）。

用法：./.venv/bin/python -m tools <command> [options]
退出码：0 成功 / 1 数据错误 / 2 参数错误。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# 保证可从仓库根 import pipeline/ 与 tools/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _add_date_args(p: argparse.ArgumentParser, with_start_end: bool = True) -> None:
    """公共日期参数：--asof（测试用锚点）与 --dates n / --start/--end。"""
    p.add_argument("--asof", help="按该日期取最近数据（默认今天，测试用）")
    if with_start_end:
        p.add_argument("--dates", type=int, metavar="N", help="最近 N 个交易日（缺省 5）")
        p.add_argument("--start", help="区间起点 YYYY-MM-DD（与 --end 同用）")
        p.add_argument("--end", help="区间终点 YYYY-MM-DD（与 --start 同用）")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m tools", description="A股数据访问与受控组合 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    # 层 1
    sp = sub.add_parser("dates", help="最近 N 个有数据交易日 / 区间")
    _add_date_args(sp)
    sp.add_argument("--json", action="store_true", help="输出 {dates:[...]} 而非裸数组")
    sp = sub.add_parser("latest", help="最近有数据交易日")
    sp.add_argument("--asof")

    # 层 2 快照
    sp = sub.add_parser("market", help="大盘快照（指数+宽度+量能）")
    sp.add_argument("--date", required=True)
    sp = sub.add_parser("sectors", help="申万一级行业快照/排名")
    sp.add_argument("--date", required=True)
    sp.add_argument("--top", type=int, help="前 N（按涨跌幅）")
    sp.add_argument("--bottom", type=int, help="后 N")
    sp = sub.add_parser("universe", help="股票集合单日快照")
    sp.add_argument("--date", required=True)
    sp.add_argument("--symbols", required=True, help="逗号分隔代码/名称")
    sp.add_argument("--weights", help="逗号分隔权重（缺省等权）")
    sp.add_argument("--label", default="组合")
    sp = sub.add_parser("stock", help="单只个股快照")
    sp.add_argument("--date", required=True)
    sp.add_argument("--code", required=True)
    sp = sub.add_parser("review", help="每日复盘")
    sp.add_argument("--date", required=True)
    sp = sub.add_parser("events", help="公告/快讯")
    sp.add_argument("--date", required=True)
    sp = sub.add_parser("signals", help="策略信号扫描结果")
    sp.add_argument("--date", required=True)

    # 受控写入：手工组合必须明确持仓；策略组合只读取归档信号。
    sp = sub.add_parser("portfolio-create", help="从显式持仓创建手工组合")
    sp.add_argument("--request", required=True, help="JSON: {id,name,cost_date,positions}")
    sp = sub.add_parser("portfolio-create-from-strategy", help="从归档策略信号排队创建模拟组合")
    sp.add_argument("--strategy-id", required=True)
    sp.add_argument("--signal-date", required=True)
    sp = sub.add_parser("portfolio-close", help="关闭（冻结）组合：保留账本，停止每日估值")
    sp.add_argument("--composition-id", required=True)
    sp.add_argument("--reason", default="", help="关闭原因（可选）")
    sp = sub.add_parser("portfolio-remove", help="删除组合：最终状态归档至 portfolio/backups 后移除")
    sp.add_argument("--composition-id", required=True)
    sp = sub.add_parser("lineage", help="Idea→Signal→Strategy→Composition 链路派生与一致性校验")
    sp.add_argument("--idea", default=None, help="只看某个 idea 的链路")
    sp.add_argument("--strategy", default=None, help="横向检索某个策略：绑定 + 两侧近期表现")
    sp.add_argument("--check", action="store_true", help="附带一致性校验（含声明校验）")

    # 层 2 个股专题
    sp = sub.add_parser("stock-news", help="个股相关新闻/公告（区间）")
    sp.add_argument("--code", required=True)
    _add_date_args(sp)
    sp = sub.add_parser("financials", help="个股 PIT 财报")
    sp.add_argument("--code", required=True)
    sp.add_argument("--reports", type=int, default=4, help="最近 N 期报告（缺省 4）")
    sp = sub.add_parser("valuation", help="个股估值（PE/PB/市值）")
    sp.add_argument("--code", required=True)
    _add_date_args(sp)

    # 层 3
    sp = sub.add_parser("series", help="周期统计 / K 线（stats|bars）")
    sp.add_argument("--view", required=True, help="JSON: {type:index|sector|stock|universe, symbols, weights?, label?}")
    _add_date_args(sp)
    sp.add_argument("--mode", choices=["stats", "bars"], default="stats")
    sp.add_argument("--granularity", choices=["day", "week", "month"], default="day")
    sp.add_argument("--top", type=int, default=5, help="universe set_top/bottom N")
    sp = sub.add_parser("review-digest", help="复盘周期汇总")
    _add_date_args(sp)
    sp = sub.add_parser("stock-profile", help="个股综合分析包（可选便利）")
    sp.add_argument("--code", required=True)
    _add_date_args(sp)
    sp.add_argument("--blocks", help="逗号分隔: price,bars,news,financials,valuation,snapshot（缺省全 5 块+snapshot）")

    # 回测（T1 因子模板）
    sp = sub.add_parser("backtest-factor", help="T1 个股横截面因子模板回测")
    sp.add_argument("--factor", required=True, help='因子 JSON: {"metric": "...", "args": {...}}')
    sp.add_argument("--rebalance", choices=["daily", "weekly", "monthly"], default="monthly")
    sp.add_argument("--top-n", type=int, default=5)
    sp.add_argument("--order", choices=["desc", "asc"], default="desc", help="desc=动量 asc=反转")
    sp.add_argument("--universe", default="b1", help="b1 或逗号分隔代码")
    sp.add_argument("--pos-filter", action="store_true", help="只持因子值>0")
    sp.add_argument("--filter", help='可选 DSL 布尔筛选 JSON（叶子或 {operator:AND/OR/NOT, conditions:[...]} 组合）')
    sp.add_argument("--required-fields", help='显式数据需求声明 JSON 数组（缺省自动按 factor∪filter 推导）')
    sp.add_argument("--quantiles", type=int, default=None,
                    help="因子分位组回测组数 N≥2（缺省不跑；耗时 ≈ N×单次回测）")
    sp.add_argument("--diagnostics", action="store_true", help="计算 rank-IC/因子相关/行业中性化（payload.diagnostics）")
    sp.add_argument("--industry-neutral", choices=["none", "industry_rank", "industry_neutral"],
                    default="none", help="行业中性化形态（默认 none）")
    sp.add_argument("--ic-horizons", default=None, help="rank-IC 前瞻期 JSON 数组，如 [1,5,20]")
    sp.add_argument("--start", help="回测区间起点 YYYY-MM-DD")
    sp.add_argument("--end", help="回测区间终点 YYYY-MM-DD")
    sp.add_argument("--in-sample-end", help="样本内外分段截止 YYYY-MM-DD")
    sp.add_argument("--benchmark", default="sh000905")
    sp.add_argument("--experiment-id", default="adhoc")
    sp.add_argument("--save", action="store_true", help="正式落盘 lab/runs + lab/evaluations")

    # lab-sync（实验室生命周期同步）
    sp = sub.add_parser("lab-sync", help="回测结果 → 实验室生命周期同步（Idea/Signal/Experiment/Run/Evaluation/Conclusion）")
    sp.add_argument("action_name", help="子动作: backtest|idea|signal|experiment|run|evaluation|conclusion")
    sp.add_argument("primary_id", nargs="?", help="主 id（idea_id / signal_id / experiment_id）")
    sp.add_argument("secondary_id", nargs="?", help="次 id（仅 conclusion 需要 experiment_id）")
    sp.add_argument("--data", required=True, help="JSON 参数（所有信息放这里）")

    return p


def _dates_from_args(args) -> list[str]:
    from tools import dates as dates_mod
    from tools._util import ParamError

    asof = getattr(args, "asof", None)
    start, end = getattr(args, "start", None), getattr(args, "end", None)
    n = getattr(args, "dates", None)
    if start or end:
        if not (start and end):
            raise ParamError("--start/--end 需成对使用")
        if n:
            raise ParamError("--dates 与 --start/--end 互斥")
        return dates_mod.dates(start=start, end=end, asof=asof)
    return dates_mod.dates(n=n, asof=asof)


def dispatch(args) -> dict:
    if args.cmd == "dates":
        ds = _dates_from_args(args)
        return {"dates": ds} if getattr(args, "json", False) else {"dates": ds}
    if args.cmd == "latest":
        from tools.dates import latest

        return {"date": latest(asof=args.asof)}
    if args.cmd == "market":
        from tools.snapshot import market

        return market(args.date)
    if args.cmd == "sectors":
        from tools.snapshot import sectors

        return sectors(args.date, top=args.top, bottom=args.bottom)
    if args.cmd == "universe":
        from tools.snapshot import universe

        return universe(args.date, args.symbols, weights=args.weights, label=args.label)
    if args.cmd == "stock":
        from tools.snapshot import stock

        return stock(args.date, args.code)
    if args.cmd == "review":
        from tools.snapshot import review

        return review(args.date)
    if args.cmd == "events":
        from tools.snapshot import events

        return events(args.date)
    if args.cmd == "signals":
        from tools.snapshot import signals

        return signals(args.date)
    if args.cmd == "portfolio-create":
        from tools.portfolio import create_manual

        return create_manual(args.request)
    if args.cmd == "portfolio-create-from-strategy":
        from tools.portfolio import create_from_strategy

        return create_from_strategy(
            strategy_id=args.strategy_id,
            signal_date=args.signal_date,
        )
    if args.cmd == "portfolio-close":
        from tools.portfolio import close_composition

        return close_composition(
            composition_id=args.composition_id,
            reason=args.reason or "",
        )
    if args.cmd == "portfolio-remove":
        from tools.portfolio import remove_composition

        return remove_composition(composition_id=args.composition_id)
    if args.cmd == "lineage":
        from tools.lineage import run as lineage_run

        return lineage_run(idea_id=args.idea, check=args.check, strategy_id=args.strategy)
    if args.cmd == "stock-news":
        from tools.stock_extra import stock_news

        return stock_news(args.code, _dates_from_args(args))
    if args.cmd == "financials":
        from tools.stock_extra import financials

        return financials(args.code, reports=args.reports)
    if args.cmd == "valuation":
        from tools.stock_extra import valuation

        return valuation(args.code, _dates_from_args(args))
    if args.cmd == "series":
        from tools.series import series

        return series(args.view, _dates_from_args(args), mode=args.mode,
                      granularity=args.granularity, top_n=args.top)
    if args.cmd == "review-digest":
        from tools.series import review_digest

        return review_digest(_dates_from_args(args))
    if args.cmd == "stock-profile":
        from tools.series import stock_profile

        return stock_profile(args.code, _dates_from_args(args), blocks=args.blocks)
    if args.cmd == "backtest-factor":
        from tools.backtest_factor import run_backtest

        return run_backtest(
            args.factor, rebalance=args.rebalance, top_n=args.top_n, order=args.order,
            universe=args.universe, pos_filter=args.pos_filter,
            filter_expr=args.filter, start=args.start, end=args.end,
            in_sample_end=args.in_sample_end, benchmark=args.benchmark,
            save=args.save, experiment_id=args.experiment_id,
            required_fields=args.required_fields, quantiles=args.quantiles,
            diagnostics=args.diagnostics, industry_mode=args.industry_neutral,
            ic_horizons=args.ic_horizons)
    if args.cmd == "lab-sync":
        from tools.lab_sync import build_parser as lab_sync_parser, dispatch_cmd

        lab_args_list = [args.action_name]
        if args.primary_id:
            lab_args_list.append(args.primary_id)
        if args.secondary_id:
            lab_args_list.append(args.secondary_id)
        lab_args_list.extend(["--data", args.data])
        lab_parsed = lab_sync_parser().parse_args(lab_args_list)
        return dispatch_cmd(lab_parsed)
    raise ValueError(f"unknown command: {args.cmd}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    from tools._util import emit, fail, DataError, ParamError

    try:
        emit(dispatch(args))
        return 0
    except ParamError as e:
        fail(e, 2)
    except DataError as e:
        fail(e, 1)
    except Exception as e:  # 未预期错误：仍走 JSON 错误 + 退出码 1
        fail(f"internal: {e}", 1)
    return 1


if __name__ == "__main__":
    sys.exit(main())
