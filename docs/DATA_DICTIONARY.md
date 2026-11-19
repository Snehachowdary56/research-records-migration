# Data dictionary (target system)

## person

| Column | Type | Rules |
|---|---|---|
| person_id | text, primary key | Unique; duplicates of the same person are merged into the first ID (DQ-14) |
| first_name, last_name | text | Required; first name stored in title case |
| email | text, unique | Lower case, trimmed; `email_valid` is false if the format is wrong (DQ-13) |
| faculty | text | One of the 6 standard faculty names (DQ-01) |

## award

| Column | Type | Rules |
|---|---|---|
| award_id | text, primary key | Unique |
| title | text | Required, not empty (DQ-08) |
| pi_person_id | text, foreign key to person | Required and must exist (DQ-09, DQ-10) |
| sponsor | text | Required |
| faculty | text | Standard list (DQ-01) |
| amount_cad | number (12,2) | Required, 0 or more (DQ-04, DQ-05, DQ-06) |
| start_date, end_date | date | YYYY-MM-DD (DQ-03); end on or after start (DQ-07) |
| status | text | Active, Closed or Pending (DQ-02) |

The database enforces these rules itself (primary and foreign keys, NOT NULL, UNIQUE and CHECK constraints),
so the new system cannot accept invalid records later.
