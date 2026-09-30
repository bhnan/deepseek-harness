---
{"id":"lesson-concentration-not-momentum","type":"lesson","title":"资金集中度加剧 ≠ 动量收益可交易","aliases":["集中度","龙头轮动"],"status":"accepted","freshness":"fresh","verified_at":"2026-08-25","outcome":"failure","sources":[{"path":"lab/conclusions/concl_010.json","sha256":"481dfe5b24c10abf59ed3bac2b6902ed6863a9de165073784ca642919dd19732"},{"path":"lab/conclusions/concl_009.json","sha256":"fb5e8c6e0b46916dd9d35fc29e3237b25cb7730234be9f60f98587ed17205ecc"},{"path":"lab/ideas/idea_003.json","sha256":"57034d8e19b6c4d954abf71190bf07af651c0a785854f33cdf51c5f7f36803e2"}],"relations":[{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"strategy-style-rotation-emerging-leader-v3"},{"type":"verified_by","target":"principle-reversal-over-momentum"}]}
---

# 资金集中度加剧 ≠ 动量收益可交易

## 教训一句话

「资金在向少数板块集中」是真的且逐年加剧（成交额 Top5 月均占比 2014-17 ~35% → 2026 年 55.6%），但它**不转化为可交易的动量收益**——龙头板块轮动太快，等月末动量确认时往往已经追高。真实现象与可交易信号之间隔着一整条因果链。

## 上游证据

- [concl_009](../../lab/conclusions/concl_009.json)：20 组合全矩阵（1M/3M/6M×Top3/5×过滤 + 12M/12M-1M）全期超额 t 全部 |t|≤0.60，请求矩阵 OOS 全负，多空价差为零/负
- [concl_010](../../lab/conclusions/concl_010.json)（补充版）：集中度事实 + 「不转化为动量收益」的关键洞察；附自我声明——「龙头轮动快」是横截面推断（未做切换频率显式计数），属解释性判断
- 佐证：正动量过滤普遍劣于无过滤（12 组合中 9 个更差），与 ETF 双动量「过滤是超额来源」相反

## 归因

集中度是**横截面存量事实**，动量收益需要**时间序列延续性**——前者不蕴含后者。把盘面观察（"资金都在这几个板块"）直接当作买入理由，是观察→信号因果链断裂的典型。

## 下游影响

- idea_003 rejected；「资金集中」保留为复盘观察项（「当前由哪几个板块带动市场」）
- 对 [emerging-leader-v3](../strategies/strategy-style-rotation-emerging-leader-v3.md) 构成直接逆风（相对强势=动量家族近亲）
- 留下两个低成本未试动作：领涨板块月度切换频率显式计数（验证「轮动快」解释）；12M-1M 长窗+集中度复合信号（但 concl_010 明确「需先有正向样本外证据，当前不支持立项」）

## 可迁移规则（下次怎么做）

1. 盘面真实现象（集中度/轮动/风格偏移）作为观察项记录，与交易信号分库管理。
2. 「现象 X 加剧」→「买入 X」之间必须显式验证延续性环节，不许跳步。

## 相关

[板块资金流线](../threads/thread-sector-fundflow.md) · [principle-reversal-over-momentum](../principles/principle-reversal-over-momentum.md)

## 来源

[concl_009](../../lab/conclusions/concl_009.json) / [concl_010](../../lab/conclusions/concl_010.json) / [idea_003](../../lab/ideas/idea_003.json)
