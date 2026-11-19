"""Creates a synthetic legacy export of research administration records (people and awards) with
realistic data quality problems planted on purpose, so every cleaning rule can be tested.
All names and numbers are made up."""
from __future__ import annotations

import random
from datetime import date, timedelta

import pandas as pd

FACULTIES = ["Science", "Engineering", "Business", "Arts, Humanities and Social Sciences", "Human Kinetics", "Nursing"]
FACULTY_VARIANTS = {  # how the old system spelled the same faculty
    "Science": ["Science", "Fac. of Science", "SCIENCE", "science "],
    "Engineering": ["Engineering", "Faculty of Engineering", "Eng."],
    "Business": ["Business", "Odette / Business", "BUSINESS"],
    "Arts, Humanities and Social Sciences": ["Arts, Humanities and Social Sciences", "FAHSS", "Arts & Humanities"],
    "Human Kinetics": ["Human Kinetics", "HK", "human kinetics"],
    "Nursing": ["Nursing", "Fac. of Nursing"],
}
SPONSORS = ["NSERC", "SSHRC", "CIHR", "Mitacs", "Ontario Research Fund", "Industry partner"]
STATUS_VARIANTS = {"Active": ["Active", "ACTIVE", "act"], "Closed": ["Closed", "closed", "CLSD"], "Pending": ["Pending", "pend", "PENDING"]}
FIRST = ["Amara", "Ben", "Chen", "Divya", "Elena", "Farid", "Grace", "Hiro", "Isla", "Jonah", "Kavya", "Liam", "Maya", "Noor", "Omar", "Priya"]
LAST = ["Singh", "Tremblay", "Nguyen", "Okafor", "Martin", "Rossi", "Khan", "Roy", "Patel", "Wilson", "Li", "Haddad"]
TOPICS = ["water quality", "battery materials", "supply chains", "youth sport", "nurse staffing", "Great Lakes fish",
          "machine learning in health", "border trade", "autonomous vehicles", "Indigenous language", "soil carbon", "concussion"]

# How many of each problem to plant (also used by the tests).
PLANTED = {
    "exact_duplicate": 40,
    "near_duplicate": 25,
    "missing_pi": 18,
    "unknown_pi": 12,
    "end_before_start": 15,
    "bad_amount": 20,
    "negative_amount": 8,
    "missing_title": 10,
    "bad_email": 14,
    "duplicate_person": 9,
}


def generate(n_people: int = 300, n_awards: int = 1800, seed: int = 7) -> tuple[pd.DataFrame, pd.DataFrame]:
    rnd = random.Random(seed)

    people = []
    for i in range(1, n_people + 1):
        first, last = rnd.choice(FIRST), rnd.choice(LAST)
        fac = rnd.choice(FACULTIES)
        people.append({"person_id": f"P{i:04d}", "first_name": first, "last_name": last,
                       "email": f"{first.lower()}.{last.lower()}{i}@uwindsor.example",
                       "faculty": rnd.choice(FACULTY_VARIANTS[fac])})
    for idx in rnd.sample(range(n_people), PLANTED["bad_email"]):
        people[idx]["email"] = people[idx]["email"].replace("@", " at ")
    # the same person entered twice under a new ID (same email, different case/spacing)
    for k, idx in enumerate(rnd.sample(range(n_people), PLANTED["duplicate_person"])):
        p = dict(people[idx])
        if "@" not in p["email"]:
            p["email"] = f"dup{k}@uwindsor.example"
            people[idx]["email"] = p["email"]
        p["person_id"] = f"P{n_people + k + 1:04d}"
        p["email"] = "  " + p["email"].upper()
        p["first_name"] = p["first_name"].upper()
        people.append(p)

    awards = []
    start0 = date(2019, 1, 1)
    for i in range(1, n_awards + 1):
        start = start0 + timedelta(days=rnd.randint(0, 2400))
        end = start + timedelta(days=rnd.choice([365, 730, 1095, 1460]))
        pi = people[rnd.randrange(n_people)]
        status = "Closed" if end < date(2026, 11, 1) else rnd.choice(["Active", "Active", "Pending"])
        awards.append({
            "award_id": f"A{i:05d}",
            "title": f"{rnd.choice(['Study of', 'Modelling', 'Improving', 'Mapping', 'Testing'])} {rnd.choice(TOPICS)} {i}",
            "pi_person_id": pi["person_id"],
            "sponsor": rnd.choice(SPONSORS),
            "faculty": rnd.choice(FACULTY_VARIANTS[rnd.choice(FACULTIES)]),
            "amount_cad": f"{rnd.randint(5, 900) * 1000:,}" if rnd.random() < 0.3 else str(rnd.randint(5, 900) * 1000),
            "start_date": start.isoformat() if rnd.random() < 0.7 else start.strftime("%d/%m/%Y"),
            "end_date": end.isoformat(),
            "status": rnd.choice(STATUS_VARIANTS[status]),
        })

    chosen = rnd.sample(range(n_awards), sum(PLANTED[k] for k in
                        ["missing_pi", "unknown_pi", "end_before_start", "bad_amount", "negative_amount", "missing_title"]))
    it = iter(chosen)
    for _ in range(PLANTED["missing_pi"]):
        awards[next(it)]["pi_person_id"] = ""
    for k in range(PLANTED["unknown_pi"]):
        awards[next(it)]["pi_person_id"] = f"P9{k:03d}"
    for _ in range(PLANTED["end_before_start"]):
        a = awards[next(it)]
        a["start_date"], a["end_date"] = "2024-06-01", "2023-06-01"
    for _ in range(PLANTED["bad_amount"]):
        awards[next(it)]["amount_cad"] = rnd.choice(["TBD", "n/a", "", "see file"])
    for _ in range(PLANTED["negative_amount"]):
        awards[next(it)]["amount_cad"] = "-25000"
    for _ in range(PLANTED["missing_title"]):
        awards[next(it)]["title"] = "  "

    clean_rows = [a for idx, a in enumerate(awards) if idx not in set(chosen)]
    for src in rnd.sample(clean_rows, PLANTED["exact_duplicate"]):
        awards.append(dict(src))
    for k, src in enumerate(rnd.sample(clean_rows, PLANTED["near_duplicate"])):
        d = dict(src)
        d["award_id"] = f"A{n_awards + k + 1:05d}"
        d["title"] = "  " + d["title"].upper() + " "
        awards.append(d)
    rnd.shuffle(awards)
    return pd.DataFrame(people), pd.DataFrame(awards)


def write(folder: str = "data", **kw) -> None:
    people, awards = generate(**kw)
    people.to_csv(f"{folder}/legacy_people.csv", index=False)
    awards.to_csv(f"{folder}/legacy_awards.csv", index=False)


if __name__ == "__main__":
    write()
