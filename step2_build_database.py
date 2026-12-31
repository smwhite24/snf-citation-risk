"""Step 2: Load the clean files into SQLite and build one table for the model.

Input:  data/clean/
Output: data/project.db
"""

import sqlite3
from pathlib import Path

import pandas as pd

DAYS_TO_REPORT = 45  # CMS gives facilities 45 days after a quarter ends


def add_report_deadline(staffing):
    """Work out the date each quarter's staffing report was due."""
    quarter_end = pd.PeriodIndex(staffing["quarter"], freq="Q").end_time.normalize()
    deadline = quarter_end + pd.Timedelta(days=DAYS_TO_REPORT)
    staffing["report_deadline"] = deadline.strftime("%Y-%m-%d")
    return staffing


def build_survey_table(connection, staffing, surveys, citations):
    """Load three tables, run the SQL file, and return the finished table."""
    add_report_deadline(staffing).to_sql("staffing", connection, if_exists="replace", index=False)
    surveys.to_sql("surveys", connection, if_exists="replace", index=False)
    citations.to_sql("citations", connection, if_exists="replace", index=False)

    connection.executescript(Path("sql/survey_table.sql").read_text())
    table = pd.read_sql("SELECT * FROM survey_table", connection)

    # Safety check: stop if any survey used staffing reported after it happened.
    used_later_data = table["report_deadline"] >= table["survey_date"]
    if used_later_data.any():
        raise ValueError("Some surveys are using staffing data from the future.")
    return table


def main():
    clean = Path("data/clean")
    staffing = pd.read_csv(clean / "staffing.csv", dtype={"facility_id": str})
    surveys = pd.read_csv(clean / "surveys.csv", dtype=str)
    citations = pd.read_csv(clean / "citations.csv", dtype=str)

    connection = sqlite3.connect("data/project.db")
    table = build_survey_table(connection, staffing, surveys, citations)
    connection.close()

    print(f"Surveys on file: {len(surveys)}")
    print(f"Surveys with staffing data: {len(table)}")
    print(f"Surveys with a harm citation: {table['harm_cited'].sum()}")


if __name__ == "__main__":
    main()
