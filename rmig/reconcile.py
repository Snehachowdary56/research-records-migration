"""Reconciliation: proves the migration is complete and accurate by comparing the source with the target.
Every source record must be accounted for (migrated, held for review, or removed as a duplicate), and
counts and dollar totals must match per faculty."""
from __future__ import annotations

import hashlib

import pandas as pd
from sqlalchemy import text


def _fingerprint(df: pd.DataFrame) -> str:
    rows = df.sort_values("award_id")[["award_id", "title", "pi_person_id", "amount_cad", "start_date", "end_date", "status"]]
    payload = "\n".join("|".join(f"{float(v):.2f}" if k == "amount_cad" else str(v) for k, v in r.items())
                        for r in rows.to_dict("records"))
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def reconcile(source_rows: int, ready: pd.DataFrame, review: pd.DataFrame, removed: pd.DataFrame, engine) -> dict:
    with engine.connect() as con:
        target = pd.read_sql(text("SELECT award_id, title, pi_person_id, faculty, amount_cad, start_date, end_date, status FROM award"), con)
        people_n = con.execute(text("SELECT COUNT(*) FROM person")).scalar_one()
    target["amount_cad"] = target["amount_cad"].astype(float)
    target["start_date"] = target["start_date"].astype(str)
    target["end_date"] = target["end_date"].astype(str)

    by_fac = (ready.groupby("faculty").agg(staged_awards=("award_id", "count"), staged_amount=("amount_cad", "sum"))
              .join(target.groupby("faculty").agg(migrated_awards=("award_id", "count"), migrated_amount=("amount_cad", "sum")), how="outer")
              .fillna(0).reset_index())
    by_fac["difference"] = by_fac["staged_amount"] - by_fac["migrated_amount"]
    accounted = len(target) + len(review) + len(removed)
    checks = {
        "every source record accounted for": accounted == source_rows,
        "record count matches (staged vs migrated)": len(ready) == len(target),
        "dollar total matches": bool(abs(ready["amount_cad"].sum() - target["amount_cad"].sum()) < 0.005),
        "per-faculty totals match": bool((by_fac["difference"].abs() < 0.005).all()),
        "record-level fingerprint matches": _fingerprint(ready) == _fingerprint(target),
        "no held record was migrated": not set(review["award_id"]) & set(target["award_id"]),
    }
    return {
        "source_rows": source_rows, "migrated": len(target), "held_for_review": len(review),
        "removed_duplicates": len(removed), "accounted_for": accounted, "people_migrated": people_n,
        "migrated_amount": float(target["amount_cad"].sum()), "by_faculty": by_fac, "checks": checks,
        "passed": all(checks.values()),
    }
