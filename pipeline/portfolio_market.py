"""Market-snapshot adapter and calendar helpers for the composition book."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .io import DATA_ROOT
from .portfolio_book import PortfolioBook, PortfolioError


class SnapshotMarket:
    """Expose normalized opening and closing prices from persisted A-share snapshots."""

    def __init__(self, data_root: Path):
        """Read snapshots and the exchange calendar beneath ``data_root``."""
        self._data_root = Path(data_root)

    def quote(self, trading_date: str, symbol: str) -> dict | None:
        """Return the normalized quote for one ticker on a persisted market date.

        ``open``/``close`` drive settlement and close valuation; ``open`` also
        feeds the composition's daily open/close NAV record (candlestick bodies).
        """
        path = self._data_root / "market" / trading_date / "a_spot.json"
        if not path.exists():
            return None
        try:
            envelope = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise PortfolioError(f"corrupted market snapshot: {trading_date}") from error
        for row in envelope.get("data", {}).get("stocks", []):
            if row.get("代码") == symbol:
                return {
                    "name": row.get("名称"),
                    "open": row.get("今开"),
                    "close": row.get("最新价"),
                }
        return None

    def next_trading_day(self, trading_date: str) -> str:
        """Return the next exchange date, with a snapshot fallback for isolated tests."""
        dates = _calendar_dates(self._data_root)
        future = [day for day in dates if day > trading_date]
        if future:
            return future[0]
        market_root = self._data_root / "market"
        if market_root.exists():
            snapshots = sorted(
                path.name
                for path in market_root.iterdir()
                if path.is_dir() and path.name > trading_date and (path / "a_spot.json").exists()
            )
            if snapshots:
                return snapshots[0]
        raise PortfolioError(f"no next trading day after {trading_date}")


def composition_book(data_root: Path | None = None) -> PortfolioBook:
    """Build the canonical composition book for a data directory."""
    root = Path(data_root) if data_root is not None else DATA_ROOT
    return PortfolioBook(data_root=root, market=SnapshotMarket(root))


def trading_calendar(data_root: Path | None = None) -> list[pd.Timestamp]:
    """Return the persisted exchange calendar as ascending pandas timestamps."""
    root = Path(data_root) if data_root is not None else DATA_ROOT
    return [pd.Timestamp(day) for day in _calendar_dates(root)]


def rebalance_due(day: pd.Timestamp, calendar: list[pd.Timestamp], frequency: str) -> bool:
    """Return whether ``day`` is the first daily, weekly, or monthly rebalance date."""
    if frequency in (None, "daily"):
        return True
    if day not in calendar:
        return False
    position = calendar.index(day)
    if position == 0:
        return True
    previous = calendar[position - 1]
    if frequency == "monthly":
        return (day.year, day.month) != (previous.year, previous.month)
    if frequency == "weekly":
        return day.isocalendar()[1] != previous.isocalendar()[1]
    return True


def _calendar_dates(data_root: Path) -> list[str]:
    """Load ascending date strings from the shared exchange calendar when available."""
    path = data_root / "calendar" / "trade_dates.json"
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise PortfolioError("corrupted trading calendar") from error
    if not isinstance(raw, list) or not all(isinstance(day, str) for day in raw):
        raise PortfolioError("trading calendar must be a list of dates")
    return sorted(raw)
