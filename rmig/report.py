"""Writes the project workbook (Excel) and a status report (Markdown)."""
from __future__ import annotations

from datetime import timedelta

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from rmig import plan
from rmig.rules import RULES

HEAD = PatternFill("solid", fgColor="1F3A68")
BAR = {"Done": "2E7D32", "In progress": "1F6FB2", "Not started": "B0BEC5"}


def _sheet(wb, title, df: pd.DataFrame, widths=None):
    ws = wb.create_sheet(title)
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append([v.item() if hasattr(v, "item") else v for v in row])
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for i, col in enumerate(df.columns, 1):
        w = (widths or {}).get(col) or min(60, max(12, len(str(col)) + 2, *(len(str(v)) + 2 for v in df[col].head(200))))
        ws.column_dimensions[get_column_letter(i)].width = w
    return ws


def _gantt(wb):
    ws = wb.create_sheet("Schedule (Gantt)")
    start = min(t[3] for t in plan.TASKS)
    start -= timedelta(days=start.weekday())
    weeks = [start + timedelta(weeks=k) for k in range(16)]
    ws.append(["ID", "Task", "Owner", "Start", "End", "Status"] + [w.strftime("%b %d") for w in weeks])
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
    for t in plan.TASKS:
        ws.append(list(t))
        r = ws.max_row
        for k, w in enumerate(weeks):
            if t[3] <= w + timedelta(days=6) and t[4] >= w:
                ws.cell(r, 7 + k).fill = PatternFill("solid", fgColor=BAR[t[5]])
    for col, w in zip("ABCDEF", (5, 44, 18, 12, 12, 12), strict=True):
        ws.column_dimensions[col].width = w
    for k in range(len(weeks)):
        ws.column_dimensions[get_column_letter(7 + k)].width = 7
        ws.cell(1, 7 + k).alignment = Alignment(text_rotation=90)
    ws.freeze_panes = "G2"
    ws.cell(ws.max_row + 2, 2, "Green = done, blue = in progress, grey = not started")
    ws.cell(ws.max_row + 1, 2, "Example plan for a 4-month term (Jan to Apr 2027). 'Done' marks the steps this program already performs "
                               "(profile, rules, cleaning, loading, reconciliation); the rest need real people (records team, staff testers, project lead).")


