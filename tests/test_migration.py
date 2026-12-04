"""One test per requirement (see the Requirements Traceability sheet), plus end-to-end checks."""
import openpyxl
import pandas as pd
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from rmig.clean import clean
from rmig.generate import PLANTED, generate
from rmig.load import load
from rmig.reconcile import reconcile
from rmig.report import write_status, write_workbook
from rmig.rules import BLOCKING, FACULTY_MAP, STATUS_MAP


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    people, awards = generate()
    result = clean(people, awards)
    db = tmp_path_factory.mktemp("db") / "t.db"
    engine = load(result.people, result.awards_ready, f"sqlite:///{db}")
    recon = reconcile(len(awards), result.awards_ready, result.awards_review, result.removed_duplicates, engine)
    return people, awards, result, engine, recon


def count(result, rule):
    return int((result.issues["rule_id"] == rule).sum())


def test_every_record_accounted_for(run):  # REQ-01
    _, awards, result, _, recon = run
    ids = list(result.awards_ready["award_id"]) + list(result.awards_review["award_id"])
    assert len(ids) == len(set(ids))
    assert recon["accounted_for"] == len(awards) == 1865


def test_blocking_issues_are_held(run):  # REQ-02
    _, _, result, _, _ = run
    blocked_ids = set(result.issues.loc[result.issues["rule_id"].isin(BLOCKING), "record_id"])
    assert blocked_ids == set(result.awards_review["award_id"])
    assert not blocked_ids & set(result.awards_ready["award_id"])
    ready = result.awards_ready
    assert ready["pi_person_id"].notna().all() and (ready["title"] != "").all() and (ready["amount_cad"] >= 0).all()


def test_planted_problems_are_all_found(run):
    _, _, result, _, _ = run
    assert count(result, "DQ-09") == PLANTED["missing_pi"]
    assert count(result, "DQ-10") == PLANTED["unknown_pi"]
    assert count(result, "DQ-07") == PLANTED["end_before_start"]
    assert count(result, "DQ-05") == PLANTED["bad_amount"]
    assert count(result, "DQ-06") == PLANTED["negative_amount"]
    assert count(result, "DQ-08") == PLANTED["missing_title"]


def test_formats_are_standardised(run):  # REQ-03
    _, _, result, _, _ = run
    ready = result.awards_ready
    assert ready["start_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}").all()
    assert ready["amount_cad"].map(lambda v: isinstance(v, float)).all()
    assert count(result, "DQ-03") > 0 and count(result, "DQ-04") > 0


def test_standard_lists(run):  # REQ-04
    _, _, result, _, _ = run
    assert set(result.awards_ready["faculty"]) <= set(FACULTY_MAP.values())
    assert set(result.awards_ready["status"]) <= set(STATUS_MAP.values())
    assert set(result.people["faculty"]) <= set(FACULTY_MAP.values())


def test_duplicates_found(run):  # REQ-05
    _, _, result, _, _ = run
    assert len(result.removed_duplicates) == count(result, "DQ-11") == PLANTED["exact_duplicate"]
    assert count(result, "DQ-12") == PLANTED["near_duplicate"]
    assert count(result, "DQ-14") == PLANTED["duplicate_person"]
    assert result.people["email"].is_unique


def test_reconciliation_balances(run):  # REQ-06
    *_, recon = run
    assert recon["passed"], recon["checks"]
    assert (recon["by_faculty"]["difference"].abs() < 0.005).all()


def test_reconciliation_catches_a_lost_record(run):
    _, awards, result, engine, _ = run
    with engine.begin() as con:
        gone = con.execute(text("SELECT award_id FROM award LIMIT 1")).scalar_one()
        con.execute(text("DELETE FROM award WHERE award_id = :a"), {"a": gone})
    recon = reconcile(len(awards), result.awards_ready, result.awards_review, result.removed_duplicates, engine)
    assert not recon["passed"]
    assert not recon["checks"]["every source record accounted for"]
    assert not recon["checks"]["dollar total matches"]


def test_issue_log_traces_changes(run):  # REQ-07
    _, awards, result, _, _ = run
    raw = awards.set_index("award_id")
    for _, row in result.awards_ready.sample(200, random_state=1).iterrows():
        before = raw.loc[row["award_id"]]
        if isinstance(before, pd.DataFrame):
            before = before.iloc[0]
        logged = set(result.issues.loc[result.issues["record_id"] == row["award_id"], "field"])
        if before["faculty"] != row["faculty"]:
            assert "faculty" in logged
        if before["status"] != row["status"]:
            assert "status" in logged


@pytest.mark.parametrize("change", [
    {"pi_person_id": "P9999"},          # unknown PI (foreign key)
    {"title": ""},                      # empty title
    {"amount_cad": -1.0},               # negative amount
    {"end_date": "2000-01-01"},         # ends before it starts
    {"status": "Maybe"},                # not in the standard list
])
def test_database_rejects_bad_records(tmp_path, change):  # REQ-08
    people, awards = generate()
    result = clean(people, awards)
    engine = load(result.people, result.awards_ready, f"sqlite:///{tmp_path / 'x.db'}")
    row = {**result.awards_ready.iloc[0].to_dict(), "award_id": "NEW1", **change}
    cols = ", ".join(row)
    with pytest.raises(IntegrityError), engine.begin() as con:
        con.execute(text("PRAGMA foreign_keys = ON"))
        con.execute(text(f"INSERT INTO award ({cols}) VALUES ({', '.join(':' + c for c in row)})"), row)


def test_reports_are_written(run, tmp_path):
    people, awards, result, _, recon = run
    from rmig.profile import profile
    write_workbook(tmp_path / "w.xlsx", result, recon, pd.concat([profile(people, "people"), profile(awards, "awards")]))
    write_status(tmp_path / "s.md", result, recon)
    wb = openpyxl.load_workbook(tmp_path / "w.xlsx")
    for sheet in ["Issue Log", "Needs Review", "Reconciliation", "Schedule (Gantt)", "Risk Register",
                  "Requirements Traceability", "UAT Test Cases"]:
        assert sheet in wb.sheetnames
    assert wb["Needs Review"].max_row == len(result.awards_review) + 1
    assert "all checks passed" in (tmp_path / "s.md").read_text()


def test_results_website_is_written(run, tmp_path):
    from rmig.site import write_site
    _, _, result, _, recon = run
    write_site(tmp_path / "index.html", result, recon)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert f"{recon['migrated']:,}" in page and "Reconciliation" in page
    assert page.count("<span class='pass'>Pass</span>") == len(recon["checks"])
    assert "Held for review (108 records)" in page
