"""Data profiling before cleaning: how complete, unique and valid each column of the legacy export is."""
from __future__ import annotations

import re

import pandas as pd

VALIDITY = {
    "amount_cad": lambda s: s.str.fullmatch(r"\d+(\.\d+)?|\d{1,3}(,\d{3})+").fillna(False),
    "start_date": lambda s: s.str.fullmatch(r"\d{4}-\d{2}-\d{2}").fillna(False),
    "end_date": lambda s: s.str.fullmatch(r"\d{4}-\d{2}-\d{2}").fillna(False),
    "email": lambda s: s.str.strip().str.lower().map(lambda e: bool(re.match(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", e))),
}


def profile(df: pd.DataFrame, table: str) -> pd.DataFrame:
    s = df.astype(str).replace({"nan": ""})
    rows = []
    for col in s.columns:
        filled = s[col].str.strip() != ""
        valid = VALIDITY[col](s[col]) if col in VALIDITY else filled
        rows.append({"table": table, "column": col, "rows": len(s),
                     "complete_pct": round(100 * filled.mean(), 1),
                     "distinct_values": s[col].nunique(),
                     "valid_pct": round(100 * valid.mean(), 1)})
    return pd.DataFrame(rows)
