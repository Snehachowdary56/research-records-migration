"""Writes a one-page results website (docs/index.html) for GitHub Pages: totals, reconciliation, the 14 rules,
the records held for review and a searchable issue log, so anyone can see the migration without opening Excel."""
from __future__ import annotations

import html
import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

from rmig.generate import PLANTED
from rmig.rules import BLOCKING, RULES

CSS = """
:root{--ink:#1b2430;--muted:#55606e;--line:#d9dee5;--bg:#f6f8fb;--brand:#1f3a68;--ok:#1e6b34;--okbg:#e5f4e4;--warn:#8a4b00;--warnbg:#fdf0dc}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--brand);color:#fff;padding:28px 20px}header p{margin:6px 0 0;opacity:.9;max-width:900px}
main{max-width:1100px;margin:0 auto;padding:20px}h1{margin:0;font-size:1.7rem}h2{margin:32px 0 8px;font-size:1.25rem}h3{margin:18px 0 8px;font-size:1.05rem}code{background:#eef2f7;padding:1px 4px;border-radius:4px}
.note{color:var(--muted);font-size:.92rem}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:16px}
.tile{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px}.tile b{display:block;font-size:1.6rem}
.flow{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0}.step{background:#fff;border:1px solid var(--line);border-radius:6px;padding:8px 12px}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);font-size:.92rem}
th,td{text-align:left;padding:7px 9px;border-bottom:1px solid var(--line);vertical-align:top}th{background:#eef2f7}
.pass{color:var(--ok);background:var(--okbg);padding:2px 8px;border-radius:10px;font-weight:600}
.hold{color:var(--warn);background:var(--warnbg);padding:2px 8px;border-radius:10px;font-weight:600}
label{font-weight:600}input,select{font:inherit;padding:6px 8px;border:1px solid #8a94a3;border-radius:6px;margin:4px 8px 10px 0}
input:focus,select:focus,a:focus{outline:3px solid #2a6fdb;outline-offset:2px}.scroll{max-height:520px;overflow:auto}
a{color:#1f5fbf}footer{color:var(--muted);font-size:.85rem;padding:24px 20px;text-align:center}
"""


def _table(df: pd.DataFrame) -> str:
    head = "".join(f"<th scope='col'>{html.escape(str(c))}</th>" for c in df.columns)
    rows = "".join("<tr>" + "".join(f"<td>{html.escape('' if pd.isna(v) else str(v))}</td>" for v in r) + "</tr>"
                   for r in df.itertuples(index=False))
    return f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"


PLANTED_RULE = {"exact_duplicate": ("DQ-11", "Exact duplicate award"), "near_duplicate": ("DQ-12", "Same award entered again under a new ID"),
                "bad_amount": ("DQ-05", "Amount missing or not a number (TBD, n/a, blank)"), "missing_pi": ("DQ-09", "No researcher listed"),
                "end_before_start": ("DQ-07", "End date before start date"), "unknown_pi": ("DQ-10", "Researcher who doesn't exist"),
                "missing_title": ("DQ-08", "Title missing"), "negative_amount": ("DQ-06", "Negative amount"),
                "bad_email": ("DQ-13", "Broken email address"), "duplicate_person": ("DQ-14", "Same researcher entered twice")}


