"""The data quality rules. Each rule has an ID so the requirements, the issue log and the tests can refer to it."""

RULES = {
    "DQ-01": ("Faculty name written differently from the standard list", "Auto-fixed"),
    "DQ-02": ("Status code written differently from the standard list", "Auto-fixed"),
    "DQ-03": ("Date not in YYYY-MM-DD format", "Auto-fixed"),
    "DQ-04": ("Amount stored as text with commas", "Auto-fixed"),
    "DQ-05": ("Amount missing or not a number", "Needs review"),
    "DQ-06": ("Amount is negative", "Needs review"),
    "DQ-07": ("End date is before start date", "Needs review"),
    "DQ-08": ("Title is missing", "Needs review"),
    "DQ-09": ("Principal investigator (PI) is missing", "Needs review"),
    "DQ-10": ("PI is not in the people list", "Needs review"),
    "DQ-11": ("Exact duplicate award record", "Removed duplicate"),
    "DQ-12": ("Possible duplicate award (same title, PI, start date and amount, different ID)", "Needs review"),
    "DQ-13": ("Email address is not valid", "Needs review"),
    "DQ-14": ("Same person entered twice (same email)", "Merged"),
}

FACULTY_MAP = {
    "science": "Science", "fac. of science": "Science",
    "engineering": "Engineering", "faculty of engineering": "Engineering", "eng.": "Engineering",
    "business": "Business", "odette / business": "Business",
    "arts, humanities and social sciences": "Arts, Humanities and Social Sciences", "fahss": "Arts, Humanities and Social Sciences",
    "arts & humanities": "Arts, Humanities and Social Sciences",
    "human kinetics": "Human Kinetics", "hk": "Human Kinetics",
    "nursing": "Nursing", "fac. of nursing": "Nursing",
}
STATUS_MAP = {"active": "Active", "act": "Active", "closed": "Closed", "clsd": "Closed", "pending": "Pending", "pend": "Pending"}

BLOCKING = {"DQ-05", "DQ-06", "DQ-07", "DQ-08", "DQ-09", "DQ-10", "DQ-12"}  # award is held for review, not migrated
