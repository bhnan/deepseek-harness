"""as_of 数据访问器：回测唯一数据入口。

原则（护栏文档 §3.1）：
- 价格类：只返回 index ≤ day 的行——物理隔离，未来行根本不存在于视图中
- 财报类：只返回 NOTICE_DATE ≤ day 的报告期（PIT 对齐，护栏 L1）
- 访问日志：视图记录每次取数的最大日期，供泄漏自检（护栏 §3.4）
"""
from __future__ import annotations

import pandas as pd


class AsOfView:
    """某一决策日的数据视图。策略代码只能拿到这个对象，拿不到完整容器。"""

    def __init__(self, day: pd.Timestamp, closes: pd.DataFrame, opens: pd.DataFrame,
                 financials: pd.DataFrame | None, access_log: list,
                 sector_closes: pd.DataFrame | None = None,
                 sector_amounts: pd.DataFrame | None = None,
                 volumes: pd.DataFrame | None = None,
                 amounts: pd.DataFrame | None = None,
                 market_closes: pd.DataFrame | None = None,
                 pe_ttm_panel: pd.DataFrame | None = None,
                 fscore_panel: pd.DataFrame | None = None,
                 fscore_raw: pd.DataFrame | None = None,
                 factor_raw: pd.DataFrame | None = None,
                 balance_raw: pd.DataFrame | None = None):
        self._day = day
        self._closes = closes[closes.index <= day]
        self._opens = opens[opens.index <= day]
        self._financials = financials
        self._log = access_log
        self._sector_closes = sector_closes[sector_closes.index <= day] if sector_closes is not None else None
        self._sector_amounts = sector_amounts[sector_amounts.index <= day] if sector_amounts is not None else None
        self._volumes = volumes[volumes.index <= day] if volumes is not None else None
        self._amounts = amounts[amounts.index <= day] if amounts is not None else None
        self._market_closes = market_closes[market_closes.index <= day] if market_closes is not None else None
        self._pe_ttm_panel = pe_ttm_panel
        if pe_ttm_panel is not None:
            self._pe_ttm_panel = pe_ttm_panel[pe_ttm_panel.index <= day]
        self._fscore_panel = fscore_panel
        if fscore_panel is not None:
            self._fscore_panel = fscore_panel[fscore_panel.index <= day]
        self._fscore_raw = fscore_raw
        self._factor_raw = factor_raw
        self._balance_raw = balance_raw

    def volumes(self) -> pd.DataFrame | None:
        """index ≤ day 的成交量（date × symbol）；未装载返回 None。"""
        if self._volumes is None:
            return None
        self._log.append(("volumes", self._day, self._day))
        return self._volumes

    def opens(self) -> pd.DataFrame | None:
        """index ≤ day 的开盘价（date × symbol）；未装载返回 None。"""
        self._log.append(("opens", self._day, self._day))
        return self._opens

    def amounts(self) -> pd.DataFrame | None:
        """index ≤ day 的成交额（date × symbol，元）；未装载返回 None。"""
        if self._amounts is None:
            return None
        self._log.append(("amounts", self._day, self._day))
        return self._amounts

    def market_prices(self) -> pd.DataFrame | None:
        """index ≤ day 的市场/基准收盘（date × code）；未装载返回 None。"""
        if self._market_closes is None:
            return None
        self._log.append(("market_prices", self._day, self._day))
        return self._market_closes

    @property
    def day(self) -> pd.Timestamp:
        return self._day

    def prices(self) -> pd.DataFrame:
        """index ≤ day 的收盘价（date × symbol）。未来行物理不存在。"""
        self._log.append(("prices", self._day, self._day))
        return self._closes

    def sector_prices(self) -> pd.DataFrame | None:
        """index ≤ day 的板块收盘（date × sector_id）；未装载板块数据返回 None。"""
        if self._sector_closes is None:
            return None
        self._log.append(("sector_prices", self._day, self._day))
        return self._sector_closes

    def sector_amounts(self) -> pd.DataFrame | None:
        """index ≤ day 的板块成交额（date × sector_id）；未装载返回 None。"""
        if self._sector_amounts is None:
            return None
        self._log.append(("sector_amounts", self._day, self._day))
        return self._sector_amounts

    def close(self, symbol: str, day: pd.Timestamp | None = None) -> float:
        """指定日（默认决策日）收盘价；停牌日无行 → KeyError。"""
        d = day or self._day
        if d > self._day:
            raise KeyError(f"as_of 违规：试图读取未来日期 {d}（决策日 {self._day}）")
        return float(self._closes.loc[d, symbol])

    def financials(self, symbol: str, field: str) -> float | None:
        """最新披露日 ≤ 决策日的字段值（PIT）。无披露记录返回 None。"""
        self._log.append(("financials", self._day, self._day))
        if self._financials is None:
            return None
        rows = self._financials[
            (self._financials["symbol"] == symbol)
            & (self._financials["notice_date"] <= self._day)
        ]
        if rows.empty:
            return None
        latest = rows.sort_values("notice_date").iloc[-1]
        return float(latest[field])

    def pe_ttm(self, symbol: str) -> float | None:
        """该股票截至决策日的最新 PE_TTM（宽表直接索引，快速）。"""
        if self._pe_ttm_panel is None or symbol not in self._pe_ttm_panel.columns:
            return None
        # 决策日 ≤ 最新披露日：直接末值（宽表已 ffill 且裁剪到 ≤ day）
        series = self._pe_ttm_panel[symbol].dropna()
        if series.empty:
            return None
        return float(series.iloc[-1])

    def fscore(self, symbol: str) -> float | None:
        """该股票截至决策日的最新 FSCORE。"""
        if self._fscore_panel is None or symbol not in self._fscore_panel.columns:
            return None
        series = self._fscore_panel[symbol].dropna()
        if series.empty:
            return None
        return float(series.iloc[-1])

    def roa(self, symbol: str) -> float | None:
        """该股票截至决策日的最新 ROA（来自 fscore panel 的 roa 字段，不是 float score 列）。"""
        if getattr(self, '_fscore_raw', None) is None:
            return None
        df = self._fscore_raw
        rows = df[(df["symbol"] == symbol) & (df["notice_date"] <= self._day)]
        if rows.empty:
            return None
        latest = rows.sort_values("notice_date").iloc[-1]
        return float(latest["roa"]) if pd.notna(latest.get("roa")) else None

    def market_cap(self, symbol: str) -> float | None:
        """该股票截至决策日的最新总市值（亿）。"""
        if getattr(self, '_factor_raw', None) is None:
            return None
        df = self._factor_raw
        rows = df[(df["symbol"] == symbol) & (df["notice_date"] <= self._day)]
        if rows.empty:
            return None
        latest = rows.sort_values("notice_date").iloc[-1]
        return float(latest["market_cap_yi"]) if pd.notna(latest.get("market_cap_yi")) else None

    def asset_growth(self, symbol: str) -> float | None:
        """该股票总资产同比增速（来自 balance_sheet 的 TOTAL_ASSETS_YOY，百分比/100）。"""
        if getattr(self, '_balance_raw', None) is None:
            return None
        df = self._balance_raw
        rows = df[(df["symbol"] == symbol) & (df["notice_date"] <= self._day)]
        if rows.empty:
            return None
        latest = rows.sort_values("notice_date").iloc[-1]
        # TOTAL_ASSETS_YOY 已同比(%/100)，直接返回
        val = latest.get("TOTAL_ASSETS_YOY")
        if val is None or (isinstance(val, float) and val != val):
            return None
        return float(val) / 100.0  # 百分比转小数


