"""Run the whole migration: python -m rmig"""
import argparse
import os
from pathlib import Path

import pandas as pd

from rmig import generate
from rmig.clean import clean
from rmig.load import load
from rmig.profile import profile
from rmig.reconcile import reconcile
from rmig.report import write_status, write_workbook
from rmig.site import write_site


def main() -> int:
    p = argparse.ArgumentParser(description="Clean, validate, migrate and reconcile legacy research records")
    p.add_argument("--data", default="data")
    p.add_argument("--out", default="output")
    p.add_argument("--db", default=os.getenv("DATABASE_URL"))
    p.add_argument("--site", default="docs", help="folder for the results website (GitHub Pages)")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    if not Path(a.data, "legacy_awards.csv").exists():
        generate.write(a.data)
    people = pd.read_csv(Path(a.data, "legacy_people.csv"), dtype=str, keep_default_na=False)
    awards = pd.read_csv(Path(a.data, "legacy_awards.csv"), dtype=str, keep_default_na=False)
    profiles = pd.concat([profile(people, "people"), profile(awards, "awards")])
    result = clean(people, awards)
    engine = load(result.people, result.awards_ready, a.db or f"sqlite:///{out / 'research_admin.db'}")
    recon = reconcile(len(awards), result.awards_ready, result.awards_review, result.removed_duplicates, engine)
    write_workbook(out / "migration_workbook.xlsx", result, recon, profiles)
    write_status(out / "status_report.md", result, recon)
    result.issues.to_csv(out / "issue_log.csv", index=False)
    write_site(Path(a.site) / "index.html", result, recon, out / "migration_workbook.xlsx", Path(a.data), len(people))
    print(f"{recon['source_rows']} records: {recon['migrated']} migrated, {recon['held_for_review']} held for review, "
          f"{recon['removed_duplicates']} duplicates removed; reconciliation {'PASSED' if recon['passed'] else 'FAILED'}")
    for check, ok in recon["checks"].items():
        print(f"  [{'x' if ok else ' '}] {check}")
    return 0 if recon["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