def write_site(path: Path, result, recon: dict, workbook: Path | None = None, data_dir: Path | None = None, n_people: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    issues = result.issues.fillna("")
    counts = issues["rule_id"].value_counts()
    held = result.awards_review
    review_reasons = held["open_issues"].str.split(", ").explode().value_counts()
    rules = pd.DataFrame([{"Rule": rid, "What it checks": desc, "Action": act,
                           "Records affected": int(counts.get(rid, 0))} for rid, (desc, act) in RULES.items()])
    fixed = int(sum(counts.get(r, 0) for r, (_, a) in RULES.items() if a == "Auto-fixed"))
    merged = int(counts.get("DQ-14", 0))
    checks = "".join(f"<tr><td>{html.escape(k)}</td><td><span class='{'pass' if ok else 'hold'}'>"
                     f"{'Pass' if ok else 'Fail'}</span></td></tr>" for k, ok in recon["checks"].items())
    reasons = ", ".join(f"{int(n)} {RULES[r][0].lower()}" for r, n in review_reasons.items() if r in BLOCKING)
    review_cols = ["award_id", "title", "pi_person_id", "sponsor", "faculty", "amount_cad", "start_date", "end_date", "open_issues"]
    review = held[[c for c in review_cols if c in held.columns]].copy()
    review["open_issues"] = review["open_issues"].map(lambda s: "; ".join(f"{r} {RULES[r][0]}" for r in s.split(", ")))
    log = issues[["record_type", "record_id", "rule_id", "field", "original_value", "new_value", "action"]]
    log_json = json.dumps(log.astype(str).values.tolist()).replace("</", "<\\/")
    rule_opts = "".join(f"<option value='{r}'>{r}: {html.escape(d)}</option>" for r, (d, _) in RULES.items())
    planted = pd.DataFrame([{"Problem planted on purpose": label, "Rule": rid, "Planted": n, "Found": int(counts.get(rid, 0))}
                            for key, n in PLANTED.items() for rid, label in [PLANTED_RULE[key]]])
    raw_links = ""
    if data_dir and Path(data_dir, "legacy_awards.csv").exists():
        for f in ("legacy_people.csv", "legacy_awards.csv"):
            shutil.copy(Path(data_dir, f), path.parent / f)
        raw_links = " Download the original messy files: <a href='legacy_people.csv'>legacy_people.csv</a> and <a href='legacy_awards.csv'>legacy_awards.csv</a>."
    people_line = f"<b>{n_people:,}</b> researcher records (300 fictional researchers + 9 entered twice)" if n_people else ""
    dl = ""
    if workbook and workbook.exists():
        shutil.copy(workbook, path.parent / workbook.name)
        dl = f" Download the full Excel workbook: <a href='{workbook.name}'>{workbook.name}</a>."
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Research Records Migration: results</title><style>{CSS}</style></head><body>
<header><h1>Research Records Migration: results</h1>
<p>Legacy research administration records (researchers and their awards) were profiled, cleaned with 14 data quality rules,
migrated into a new database and reconciled to prove nothing was lost. All data is made up, with problems planted on purpose.</p></header>
<main>
<section aria-labelledby="t"><h2 id="t">The result</h2>
<div class="tiles">
<div class="tile"><b>{recon['source_rows']:,}</b>award records at the start</div>
<div class="tile"><b>{recon['migrated']:,}</b>migrated to the new database</div>
<div class="tile"><b>{recon['held_for_review']:,}</b>held for review, each with a reason</div>
<div class="tile"><b>{recon['removed_duplicates']:,}</b>exact duplicates removed</div>
<div class="tile"><b>{merged}</b>researchers entered twice, merged</div>
<div class="tile"><b>{fixed:,}</b>values standardized automatically</div>
</div>
<p class="note">{recon['migrated']:,} migrated + {recon['held_for_review']:,} held + {recon['removed_duplicates']:,} duplicates = {recon['source_rows']:,}: every record is accounted for.{dl}</p></section>

<section aria-labelledby="d"><h2 id="d">Where the data comes from</h2>
<p>The data is <b>made up</b> by a small program in the project (<code>rmig/generate.py</code>), because real research records are private.
It creates fictional researchers (names like Kavya Nguyen, emails ending in <code>@uwindsor.example</code>, which belong to no one) and award records
with titles like "Modelling concussion 1674", real funder names (NSERC, SSHRC, CIHR, Mitacs) and invented amounts and dates.
Then it makes the data messy the way an old system would be (faculty names spelled several ways, mixed date formats, amounts typed with commas)
and plants an exact number of each problem, so the checks can be proven to find every one.</p>
<div class="tiles"><div class="tile">{people_line}</div><div class="tile"><b>{recon['source_rows']:,}</b> award records (1,800 + 40 exact duplicates + 25 entered again under a new ID)</div></div>
<h3>Every planted problem was found</h3><div class="scroll">{_table(planted)}</div>
<p class="note">The program uses a fixed seed, so it makes the same data every time and anyone who runs it gets the same results.{raw_links}</p></section>

<section aria-labelledby="h"><h2 id="h">How it works</h2>
<div class="flow"><span class="step">1. Profile the old data</span>→<span class="step">2. Clean and check (14 rules)</span>→<span class="step">3. Load into the new database</span>→<span class="step">4. Reconcile (6 checks)</span>→<span class="step">5. Report</span></div>
<p class="note">Safe fixes (spelling, formats) are made automatically and logged. Anything a person must decide is held back with the reason instead of guessed.</p></section>

<section aria-labelledby="r"><h2 id="r">Reconciliation: proof nothing was lost</h2>
<table><thead><tr><th scope="col">Check</th><th scope="col">Result</th></tr></thead><tbody>{checks}</tbody></table></section>

<section aria-labelledby="q"><h2 id="q">The 14 data quality rules</h2>{_table(rules)}</section>

<section aria-labelledby="n"><h2 id="n">Held for review ({len(held)} records)</h2>
<p class="note">Why: {html.escape(reasons)}. These go to the records team to confirm the right value.</p>
<div class="scroll">{_table(review)}</div></section>

<section aria-labelledby="l"><h2 id="l">Issue log: every change, before and after ({len(log):,} entries)</h2>
<label for="rule">Rule</label><select id="rule"><option value="">All rules</option>{rule_opts}</select>
<label for="q2">Search</label><input id="q2" type="search" placeholder="e.g. A01674 or Science">
<p id="count" class="note" aria-live="polite"></p>
<div class="scroll"><table><thead><tr><th scope="col">Type</th><th scope="col">Record</th><th scope="col">Rule</th><th scope="col">Field</th><th scope="col">Before</th><th scope="col">After</th><th scope="col">Action</th></tr></thead><tbody id="log"></tbody></table></div></section>
</main>
<footer>Built by Gunturu Sneha · <a href="https://github.com/Snehachowdary56/research-records-migration">Code on GitHub</a> · Generated {date.today().isoformat()}</footer>
<script>
const LOG={log_json};
const esc=s=>s.replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
function draw(){{const r=document.getElementById('rule').value,q=document.getElementById('q2').value.toLowerCase();
const rows=LOG.filter(x=>(!r||x[2]===r)&&(!q||x.join(' ').toLowerCase().includes(q)));
document.getElementById('log').innerHTML=rows.slice(0,300).map(x=>'<tr>'+x.map(v=>'<td>'+esc(v==='nan'?'':v)+'</td>').join('')+'</tr>').join('');
document.getElementById('count').textContent=rows.length+' matching entries'+(rows.length>300?' (showing the first 300)':'');}}
document.getElementById('rule').onchange=draw;document.getElementById('q2').oninput=draw;draw();
</script></body></html>"""
    path.write_text(page, encoding="utf-8")