class MarketData:
    """回测数据容器。策略代码永远接触不到本对象——engine 只把 AsOfView 交给策略。"""

    def __init__(self, closes: pd.DataFrame, opens: pd.DataFrame | None = None,
                 financials: pd.DataFrame | None = None,
                 sector_closes: pd.DataFrame | None = None,
                 sector_amounts: pd.DataFrame | None = None,
                 volumes: pd.DataFrame | None = None,
                 amounts: pd.DataFrame | None = None,
                 market_closes: pd.DataFrame | None = None,
                 pe_ttm_panel: pd.DataFrame | None = None,
                 fscore_panel: pd.DataFrame | None = None,
                 fscore_raw: pd.DataFrame | None = None,
                 factor_raw: pd.DataFrame | None = None,
                 balance_raw: pd.DataFrame | None = None):
        self.closes = closes.sort_index()
        self.opens = opens.sort_index() if opens is not None else self.closes.copy()
        self.financials = financials
        self.sector_closes = sector_closes.sort_index() if sector_closes is not None else None
        self.sector_amounts = sector_amounts.sort_index() if sector_amounts is not None else None
        self.volumes = volumes.sort_index() if volumes is not None else None
        self.amounts = amounts.sort_index() if amounts is not None else None
        self.market_closes = market_closes.sort_index() if market_closes is not None else None
        self.pe_ttm_panel = pe_ttm_panel.sort_index() if pe_ttm_panel is not None else None
        self.fscore_panel = fscore_panel.sort_index() if fscore_panel is not None else None
        self.fscore_raw = fscore_raw
        self.factor_raw = factor_raw
        self.balance_raw = balance_raw
        self._log: list[tuple] = []

    def as_of(self, day: pd.Timestamp) -> AsOfView:
        return AsOfView(day, self.closes, self.opens, self.financials, self._log,
                        self.sector_closes, self.sector_amounts,
                        self.volumes, self.amounts, self.market_closes,
                        self.pe_ttm_panel, self.fscore_panel,
                        self.fscore_raw, self.factor_raw, self.balance_raw)

    def access_log(self) -> list[tuple]:
        return list(self._log)
