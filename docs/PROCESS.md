# Migration process and operating procedure

## Workflow

```mermaid
flowchart LR
  A["Legacy export<br/>(CSV)"] --> B["1. Profile<br/>completeness, validity"]
  B --> C["2. Clean and validate<br/>14 data quality rules"]
  C -->|passes every check| D["3. Load into target<br/>(constraints enforced)"]
  C -->|exact duplicate| X["Removed<br/>(logged)"]
  C -->|blocking issue| R["Needs Review list<br/>(records team)"]
  R -->|fixed in source| A
  D --> E["4. Reconcile<br/>counts, totals, fingerprint"]
  E -->|all checks pass| F["5. UAT and sign-off"]
  E -->|any check fails| G["Stop and investigate"]
```

## Procedure for each migration run

1. Put the latest legacy export (`legacy_people.csv`, `legacy_awards.csv`) in `data/`.
2. Run `python -m rmig`. It prints the reconciliation checks; all must show `[x]`.
3. Open `output/migration_workbook.xlsx`:
   - **Summary**: totals and records affected by each rule.
   - **Needs Review**: records held back, with the reason (`open_issues`). Send this list to the records team.
   - **Reconciliation**: every check must say *Pass*; per-faculty totals must have a difference of 0.
4. Update the **Schedule**, **Risk Register**, **Project Issues** and **Action Items** sheets, and send
   `output/status_report.md` to the project lead.
5. When the records team has fixed held records in the source system, export again and repeat from step 1.

## Escalation

Escalate to the project lead the same day if a reconciliation check fails, if held records are not resolved
within two weeks (risk R1), or if any personal information is found outside the secured project drive (R5).

## Confidentiality

Research records contain personal information. Work only on the secured project drive, share summaries and
record IDs rather than raw exports, and never email exports. This repository uses **made-up data only**.
