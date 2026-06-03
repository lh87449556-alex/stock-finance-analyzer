from __future__ import annotations
from field_map import FIELD_MAP
from utils import get_field, yuan_to_yi

def _year_rows(df):
    if df is None or df.empty or "_DATE_" not in df.columns:
        return []
    df = df.copy()
    df = df[df["_DATE_"].notna()].sort_values("_DATE_", ascending=False)
    rows, used = [], set()
    for _, row in df.iterrows():
        dt = row["_DATE_"]
        y = str(int(dt.year))
        if y in used:
            continue
        if dt.month != 12 and len(df[df["_DATE_"].dt.year == dt.year]) > 1:
            continue
        used.add(y)
        rows.append((y, row))
        if len(rows) >= 5:
            break
    return rows

def build_trend_data(balance_df, income_df, cash_df):
    income_rows = _year_rows(income_df)
    result = {"years": [], "revenue": [], "net_profit": [], "gross_margin": [], "net_margin": [], "debt_ratio": [], "op_cash": []}
    for y, income_row in income_rows:
        bs_row = None
        cash_row = None
        if balance_df is not None and not balance_df.empty and "_DATE_" in balance_df.columns:
            tmp = balance_df[balance_df["_DATE_"].dt.year.astype(str) == y]
            if not tmp.empty:
                bs_row = tmp.sort_values("_DATE_", ascending=False).iloc[0]
        if cash_df is not None and not cash_df.empty and "_DATE_" in cash_df.columns:
            tmp = cash_df[cash_df["_DATE_"].dt.year.astype(str) == y]
            if not tmp.empty:
                cash_row = tmp.sort_values("_DATE_", ascending=False).iloc[0]
        revenue = get_field(income_row, FIELD_MAP["revenue"])
        cost = get_field(income_row, FIELD_MAP["cost"])
        net_profit = get_field(income_row, FIELD_MAP["netProfit"])
        total_assets = get_field(bs_row, FIELD_MAP["totalAsset"]) if bs_row is not None else None
        total_debt = get_field(bs_row, FIELD_MAP["totalDebt"]) if bs_row is not None else None
        op_cash = get_field(cash_row, FIELD_MAP["opNetCash"]) if cash_row is not None else None
        result["years"].append(y)
        result["revenue"].append(None if revenue is None else round(yuan_to_yi(revenue), 2))
        result["net_profit"].append(None if net_profit is None else round(yuan_to_yi(net_profit), 2))
        result["gross_margin"].append(None if not revenue or cost is None else round((revenue - cost) / revenue * 100, 2))
        result["net_margin"].append(None if not revenue or net_profit is None else round(net_profit / revenue * 100, 2))
        result["debt_ratio"].append(None if not total_assets or total_debt is None else round(total_debt / total_assets * 100, 2))
        result["op_cash"].append(None if op_cash is None else round(yuan_to_yi(op_cash), 2))
    for k in result:
        result[k] = result[k][::-1]
    return result
