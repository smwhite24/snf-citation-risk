"""A small app for exploring the project.

Run steps 2 and 3 first, then:  streamlit run app.py
"""

import sqlite3

import pandas as pd
import streamlit as st


@st.cache_data  # Load the data once instead of on every click.
def load_data():
    facilities = pd.read_csv("data/clean/facilities.csv", dtype=str)
    staffing = pd.read_csv("data/clean/staffing.csv", dtype={"facility_id": str})
    staffing["nurse_hours_per_resident"] = staffing["nurse_hours"] / staffing["resident_days"]

    connection = sqlite3.connect("data/project.db")
    surveys = pd.read_sql("SELECT * FROM survey_table", connection)
    connection.close()

    results = pd.read_csv("data/results.csv", index_col="Result")["Value"]
    return facilities, staffing, surveys, results


facilities, staffing, surveys, results = load_data()

st.title("Nursing facility staffing and citations")
st.write("Public CMS data for Tennessee. Look up a facility, then see whether staffing "
         "could predict which surveys would find resident harm.")

# Part 1: look up one facility
st.header("Look up a facility")
facilities["label"] = facilities["name"] + " (" + facilities["city"] + ")"
facilities = facilities.sort_values("label")
names = dict(zip(facilities["facility_id"], facilities["label"]))
chosen = st.selectbox("Facility", list(names), format_func=names.get)

one_facility = staffing[staffing["facility_id"] == chosen].set_index("quarter")
hours = one_facility["nurse_hours_per_resident"]
state_median = staffing.groupby("quarter")["nurse_hours_per_resident"].median()

latest = hours.index.max()
difference = hours[latest] - state_median[latest]
st.metric(f"Nurse hours per resident per day, {latest}", f"{hours[latest]:.2f}",
          f"{difference:+.2f} compared with the Tennessee median")
st.line_chart(pd.DataFrame({"This facility": hours, "Tennessee median": state_median}),
              y_label="Hours per resident per day")

st.subheader("Standard surveys on file")
history = surveys[surveys["facility_id"] == chosen].sort_values("survey_date", ascending=False)
st.dataframe(pd.DataFrame({
    "Survey date": history["survey_date"],
    "Harm citation": history["harm_cited"].map({0: "No", 1: "Yes"}),
    "Nurse hours per resident before the survey": history["nurse_hours_per_resident"].round(2),
}), hide_index=True)

# Part 2: show how the model did
st.header("Could staffing predict harm?")
st.write("Not on its own. The model did no better than picking surveys at random.")
left, right = st.columns(2)
left.metric("Harm surveys in the model's top 12", int(results["Harm surveys in the model's top 12"]))
right.metric("Average found by 12 random picks", results["Average found by 12 random picks"])
st.info("This app does not rank facilities by risk, because the model is not accurate "
        "enough to judge any of them.")
