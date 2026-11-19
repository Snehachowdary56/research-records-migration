"""Cleans and validates the legacy export. Every change or problem goes into an issue log, so nothing is
fixed silently and every record can be traced."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd

from rmig.rules import BLOCKING, FACULTY_MAP, RULES, STATUS_MAP

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


@dataclass
class CleanResult:
    people: pd.DataFrame
    awards_ready: pd.DataFrame        # passed every check, ready to migrate
    awards_review: pd.DataFrame       # held back until someone resolves the issue
    removed_duplicates: pd.DataFrame
    issues: pd.DataFrame = field(default_factory=pd.DataFrame)


def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s if s is not None and s == s else "")).strip()


def _parse_date(raw: str):
    raw = _norm(raw)
    for fmt, fixed in (("%Y-%m-%d", False), ("%d/%m/%Y", True)):
        try:
            return datetime.strptime(raw, fmt).date(), fixed
        except ValueError:
            pass
    return None, False


def clean(people_raw: pd.DataFrame, awards_raw: pd.DataFrame) -> CleanResult:
    issues: list[dict] = []

    def log(kind, rid, rule, fld, before, after=""):
        issues.append({"record_type": kind, "record_id": rid, "rule_id": rule, "problem": RULES[rule][0],
                       "field": fld, "original_value": before, "new_value": after, "action": RULES[rule][1]})

    # ---- people ----
    people = people_raw.copy().astype(str)
    for col in people.columns:
        people[col] = people[col].map(_norm)
    people["email"] = people["email"].str.lower()
    people["first_name"] = people["first_name"].str.title()
    for i, row in people.iterrows():
        fac = FACULTY_MAP.get(row["faculty"].lower())
        if fac and fac != row["faculty"]:
            log("person", row["person_id"], "DQ-01", "faculty", people_raw.at[i, "faculty"], fac)
            people.at[i, "faculty"] = fac
        if not EMAIL.match(row["email"]):
            log("person", row["person_id"], "DQ-13", "email", people_raw.at[i, "email"])
    merged = {}
    first_by_email = {}
    for _, row in people.iterrows():
        if EMAIL.match(row["email"]) and row["email"] in first_by_email:
            merged[row["person_id"]] = first_by_email[row["email"]]
            log("person", row["person_id"], "DQ-14", "person_id", row["person_id"], first_by_email[row["email"]])
        else:
            first_by_email.setdefault(row["email"], row["person_id"])
    people = people[~people["person_id"].isin(merged)].reset_index(drop=True)
    people["email_valid"] = people["email"].map(lambda e: bool(EMAIL.match(e)))
    known = set(people["person_id"])

    # ---- awards: exact duplicates first ----
    raw = awards_raw.copy().astype(str).replace({"nan": ""})
    dup_mask = raw.duplicated(keep="first")
    removed = raw[dup_mask].copy()
    for _, row in removed.iterrows():
        log("award", row["award_id"], "DQ-11", "(whole record)", "duplicate row")
    awards = raw[~dup_mask].copy().reset_index(drop=True)

    blocked: dict[str, set] = {}
    out_rows = []
    for _, row in awards.iterrows():
        rid = row["award_id"]
        rec = {"award_id": rid}
        problems = set()

        title = _norm(row["title"])
        if not title:
            log("award", rid, "DQ-08", "title", row["title"])
            problems.add("DQ-08")
        rec["title"] = title

        pi = _norm(row["pi_person_id"])
        pi = merged.get(pi, pi)
        if not pi:
            log("award", rid, "DQ-09", "pi_person_id", "")
            problems.add("DQ-09")
        elif pi not in known:
            log("award", rid, "DQ-10", "pi_person_id", pi)
            problems.add("DQ-10")
        rec["pi_person_id"] = pi or None

        rec["sponsor"] = _norm(row["sponsor"])
        fac = FACULTY_MAP.get(_norm(row["faculty"]).lower())
        if fac and fac != row["faculty"]:
            log("award", rid, "DQ-01", "faculty", row["faculty"], fac)
        rec["faculty"] = fac or _norm(row["faculty"])

        st = STATUS_MAP.get(_norm(row["status"]).lower())
        if st and st != row["status"]:
            log("award", rid, "DQ-02", "status", row["status"], st)
        rec["status"] = st or _norm(row["status"])

        amt_raw = _norm(row["amount_cad"])
        amount = None
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+", amt_raw):
            amount = float(amt_raw.replace(",", ""))
            log("award", rid, "DQ-04", "amount_cad", amt_raw, f"{amount:.0f}")
        elif re.fullmatch(r"-?\d+(\.\d+)?", amt_raw):
            amount = float(amt_raw)
        else:
            log("award", rid, "DQ-05", "amount_cad", amt_raw)
            problems.add("DQ-05")
        if amount is not None and amount < 0:
            log("award", rid, "DQ-06", "amount_cad", amt_raw)
            problems.add("DQ-06")
        rec["amount_cad"] = amount

        dates = {}
        for col in ("start_date", "end_date"):
            d, fixed = _parse_date(row[col])
            if fixed:
                log("award", rid, "DQ-03", col, row[col], d.isoformat())
            dates[col] = d
        if dates["start_date"] and dates["end_date"] and dates["end_date"] < dates["start_date"]:
            log("award", rid, "DQ-07", "end_date", f"{dates['start_date']} to {dates['end_date']}")
            problems.add("DQ-07")
        rec["start_date"] = dates["start_date"].isoformat() if dates["start_date"] else None
        rec["end_date"] = dates["end_date"].isoformat() if dates["end_date"] else None

        blocked[rid] = problems
        out_rows.append(rec)

    awards = pd.DataFrame(out_rows)
    # ---- possible duplicates: same content under a different ID ----
    first_seen: dict[str, str] = {}
    for _, row in awards.iterrows():
        if not row["title"]:
            continue
        key = "|".join(str(row[c]).lower() for c in ("title", "pi_person_id", "start_date", "amount_cad"))
        if key in first_seen:
            log("award", row["award_id"], "DQ-12", "award_id", row["award_id"], f"possible duplicate of {first_seen[key]}")
            blocked[row["award_id"]].add("DQ-12")
        else:
            first_seen[key] = row["award_id"]

    hold = awards["award_id"].map(lambda r: bool(blocked[r] & BLOCKING))
    review = awards[hold].copy()
    review["open_issues"] = review["award_id"].map(lambda r: ", ".join(sorted(blocked[r])))
    return CleanResult(
        people=people,
        awards_ready=awards[~hold].reset_index(drop=True),
        awards_review=review.reset_index(drop=True),
        removed_duplicates=removed.reset_index(drop=True),
        issues=pd.DataFrame(issues),
    )
