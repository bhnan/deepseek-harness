"""idea_009 月末效应（Turn of the Month）快速验证。

假设：月末最后1个交易日 + 月初前3个交易日的平均收益 > 其他交易日。
文献 Sharpe 0.305。用上证指数日线验证即可。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
INDEX_DAILY = ROOT / "data" / "market" / "index_daily.parquet"


def run():
    df = pd.read_parquet(INDEX_DAILY)
    sh = df[df["code"] == "sh000001"].copy()
    sh["date"] = pd.to_datetime(sh["date"])
    sh = sh.sort_values("date").set_index("date")
    sh["ret"] = sh["close"].pct_change()

    # 标记月末最后1天和月初前3天
    sh["month"] = sh.index.month
    sh["year"] = sh.index.year
    sh["month_end"] = sh.groupby(["year", "month"])["close"].transform("last")
    sh["is_month_end"] = sh["close"] == sh["month_end"]

    # 月初前3天
    sh["is_month_start"] = False
    for (y, m), grp in sh.groupby(["year", "month"]):
        if len(grp) >= 3:
            sh.loc[grp.index[:3], "is_month_start"] = True

    # ToM 窗口 = 月末最后1天 + 月初前3天（相邻窗口合并）
    sh["is_tom"] = sh["is_month_end"] | sh["is_month_start"]

    # 去掉有重叠的交易日（谨慎处理：不双算）
    # 把 is_month_end | is_month_start 当作一个整体
    tom_ret = sh[sh["is_tom"]]["ret"].dropna()
    other_ret = sh[~sh["is_tom"]]["ret"].dropna()

    # 去掉 outlier（±10%以上的异常日，如股灾）
    tom_ret = tom_ret[(tom_ret > -0.1) & (tom_ret < 0.1)]
    other_ret = other_ret[(other_ret > -0.1) & (other_ret < 0.1)]

    # 按年统计
    sh["year_only"] = sh.index.year
    yearly = []
    for yr in sorted(sh["year_only"].unique()):
        mask = sh["year_only"] == yr
        tom = sh[mask & sh["is_tom"]]["ret"]
        oth = sh[mask & ~sh["is_tom"]]["ret"]
        tom = tom[(tom > -0.1) & (tom < 0.1)]
        oth = oth[(oth > -0.1) & (oth < 0.1)]
        if len(tom) >= 3 and len(oth) >= 20:
            yearly.append({
                "year": int(yr),
                "tom_days": len(tom),
                "tom_mean_ret": round(float(tom.mean() * 100), 4),
                "tom_win_rate": round(float((tom > 0).mean() * 100), 2),
                "other_days": len(oth),
                "other_mean_ret": round(float(oth.mean() * 100), 4),
                "other_win_rate": round(float((oth > 0).mean() * 100), 2),
                "diff_bps": round(float((tom.mean() - oth.mean()) * 10000), 2),
            })

    # 全期汇总
    def ttest(a, b):
        """简单独立 t 检验（Welch）"""
        import math
        n1, n2 = len(a), len(b)
        if n1 < 2 or n2 < 2:
            return float("nan")
        m1, m2 = float(a.mean()), float(b.mean())
        v1, v2 = float(a.var(ddof=1)), float(b.var(ddof=1))
        se = math.sqrt(v1/n1 + v2/n2)
        if se == 0:
            return float("nan")
        t = (m1 - m2) / se
        return round(t, 4)

    t_stat = ttest(tom_ret, other_ret)

    report = {
        "idea": "idea_009",
        "title": "月末效应（Turn of the Month）",
        "index": "sh000001 (上证指数)",
        "period": f"{sh.index[0].date()} ~ {sh.index[-1].date()}",
        "total_trading_days": len(sh),
        "tom_window_days": len(tom_ret),
        "other_days": len(other_ret),
        "tom_mean_ret_pct": round(float(tom_ret.mean() * 100), 4),
        "other_mean_ret_pct": round(float(other_ret.mean() * 100), 4),
        "tom_win_rate_pct": round(float((tom_ret > 0).mean() * 100), 2),
        "other_win_rate_pct": round(float((other_ret > 0).mean() * 100), 2),
        "diff_bps": round(float((tom_ret.mean() - other_ret.mean()) * 10000), 2),
        "t_stat": t_stat,
        "significant_at_5pct": abs(t_stat) > 1.96,
        "yearly_details": yearly[-20:],  # 最近20年
        "conclusion": "",
    }

    if report["diff_bps"] > 0 and report["significant_at_5pct"]:
        report["conclusion"] = "✅ 月末效应成立：ToM 窗口收益显著高于其他交易日"
    elif report["diff_bps"] > 0:
        report["conclusion"] = "⚠️ 月末效应有正向差异但不显著"
    else:
        report["conclusion"] = "❌ 月末效应不成立：ToM 窗口未跑赢其他交易日"

    print(json.dumps(report, ensure_ascii=False, indent=2))

    out_dir = ROOT / "lab" / "backtests" / "turn_of_month_effect"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    sh["is_tom"].to_csv(out_dir / "tom_labels.csv", header=True)

    return report


if __name__ == "__main__":
    run()