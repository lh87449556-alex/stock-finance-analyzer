from __future__ import annotations
from typing import List, Dict, Any

def build_peer_analysis(peer_rows: List[Dict[str, Any]]):
    valid = [x for x in peer_rows if not x.get("error")]
    if not valid:
        return {"summary": "暂无可对比数据。", "highlights": [], "risks": []}

    highlights, risks = [], []

    def best(metric, reverse=True):
        arr = [x for x in valid if x.get(metric) is not None]
        if not arr:
            return None
        return sorted(arr, key=lambda x: x[metric], reverse=reverse)[0]

    rev_best = best("revenue", True)
    gm_best = best("grossMargin", True)
    nm_best = best("netMargin", True)
    debt_low = best("debtRatio", False)
    cash_best = best("cashProfit", True)

    if rev_best:
        highlights.append(f"{rev_best['symbol']} 营业收入最高，规模优势更明显。")
    if gm_best:
        highlights.append(f"{gm_best['symbol']} 毛利率最高，产品盈利基础相对更强。")
    if nm_best:
        highlights.append(f"{nm_best['symbol']} 净利率最高，利润转化能力更强。")
    if debt_low:
        highlights.append(f"{debt_low['symbol']} 资产负债率最低，财务结构更稳健。")
    if cash_best:
        highlights.append(f"{cash_best['symbol']} 经营现金流覆盖净利润能力更好，利润现金含量更高。")

    for x in valid:
        if x.get("debtRatio") is not None and x["debtRatio"] > 0.7:
            risks.append(f"{x['symbol']} 资产负债率偏高，需要关注偿债压力。")
        if x.get("cashProfit") is not None and x["cashProfit"] < 0.5:
            risks.append(f"{x['symbol']} 经营现金流对净利润覆盖偏弱，需要关注利润质量。")

    return {
        "summary": "同行对比显示，不同公司在规模、盈利能力、现金流质量和财务稳健性上存在差异，应结合行业地位和估值综合判断。",
        "highlights": highlights,
        "risks": risks,
    }
