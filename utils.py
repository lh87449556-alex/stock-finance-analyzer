from __future__ import annotations
from typing import Optional, List
import pandas as pd

def to_float(x) -> Optional[float]:
    if x is None:
        return None
    try:
        if pd.isna(x):
            return None
    except Exception:
        pass
    s = str(x).replace(",", "").replace("，", "").replace(" ", "").strip()
    if s in ["", "None", "nan", "NaN", "--", "-"]:
        return None
    try:
        return float(s)
    except Exception:
        return None

def safe_div(a, b) -> Optional[float]:
    a = to_float(a)
    b = to_float(b)
    if a is None or b is None or b == 0:
        return None
    return a / b

def get_field(row: pd.Series, names: List[str]) -> Optional[float]:
    if row is None or getattr(row, "empty", True):
        return None
    for name in names:
        if name in row.index:
            v = to_float(row[name])
            if v is not None:
                return v
    index_map = {str(c).lower().replace(" ", ""): c for c in row.index}
    for name in names:
        key = str(name).lower().replace(" ", "")
        if key in index_map:
            v = to_float(row[index_map[key]])
            if v is not None:
                return v
    return None

def yuan_to_yi(v):
    return None if v is None else v / 100000000
