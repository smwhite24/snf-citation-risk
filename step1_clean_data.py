"""Step 1: Turn the raw CMS files into four small, clean files.

Input:  data/raw/    (large files downloaded from CMS, not on GitHub)
Output: data/clean/  (staffing, surveys, citations, and facilities)
"""

from pathlib import Path

import pandas as pd

ID = "CMS Certification Number (CCN)"

# Staffing hours are reported by job type.
RN_JOBS = ["Hrs_RNDON", "Hrs_RNadmin", "Hrs_RN"]
OTHER_NURSE_JOBS = ["Hrs_LPNadmin", "Hrs_LPN", "Hrs_CNA", "Hrs_NAtrn", "Hrs_MedAide"]
ALL_NURSE_JOBS = RN_JOBS + OTHER_NURSE_JOBS

# Columns ending in _ctr hold the hours worked by contract (agency) staff.
CONTRACT_JOBS = [job + "_ctr" for job in ALL_NURSE_JOBS]


def clean_staffing(daily):
    """Add up daily staffing so there is one row per facility per quarter."""
    # A day with no residents cannot have "hours per resident".
    daily = daily[daily["MDScensus"] > 0].copy()

    daily["rn_hours"] = daily[RN_JOBS].sum(axis=1)
    daily["nurse_hours"] = daily[ALL_NURSE_JOBS].sum(axis=1)
    daily["contract_hours"] = daily[CONTRACT_JOBS].sum(axis=1)
    daily["resident_days"] = daily["MDScensus"]

    # Keep separate totals for weekends. Saturday is 5 and Sunday is 6.
    dates = pd.to_datetime(daily["WorkDate"].astype(str), format="%Y%m%d")
    is_weekend = dates.dt.day_of_week >= 5
    daily["weekend_nurse_hours"] = daily["nurse_hours"].where(is_weekend, 0)
    daily["weekend_resident_days"] = daily["resident_days"].where(is_weekend, 0)

    totals = ["resident_days", "nurse_hours", "rn_hours", "contract_hours",
              "weekend_nurse_hours", "weekend_resident_days"]
    quarterly = daily.groupby(["PROVNUM", "CY_Qtr"], as_index=False)[totals].sum()
    quarterly = quarterly.rename(columns={"PROVNUM": "facility_id", "CY_Qtr": "quarter"})
    return quarterly.round(2)


def clean_surveys(raw):
    """Keep only standard health surveys."""
    surveys = raw[raw["Type of Survey"] == "Health Standard"]
    surveys = surveys.rename(columns={ID: "facility_id", "Survey Date": "survey_date"})
    return surveys[["facility_id", "survey_date"]].drop_duplicates()


def clean_citations(raw):
    """Keep only citations that came from a standard survey."""
    citations = raw[raw["Standard Deficiency"] == "Y"]
    citations = citations.rename(columns={ID: "facility_id",
                                          "Survey Date": "survey_date",
                                          "Scope Severity Code": "severity"})
    return citations[["facility_id", "survey_date", "severity"]]


def clean_facilities(raw):
    """Keep each facility's ID, name, and city for the app."""
    facilities = raw.rename(columns={ID: "facility_id", "Provider Name": "name",
                                     "City/Town": "city"})
    return facilities[["facility_id", "name", "city"]]


def main():
    raw = Path("data/raw")
    clean = Path("data/clean")

    # Read facility IDs as text so that leading zeros are not lost.
    staffing_files = sorted((raw / "staffing").glob("*.csv"))
    daily = pd.concat([pd.read_csv(f, dtype={"PROVNUM": str}) for f in staffing_files])
    surveys = pd.read_csv(raw / "NH_SurveyDates_TN.csv", dtype=str)
    citations = pd.read_csv(raw / "NH_HealthCitations_TN.csv", dtype=str)
    facilities = pd.read_csv(raw / "NH_ProviderInfo_TN.csv", dtype=str)

    clean_staffing(daily).to_csv(clean / "staffing.csv", index=False)
    clean_surveys(surveys).to_csv(clean / "surveys.csv", index=False)
    clean_citations(citations).to_csv(clean / "citations.csv", index=False)
    clean_facilities(facilities).to_csv(clean / "facilities.csv", index=False)
    print(f"Read {len(staffing_files)} staffing files with {len(daily):,} daily rows.")
    print("Saved four clean files in data/clean.")


if __name__ == "__main__":
    main()
