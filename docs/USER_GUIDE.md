# User guide: reviewing records held back from the migration

This guide is for the records team. It explains how to resolve records that were **held for review**
instead of being migrated.

## Where to find them

Open `migration_workbook.xlsx` and go to the **Needs Review** sheet. Each row is one award record.
The **open_issues** column lists why it was held.

## What each issue means and how to fix it

| Code | What it means | How to fix it in the source system |
|---|---|---|
| DQ-05 | Amount missing or not a number (for example "TBD") | Enter the awarded amount in dollars |
| DQ-06 | Amount is negative | Check the award letter and correct the amount |
| DQ-07 | End date is before start date | Check the award letter; usually the dates were swapped |
| DQ-08 | Title is missing | Enter the project title from the application |
| DQ-09 | No principal investigator (PI) | Add the PI's person ID |
| DQ-10 | PI ID does not exist in the people list | Add the researcher to the people list, or correct the ID |
| DQ-12 | Possible duplicate of another award | Compare both records; if they are the same award, retire one |

Fixed automatically (no action needed, listed in the **Issue Log** for audit): faculty names (DQ-01),
status codes (DQ-02), date formats (DQ-03), amounts with commas (DQ-04), exact duplicate rows (DQ-11) and
researchers entered twice (DQ-14). Invalid emails (DQ-13) are migrated but flagged; please send the correct
address to the project assistant.

## After fixing

Tell the project assistant which award IDs you fixed. They will run the migration again; fixed records move
from **Needs Review** into the new system, and the reconciliation checks confirm nothing was lost.
