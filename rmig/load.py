"""Loads the cleaned records into the new system's database. The target tables enforce the rules too
(primary keys, foreign keys, NOT NULL and CHECK constraints), so bad data cannot slip in later.
Works with SQLite (default) or PostgreSQL (set DATABASE_URL)."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine, text

DDL = [
    "DROP TABLE IF EXISTS award",
    "DROP TABLE IF EXISTS person",
    """CREATE TABLE person (
         person_id   VARCHAR(10) PRIMARY KEY,
         first_name  VARCHAR(80) NOT NULL,
         last_name   VARCHAR(80) NOT NULL,
         email       VARCHAR(200) NOT NULL UNIQUE,
         email_valid BOOLEAN NOT NULL,
         faculty     VARCHAR(80) NOT NULL)""",
    """CREATE TABLE award (
         award_id     VARCHAR(10) PRIMARY KEY,
         title        VARCHAR(300) NOT NULL CHECK (length(title) > 0),
         pi_person_id VARCHAR(10) NOT NULL REFERENCES person(person_id),
         sponsor      VARCHAR(80) NOT NULL,
         faculty      VARCHAR(80) NOT NULL,
         amount_cad   NUMERIC(12, 2) NOT NULL CHECK (amount_cad >= 0),
         start_date   DATE NOT NULL,
         end_date     DATE NOT NULL,
         status       VARCHAR(10) NOT NULL CHECK (status IN ('Active', 'Closed', 'Pending')),
         CHECK (end_date >= start_date))""",
]


def load(people: pd.DataFrame, awards: pd.DataFrame, url: str = "sqlite:///output/research_admin.db"):
    engine = create_engine(url)
    with engine.begin() as con:  # one transaction: all or nothing
        if con.dialect.name == "sqlite":
            con.execute(text("PRAGMA foreign_keys = ON"))
        for stmt in DDL:
            con.execute(text(stmt))
        cols = ["person_id", "first_name", "last_name", "email", "email_valid", "faculty"]
        con.execute(text(f"INSERT INTO person ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)})"),
                    people[cols].to_dict("records"))
        cols = ["award_id", "title", "pi_person_id", "sponsor", "faculty", "amount_cad", "start_date", "end_date", "status"]
        rows = awards[cols].to_dict("records")
        con.execute(text(f"INSERT INTO award ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)})"), rows)
    return engine
