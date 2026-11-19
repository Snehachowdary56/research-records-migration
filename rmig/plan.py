"""Example project plan for a migration like this one (roles such as "Records team" and "Vendor" are
placeholders). Steps this repo actually performs are marked Done; the rest show how the plan continues.
The project plan for the migration: schedule, risks, open issues, action items, requirements
traceability and user acceptance test (UAT) cases. Kept as data so the workbook and the docs stay in sync."""
from datetime import date

TASKS = [  # (id, task, owner, start, end, status)
    ("T1", "Plan: scope, schedule, risks", "Project assistant", date(2027, 1, 4), date(2027, 1, 15), "Done"),
    ("T2", "Profile legacy data (completeness, validity)", "Project assistant", date(2027, 1, 11), date(2027, 1, 22), "Done"),
    ("T3", "Define data quality rules (DQ-01 to DQ-14)", "Project assistant", date(2027, 1, 18), date(2027, 1, 29), "Done"),
    ("T4", "Clean, validate and de-duplicate records", "Project assistant", date(2027, 1, 25), date(2027, 2, 19), "Done"),
    ("T5", "Build target tables with constraints", "Project assistant", date(2027, 2, 1), date(2027, 2, 12), "Done"),
    ("T6", "Test migration and reconcile", "Project assistant", date(2027, 2, 15), date(2027, 3, 5), "Done"),
    ("T7", "Resolve records held for review", "Records team", date(2027, 2, 22), date(2027, 3, 19), "In progress"),
    ("T8", "User acceptance testing (UAT)", "Business users", date(2027, 3, 8), date(2027, 3, 26), "Not started"),
    ("T9", "Training and user guide", "Project assistant", date(2027, 3, 15), date(2027, 4, 2), "Not started"),
    ("T10", "Final migration and sign-off", "Project lead", date(2027, 4, 5), date(2027, 4, 16), "Not started"),
]

RISKS = [  # (id, risk, likelihood, impact, mitigation, owner)
    ("R1", "Records held for review are not resolved before go-live", "Medium", "High",
     "Weekly review list to the records team; escalate items older than 2 weeks", "Project assistant"),
    ("R2", "Duplicate records are migrated and inflate funding totals", "Low", "High",
     "Exact duplicates removed automatically; possible duplicates held for a person to decide", "Project assistant"),
    ("R3", "Vendor target system rejects records at go-live", "Medium", "Medium",
     "Test migration into a database with the same constraints; reconcile before sign-off", "Vendor"),
    ("R4", "Users not ready for the new system", "Medium", "Medium", "Training sessions and a user guide before go-live", "Project lead"),
    ("R5", "Personal information exposed during migration", "Low", "High",
     "Work only on the secured project drive; share summaries, not raw records", "Project lead"),
]

REQUIREMENTS = [  # (id, requirement, rules, tests)
    ("REQ-01", "Every legacy record is either migrated, held for review, or removed as a duplicate, with a reason", "DQ-11, DQ-12, all blocking rules", "test_every_record_accounted_for"),
    ("REQ-02", "No record with a missing or unknown PI, title, or valid amount is migrated", "DQ-05, DQ-06, DQ-08, DQ-09, DQ-10", "test_blocking_issues_are_held"),
    ("REQ-03", "Dates and amounts are stored in one standard format", "DQ-03, DQ-04", "test_formats_are_standardised"),
    ("REQ-04", "Faculty and status names use the standard lists", "DQ-01, DQ-02", "test_standard_lists"),
    ("REQ-05", "Duplicate people and duplicate awards are found", "DQ-11, DQ-12, DQ-14", "test_duplicates_found"),
    ("REQ-06", "Counts and dollar totals match between source and target, per faculty", "reconciliation", "test_reconciliation_balances"),
    ("REQ-07", "Every change is recorded in an issue log (no silent fixes)", "all rules", "test_issue_log_traces_changes"),
    ("REQ-08", "The target database rejects invalid records on its own", "database constraints", "test_database_rejects_bad_records"),
]

UAT = [  # (id, scenario, steps, expected, requirement)
    ("UAT-01", "Find an award by its ID", "Search award A00358 in the new system", "Award shows with standard faculty and status", "REQ-04"),
    ("UAT-02", "Check a faculty's total funding", "Compare the faculty total with the old report", "Totals match the reconciliation sheet", "REQ-06"),
    ("UAT-03", "Review a held record", "Open the Needs Review sheet, pick one record", "Record shows the reason it was held", "REQ-01"),
    ("UAT-04", "Try to save an award with no PI", "Enter an award without a PI", "System refuses to save it", "REQ-08"),
    ("UAT-05", "Check a merged researcher", "Search the researcher entered twice", "One profile with all their awards", "REQ-05"),
]

ACTIONS = [  # (id, action, owner, due, status)
    ("AI-1", "Send the list of records held for review to the records team", "Project assistant", date(2027, 3, 5), "Done"),
    ("AI-2", "Confirm the standard faculty list with the records team", "Records team", date(2027, 1, 29), "Open"),
    ("AI-3", "Confirm the vendor accepts the target table constraints", "Vendor", date(2027, 2, 12), "Open"),
    ("AI-4", "Book training rooms for UAT and training sessions", "Project assistant", date(2027, 3, 12), "Open"),
]
