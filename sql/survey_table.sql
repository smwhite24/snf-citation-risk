-- Builds one table with one row per survey:
-- the facility's staffing BEFORE the survey, and whether harm was cited.

DROP TABLE IF EXISTS survey_table;

CREATE TABLE survey_table AS

-- 1. Which surveys had a citation for actual harm?
--    CMS severity letters run from A (minor) to L (most serious).
--    G and above means a resident was harmed or in immediate danger.
WITH harm AS (
    SELECT DISTINCT facility_id, survey_date
    FROM citations
    WHERE severity >= 'G'
),

-- 2. For each survey, which staffing report was the newest one available?
--    Facilities have 45 days after a quarter ends to report their staffing,
--    so a report only counts if that deadline came before the survey.
latest AS (
    SELECT surveys.facility_id,
           surveys.survey_date,
           MAX(staffing.quarter) AS quarter
    FROM surveys
    JOIN staffing
      ON staffing.facility_id = surveys.facility_id
     AND staffing.report_deadline < surveys.survey_date
    GROUP BY surveys.facility_id, surveys.survey_date
)

-- 3. Put it together and calculate the four staffing measures.
SELECT latest.facility_id,
       latest.survey_date,
       latest.quarter,
       staffing.report_deadline,

       staffing.nurse_hours / staffing.resident_days AS nurse_hours_per_resident,
       staffing.rn_hours / staffing.resident_days    AS rn_hours_per_resident,
       staffing.weekend_nurse_hours / staffing.weekend_resident_days
                                                     AS weekend_hours_per_resident,
       staffing.contract_hours / staffing.nurse_hours AS contract_share,

       CASE WHEN harm.facility_id IS NULL THEN 0 ELSE 1 END AS harm_cited

FROM latest
JOIN staffing
  ON staffing.facility_id = latest.facility_id
 AND staffing.quarter = latest.quarter
LEFT JOIN harm
  ON harm.facility_id = latest.facility_id
 AND harm.survey_date = latest.survey_date;
