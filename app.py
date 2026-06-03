# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Optional, List, Tuple, Dict, Any
import akshare as ak
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file

from field_map import FIELD_MAP
from utils import get_field, safe_div, yuan_to_yi
from trend import build_trend_data
from analysis_text import build_analysis_text
from peer_compare import build_peer_analysis
from report_generator import export_pdf_report

app = Flask(__name__)

def normalize_symbol(symbol: str) -> str:
    s = str(symbol or "").strip().upper()
    if s.startswith(("SH", "SZ", "BJ")):
        return s
    if s.startswith("6"):
        return "SH" + s
    if s.startswith(("0", "3")):
        return "SZ" + s
    if s.startswith(("8", "4")):
        return "BJ" + s
    return s

def find_date_col(df: pd.DataFrame) -> Optional[str]:
    for c in df.columns:
        name = str(c).upper()
        if "REPORT_DATE" in name or "DATE" in name or "日期" in str(c) or "报告日" in str(c):
            return c
    return None

def normalize_report(df) -> pd.DataFrame:
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return pd.DataFrame()
    df = df.copy()
    date_col = find_date_col(df)
    if date_col:
        df["_DATE_"] = pd.to_datetime(df[date_col], errors="coerce")
        if df["_DATE_"].notna().any():
            df = df.sort_values("_DATE_", ascending=False)
    return df

def available_years(df: pd.DataFrame) -> List[str]:
    if df is None or df.empty or "_DATE_" not in df.columns:
        return []
    dates = pd.to_datetime(df["_DATE_"], errors="coerce").dropna()
    return sorted({str(int(x.year)) for x in dates}, reverse=True)

def pick_year_row(df: pd.DataFrame, year: str) -> Tuple[Optional[pd.Series], Optional[str]]:
    if df is None or df.empty:
        return None, None
    if "_DATE_" not in df.columns or df["_DATE_"].isna().all():
        return df.iloc[0], None
    dates = pd.to_datetime(df["_DATE_"], errors="coerce")
    year = str(year).strip()
    mask = ((dates.dt.year.astype("Int64").astype(str) == year) & (dates.dt.month == 12) & (dates.dt.day == 31))
    if mask.any():
        return df.loc[mask].iloc[0], year
    mask = dates.dt.year.astype("Int64").astype(str) == year
    if mask.any():
        row = df.loc[mask].sort_values("_DATE_", ascending=False).iloc[0]
        return row, str(int(pd.to_datetime(row["_DATE_"]).year))
    row = df.iloc[0]
    used = str(int(pd.to_datetime(row["_DATE_"]).year)) if pd.notna(row["_DATE_"]) else None
    return row, used

def fetch_reports(symbol: str):
    errors = []
    try:
        bs = normalize_report(ak.stock_balance_sheet_by_report_em(symbol=symbol))
    except Exception as e:
        bs = pd.DataFrame(); errors.append(f"资产负债表接口失败：{e}")
    try:
        income = normalize_report(ak.stock_profit_sheet_by_report_em(symbol=symbol))
    except Exception as e:
        income = pd.DataFrame(); errors.append(f"利润表接口失败：{e}")
    try:
        cash = normalize_report(ak.stock_cash_flow_sheet_by_report_em(symbol=symbol))
    except Exception as e:
        cash = pd.DataFrame(); errors.append(f"现金流量表接口失败：{e}")
    return bs, income, cash, errors

