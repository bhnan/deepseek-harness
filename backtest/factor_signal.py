"""factor_signal 共享解析层（iter2-spec §2 需求六，唯一实现）。

回测模板（tools/backtest_factor.py）与每日信号扫描（pipeline/collect_signals.py）
共用的解析/求值实现：
- collect_required()：递归收集 factor.metric + filter 组合树全部叶子 metric（数据需求推导）
- rank()：因子值全池求值 → 过滤 → 排序 → TopN，返回 [(symbol, value)]
- pick()：rank 的成员清单形态（回测模板用）

语义对齐约定（与 v1 完全等价，迁移自 tools/backtest_factor.py._pick）：
- NaN 不入池；scan 侧额外跳过 ±Inf（JSON 序列化安全），回测侧保持 v1 语义
- on_error 提供时单标的求值/过滤异常被跳过并回调（扫描侧计数）；缺省 None → 异常上抛（回测侧 fail-fast）
"""
from __future__ import annotations

import math

from backtest.dsl import evaluate, factor_value


def collect_required(metric: str, filter_expr: dict | None = None) -> set[str]:
    """收集 factor.metric + filter 全部叶子 metric（递归遍历 AND/OR/NOT 组合树）。

    装载器用该集合决定装载哪些面板/列（细粒度按需取数）。
    """
    metrics, _ = collect_data_requirements(metric, filter_expr)
    return metrics


def collect_data_requirements(metric: str, filter_expr: dict | None = None) -> tuple[set[str], set[str]]:
    """收集数据需求：(metric 集合, notice_date 字段集合)。

    - metric 集合：factor.metric ∪ filter 全部叶子 metric（含组合节点递归）
    - notice_date 字段集合：叶子 metric == notice_date 时的 args.field
      （financials 面板列裁剪依据：view.financials 只读已装载的字段列）
    """
    metrics: set[str] = {metric} if metric else set()
    notice_fields: set[str] = set()
    if not filter_expr:
        return metrics, notice_fields

    def walk(e: dict) -> None:
        if not isinstance(e, dict):
            return
        if "operator" in e:
            for c in (e.get("conditions") or []):
                walk(c)
        elif isinstance(e.get("metric"), str):
            metrics.add(e["metric"])
            if e["metric"] == "notice_date":
                f = (e.get("args") or {}).get("field")
                if isinstance(f, str):
                    notice_fields.add(f)

    walk(filter_expr)
    return metrics, notice_fields


def rank(view, factor: dict, symbols: list[str], top_n: int, order: str = "desc",
         pos_filter: bool = False, filter_expr: dict | None = None,
         skip_inf: bool = False, on_error=None) -> list[tuple[str, float]]:
    """因子值全池求值 → 过滤 → 排序 → TopN。返回 [(symbol, value)]（已按 order 排序截断）。

    - NaN 不入池（v1 语义）；skip_inf=True 时 ±Inf 也不入池（扫描侧 JSON 安全）
    - pos_filter=True 只保留因子值 > 0
    - filter_expr（单叶或 AND/OR/NOT 组合）先筛后排
    - on_error(symbol, exc)：单标的求值/过滤异常时调用后跳过；None → 异常上抛（fail-fast）
    """
    values: dict[str, float] = {}
    for s in symbols:
        try:
            v = factor_value(factor, view, s, symbols)
            if v is None or v != v:      # NaN
                continue
            if skip_inf and isinstance(v, float) and math.isinf(v):
                continue
            if pos_filter and v <= 0:
                continue
            if filter_expr is not None and not evaluate(filter_expr, view, s, symbols):
                continue
        except Exception as e:           # noqa: BLE001  （单标的隔离交给调用方策略）
            if on_error is None:
                raise
            on_error(s, e)
            continue
        values[s] = v
    ranked = sorted(values.items(), key=lambda kv: kv[1], reverse=(order == "desc"))
    return ranked[:top_n]


def pick(view, factor: dict, symbols: list[str], top_n: int, order: str = "desc",
         pos_filter: bool = False, filter_expr: dict | None = None,
         skip_inf: bool = False, on_error=None) -> list[str]:
    """成员清单形态（回测模板 _pick 的等价替代）。"""
    return [s for s, _ in rank(view, factor, symbols, top_n, order,
                               pos_filter, filter_expr, skip_inf, on_error)]