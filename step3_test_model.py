"""Step 3: Can staffing predict which surveys will find harm?

Learn from surveys before 2025, then test on surveys from 2025 onward.
Input:  data/project.db
Output: data/results.csv
"""

import sqlite3

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

MEASURES = ["nurse_hours_per_resident", "rn_hours_per_resident",
            "weekend_hours_per_resident", "contract_share"]
TEST_START = "2025-01-01"
TOP = 12  # about one quarter of visits, at four visits a month


def split_by_date(table):
    """Older surveys teach the model. Newer surveys test it."""
    train = table[table["survey_date"] < TEST_START]
    test = table[table["survey_date"] >= TEST_START].copy()
    return train, test


def score_surveys(train, test):
    """Train the model, then give every test survey a risk score."""
    # StandardScaler puts all four measures on the same scale.
    model = make_pipeline(StandardScaler(), LogisticRegression())
    model.fit(train[MEASURES], train["harm_cited"])
    test["risk_score"] = model.predict_proba(test[MEASURES])[:, 1]
    return test


def harm_in_top(test):
    """Count harm surveys among the highest risk scores."""
    top = test.sort_values("risk_score", ascending=False).head(TOP)
    return int(top["harm_cited"].sum())


def random_picks(test, tries=1000):
    """Pick surveys at random many times to see what luck alone finds."""
    return [int(test["harm_cited"].sample(TOP, random_state=i).sum()) for i in range(tries)]


def main():
    connection = sqlite3.connect("data/project.db")
    table = pd.read_sql("SELECT * FROM survey_table", connection)
    connection.close()

    train, test = split_by_date(table)
    test = score_surveys(train, test)

    found = harm_in_top(test)
    luck = random_picks(test)
    as_good = sum(n >= found for n in luck) / len(luck)

    results = pd.DataFrame([
        ("Surveys used to train", len(train)),
        ("Surveys used to test", len(test)),
        ("Test surveys with harm", int(test["harm_cited"].sum())),
        ("Test surveys with harm (%)", round(test["harm_cited"].mean() * 100, 1)),
        (f"Harm surveys in the model's top {TOP}", found),
        (f"Average found by {TOP} random picks", round(sum(luck) / len(luck), 1)),
        ("Random tries that did as well or better (%)", round(as_good * 100, 1)),
        ("AUC (0.5 is a coin flip, 1.0 is perfect)",
         round(roc_auc_score(test["harm_cited"], test["risk_score"]), 2)),
    ], columns=["Result", "Value"])
    results.to_csv("data/results.csv", index=False)
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