def write_workbook(path, result, recon, profiles: pd.DataFrame) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    rows = [
        ("Research records migration: summary", ""),
        ("Records in the legacy export", recon["source_rows"]),
        ("Migrated", recon["migrated"]),
        ("Held for review", recon["held_for_review"]),
        ("Removed as exact duplicates", recon["removed_duplicates"]),
        ("People migrated (after merging duplicates)", recon["people_migrated"]),
        ("Funding migrated (CAD)", recon["migrated_amount"]),
        ("Reconciliation", "PASSED" if recon["passed"] else "FAILED"),
    ]
    for r in rows:
        ws.append(list(r))
    ws["A1"].font = Font(bold=True, size=14)
    ws["B7"].number_format = "#,##0"
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 44, 18
    ws.column_dimensions["C"].width, ws.column_dimensions["D"].width = 18, 62
    counts = result.issues.groupby(["rule_id", "action"]).size().reset_index(name="records")
    counts["problem"] = counts["rule_id"].map(lambda r: RULES[r][0])
    ws.append([])
    ws.append(["Issues by rule", "Records", "Action", "Problem"])
    first = ws.max_row + 1
    for _, c in counts.iterrows():
        ws.append([c["rule_id"], int(c["records"]), c["action"], c["problem"]])
    chart = BarChart()
    chart.type, chart.title, chart.y_axis.title = "bar", "Records affected by each data quality rule", "Records"
    chart.add_data(Reference(ws, min_col=2, min_row=first - 1, max_row=ws.max_row), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=first, max_row=ws.max_row))
    chart.height, chart.width, chart.legend = 8, 22, None
    ws.add_chart(chart, f"A{ws.max_row + 2}")

    _sheet(wb, "Data Profile", profiles)
    _sheet(wb, "Issue Log", result.issues, {"problem": 50, "original_value": 24, "new_value": 24})
    _sheet(wb, "Needs Review", result.awards_review)
    checks = pd.DataFrame([{"check": k, "result": "Pass" if v else "FAIL"} for k, v in recon["checks"].items()])
    ws_r = _sheet(wb, "Reconciliation", checks, {"check": 46})
    ws_r.append([])
    ws_r.append(list(recon["by_faculty"].columns))
    for row in recon["by_faculty"].itertuples(index=False):
        ws_r.append([v.item() if hasattr(v, "item") else v for v in row])
    ws_r.conditional_formatting.add(f"B2:B{len(checks) + 1}", CellIsRule(operator="equal", formula=['"FAIL"'], fill=PatternFill("solid", fgColor="F8D7DA")))
    _gantt(wb)
    _sheet(wb, "Risk Register", pd.DataFrame(plan.RISKS, columns=["ID", "Risk", "Likelihood", "Impact", "Mitigation", "Owner"]), {"Risk": 50, "Mitigation": 60})
    issue_log = pd.DataFrame([
        ("I-1", f"{recon['held_for_review']} award records held for review", "Records team", "Open", "Review list sent (AI-1)"),
        ("I-2", f"{int((result.issues['rule_id'] == 'DQ-13').sum())} researcher emails are not valid", "Records team", "Open", "Ask faculties for correct emails"),
        ("I-3", f"{int((result.issues['rule_id'] == 'DQ-14').sum())} researchers were entered twice", "Project assistant", "Closed", "Merged automatically; awards re-linked"),
    ], columns=["ID", "Issue", "Owner", "Status", "Next step"])
    _sheet(wb, "Project Issues", issue_log, {"Issue": 46, "Next step": 44})
    _sheet(wb, "Action Items", pd.DataFrame(plan.ACTIONS, columns=["ID", "Action", "Owner", "Due", "Status"]), {"Action": 60})
    _sheet(wb, "Requirements Traceability", pd.DataFrame(plan.REQUIREMENTS, columns=["ID", "Requirement", "Rules", "Automated test"]), {"Requirement": 70})
    uat = pd.DataFrame(plan.UAT, columns=["ID", "Scenario", "Steps", "Expected result", "Requirement"])
    uat["Result"] = ""
    uat["Tester"] = ""
    _sheet(wb, "UAT Test Cases", uat, {"Steps": 44, "Expected result": 44})
    wb.save(path)


def write_status(path, result, recon) -> None:
    done = sum(t[5] == "Done" for t in plan.TASKS)
    lines = [
        "# Status report: research records migration",
        "",
        f"**Overall:** {'On track' if recon['passed'] else 'At risk'} · {done} of {len(plan.TASKS)} tasks done (example plan for a 4-month term: 'done' = steps this program already performs)",
        "",
        "## Results this run",
        f"- {recon['source_rows']:,} legacy award records: {recon['migrated']:,} migrated, {recon['held_for_review']} held for review, "
        f"{recon['removed_duplicates']} exact duplicates removed",
        f"- {recon['people_migrated']} researchers migrated after merging {int((result.issues['rule_id'] == 'DQ-14').sum())} duplicates",
        f"- Reconciliation: {'all checks passed' if recon['passed'] else 'FAILED, see the Reconciliation sheet'} "
        f"(CAD {recon['migrated_amount']:,.0f} migrated)",
        "",
        "## Needs attention",
    ]
    held = result.awards_review["open_issues"].str.split(", ").explode().value_counts()
    lines += [f"- {n} records: {(RULES[r][0] if RULES[r][0][:2].isupper() else RULES[r][0][0].lower() + RULES[r][0][1:])} ({r})" for r, n in held.items()]
    lines += ["", "## Top risks"] + [f"- **{r[0]}** {r[1]} (impact {r[3]}): {r[4]}" for r in plan.RISKS if r[3] == "High"]
    lines += ["", "## Next steps"] + [f"- {t[1]} ({t[2]}, by {t[4]:%b %d})" for t in plan.TASKS if t[5] != "Done"][:3]
    open(path, "w").write("\n".join(lines) + "\n")
