# Nursing Facility Citation Risk

**Question:** Can the staffing data that nursing facilities already report to CMS help predict which ones will be cited for resident harm at their next standard survey?

**Answer:** Not on its own. In this test, my model did no better than picking facilities at random.

This is a simplified version of my capstone for the MS in Computer Information Systems and Business Analytics at West Texas A&M University (2026). It uses public data for Tennessee.

## Why I asked

A regional clinical director can visit only a few facilities a month and has to decide where to go first. I have worked in skilled nursing and acute care as a rehab tech and occupational therapy assistant, and I wanted to know if data that already exists could help with that decision.

## How it works

| Step | File | What it does |
|---|---|---|
| 1 | `step1_clean_data.py` | Turns 999,798 daily staffing rows into one row per facility per quarter |
| 2 | `step2_build_database.py` and `sql/survey_table.sql` | Loads SQLite and matches each survey to the newest staffing report available before it |
| 3 | `step3_test_model.py` | Learns from surveys before 2025 and tests on surveys from 2025 on |
| 4 | `app.py` | A Streamlit app to look up a facility's staffing and survey history, and see how the model did |

The model uses four measures: nurse hours per resident per day, RN hours per resident per day, weekend nurse hours per resident per day, and the share of hours worked by contract staff.

"Harm" means a citation at severity G or above on the CMS scale.

## Results

| | |
|---|---|
| Surveys used to train | 575 |
| Surveys used to test | 323 |
| Test surveys with a harm citation | 25 (7.7%) |
| Harm surveys in the model's top 12 | 1 |
| Average found by 12 random picks | 0.9 |
| AUC (0.5 is a coin flip) | 0.54 |

About 64% of random tries did as well as the model or better. My full capstone used more measures, a second type of model, and other test years, and it reached the same conclusion.

## What limits the answer

- Harm citations are rare. That is good for residents, but it leaves few examples to learn from.
- Facilities with sicker residents need more staff, and these measures do not adjust for that.
- The survey files cover only facilities that are open today.
- This is one state and one test period.

Next, I would add more states, resident need, staff turnover, and complaint surveys.

## Run it

The cleaned data is included, so you can start at step 2.

```
pip install -r requirements.txt
python step2_build_database.py
python step3_test_model.py
streamlit run app.py
```

To run the tests, use `pytest`.

Step 1 needs the raw CMS files, which are too large to include. It expects Tennessee staffing files in `data/raw/staffing/` and the inspection, citation, and provider files in `data/raw/`.

## Using this responsibly

The model does not work well enough to judge any facility, so this project does not publish a ranked list. The app shows only public facts about each facility, not a risk score.

## How AI was used

Claude (Anthropic) wrote most of the code under my direction, for both the original capstone and this simplified version. I chose the question, the measures, and the harm definition, and I chose to report the negative result.

## Data

Centers for Medicare & Medicaid Services, public domain: Payroll-Based Journal Daily Nurse Staffing (2017 Q3 to 2026 Q2), Inspection Dates, Health Deficiencies, and Provider Information (October 2026 release).

Sarah Racine · [LinkedIn](https://www.linkedin.com/in/sarahracine-data) · [GitHub](https://github.com/smwhite24)
