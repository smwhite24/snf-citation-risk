"""Small tests using made-up facilities, so the right answers are easy to check by hand."""

import sqlite3

import pandas as pd

from step1_clean_data import ALL_NURSE_JOBS, CONTRACT_JOBS, clean_staffing
from step2_build_database import add_report_deadline, build_survey_table
from step3_test_model import harm_in_top, split_by_date


def make_staffing(quarters, hours):
    """One made-up facility with 100 resident days in each quarter."""
    return pd.DataFrame({
        "facility_id": "012345", "quarter": quarters, "resident_days": 100,
        "nurse_hours": hours, "rn_hours": 50, "contract_hours": 30,
        "weekend_nurse_hours": 60, "weekend_resident_days": 20})


def build(survey_date, severity):
    staffing = make_staffing(["2024Q1", "2024Q2"], [300, 400])
    surveys = pd.DataFrame({"facility_id": ["012345"], "survey_date": [survey_date]})
    citations = surveys.assign(severity=severity)
    return build_survey_table(sqlite3.connect(":memory:"), staffing, surveys, citations).iloc[0]


def test_daily_staffing_adds_up_and_skips_days_with_no_residents():
    daily = pd.DataFrame({"PROVNUM": "012345", "CY_Qtr": "2024Q1",
                          "WorkDate": [20240105, 20240106, 20240107],  # Fri, Sat, Sun
                          "MDScensus": [10, 10, 0]})
    for job in ALL_NURSE_JOBS + CONTRACT_JOBS:
        daily[job] = 1
    row = clean_staffing(daily).iloc[0]
    assert row["resident_days"] == 20
    assert row["nurse_hours"] == 16         # 8 job types x 2 days
    assert row["weekend_nurse_hours"] == 8  # Saturday only


def test_report_deadline_is_45_days_after_the_quarter_ends():
    staffing = add_report_deadline(make_staffing(["2024Q1"], [300]))
    assert staffing["report_deadline"][0] == "2024-05-15"


def test_survey_uses_only_staffing_already_reported():
    # The second quarter's report was not due until August 14, 2024.
    row = build("2024-08-01", "D")
    assert row["quarter"] == "2024Q1"
    assert row["nurse_hours_per_resident"] == 3.0


def test_harm_starts_at_severity_g():
    assert build("2024-09-01", "F")["harm_cited"] == 0
    assert build("2024-09-01", "G")["harm_cited"] == 1


def test_facility_id_keeps_its_leading_zero():
    assert build("2024-09-01", "D")["facility_id"] == "012345"


def test_model_never_trains_on_test_dates():
    table = pd.DataFrame({"survey_date": ["2024-12-31", "2025-01-01"]})
    train, test = split_by_date(table)
    assert len(train) == 1 and len(test) == 1
    assert train["survey_date"].max() < test["survey_date"].min()


def test_harm_in_top_counts_the_highest_scores():
    test = pd.DataFrame({"risk_score": range(20), "harm_cited": [1] * 8 + [0] * 11 + [1]})
    assert harm_in_top(test) == 1