def analyze_stock(input_symbol: str, year: str) -> Dict[str, Any]:
    symbol = normalize_symbol(input_symbol)
    bs, income, cash, errors = fetch_reports(symbol)
    if bs.empty and income.empty and cash.empty:
        raise RuntimeError("接口没有返回报表数据。请检查股票代码。")
    bs_row, bs_year = pick_year_row(bs, year)
    income_row, income_year = pick_year_row(income, year)
    cash_row, cash_year = pick_year_row(cash, year)
    d = {}
    for key in ["cash", "financial", "inventory", "currentAsset", "totalAsset", "currentDebt", "totalDebt", "equity"]:
        d[key] = get_field(bs_row, FIELD_MAP[key])
    if d["equity"] is None and d["totalAsset"] is not None and d["totalDebt"] is not None:
        d["equity"] = d["totalAsset"] - d["totalDebt"]
    for key in ["revenue", "cost", "salesFee", "manageFee", "rdFee", "financeFee", "profit", "totalProfit", "netProfit", "interest"]:
        d[key] = get_field(income_row, FIELD_MAP[key])
    for key in ["opNetCash", "investNetCash", "financeNetCash", "endCashEq"]:
        d[key] = get_field(cash_row, FIELD_MAP[key])
    cash_like = d["cash"] + d["financial"] if d["cash"] is not None and d["financial"] is not None else d["cash"]
    ratios = {
        "currentRatio": safe_div(d["currentAsset"], d["currentDebt"]),
        "quickRatio": safe_div(d["currentAsset"] - d["inventory"] if d["currentAsset"] is not None and d["inventory"] is not None else None, d["currentDebt"]),
        "cashRatio": safe_div(cash_like, d["currentDebt"]),
        "debtRatio": safe_div(d["totalDebt"], d["totalAsset"]),
        "equityRatio": safe_div(d["totalDebt"], d["equity"]),
        "equityMultiplier": safe_div(d["totalAsset"], d["equity"]),
        "interestCover": safe_div(d["totalProfit"] + d["interest"] if d["totalProfit"] is not None and d["interest"] is not None else None, d["interest"]),
        "grossMargin": safe_div(d["revenue"] - d["cost"] if d["revenue"] is not None and d["cost"] is not None else None, d["revenue"]),
        "operatingMargin": safe_div(d["profit"], d["revenue"]),
        "netMargin": safe_div(d["netProfit"], d["revenue"]),
        "expenseRatio": safe_div(sum(d[k] for k in ["salesFee", "manageFee", "rdFee", "financeFee"]) if all(d[k] is not None for k in ["salesFee", "manageFee", "rdFee", "financeFee"]) else None, d["revenue"]),
        "cashRevenue": safe_div(d["opNetCash"], d["revenue"]),
        "cashProfit": safe_div(d["opNetCash"], d["netProfit"]),
    }
    trend_data = build_trend_data(bs, income, cash)
    data_yi = {k: yuan_to_yi(v) for k, v in d.items()}
    analysis = build_analysis_text(data_yi, ratios, trend_data)
    warnings = list(errors)
    missing = [k for k, v in d.items() if v is None and k not in ["financial", "interest"]]
    if missing: warnings.append("仍有字段未匹配：" + "、".join(missing))
    if d["financial"] is None: warnings.append("交易性金融资产未识别或为空，现金比率暂按“货币资金 ÷ 流动负债”计算。")
    if d["interest"] is None: warnings.append("利息费用未识别，利息保障倍数暂不计算。")
    return {
        "input_symbol": input_symbol, "symbol": symbol, "requested_year": year,
        "used_years": {"balance": bs_year, "income": income_year, "cash": cash_year},
        "available_years": {"balance": available_years(bs), "income": available_years(income), "cash": available_years(cash)},
        "data": data_yi, "ratios": ratios, "trend": trend_data, "analysis": analysis, "warnings": warnings,
        "debug": {"balance_shape": list(bs.shape), "income_shape": list(income.shape), "cash_shape": list(cash.shape), "balance_columns": list(bs.columns), "income_columns": list(income.columns), "cash_columns": list(cash.columns)}
    }

def peer_row(symbol: str, year: str):
    try:
        a = analyze_stock(symbol, year)
        d, r = a["data"], a["ratios"]
        return {
            "symbol": a["symbol"],
            "revenue": d.get("revenue"),
            "netProfit": d.get("netProfit"),
            "opNetCash": d.get("opNetCash"),
            "grossMargin": None if r.get("grossMargin") is None else round(r["grossMargin"] * 100, 2),
            "netMargin": None if r.get("netMargin") is None else round(r["netMargin"] * 100, 2),
            "debtRatio": None if r.get("debtRatio") is None else round(r["debtRatio"] * 100, 2),
            "cashProfit": None if r.get("cashProfit") is None else round(r["cashProfit"], 2),
        }
    except Exception as e:
        return {"symbol": normalize_symbol(symbol), "error": str(e)}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/analyze")
def api_analyze():
    symbol = request.args.get("symbol", "603288")
    year = request.args.get("year", "2024")
    try:
        return jsonify(analyze_stock(symbol, year))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/peer_compare")
def api_peer_compare():
    symbols = request.args.get("symbols", "603288,600872,603027,600305")
    year = request.args.get("year", "2024")
    codes = [x.strip() for x in symbols.split(",") if x.strip()]
    rows = [peer_row(code, year) for code in codes]
    return jsonify({"year": year, "rows": rows, "analysis": build_peer_analysis(rows)})

@app.route("/api/export_pdf")
def api_export_pdf():
    symbol = request.args.get("symbol", "603288")
    year = request.args.get("year", "2024")
    data = analyze_stock(symbol, year)
    path = export_pdf_report(data)
    return send_file(path, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
