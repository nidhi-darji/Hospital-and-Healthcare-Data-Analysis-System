-- =====================================================================
-- MODULE 4  Hospital operations - beds, length of stay, readmissions, doctors
-- =====================================================================
USE hospital_analytics;

-- Q4.1 Department scorecard
SELECT i.dept_name, COUNT(*) AS admissions,
       ROUND(100 * AVG(i.admission_type = 'Emergency'), 1) AS emergency_pct,
       ROUND(AVG(i.stay_days), 2)                          AS avg_stay_days,
       ROUND(100 * SUM(i.outcome = 'Deceased') / SUM(i.discharge_date IS NOT NULL), 2) AS death_pct,
       MAX(r.readmission_pct)                              AS readmission_30d_pct
FROM vw_ipd i
JOIN (SELECT dept_name, ROUND(100 * AVG(readmitted_30d), 1) AS readmission_pct
      FROM vw_readmission GROUP BY dept_name) r ON r.dept_name = i.dept_name
GROUP BY i.dept_name
ORDER BY admissions DESC;

-- Q4.2 Bed occupancy by department, and days above the 85% safety line
SELECT dept_name, MAX(beds) AS beds,
       ROUND(100 * SUM(beds_used) / SUM(beds), 1)            AS occupancy_pct,
       ROUND(100 * AVG(beds_used / beds > 0.85), 1)          AS days_above_85_pct,
       SUM(beds_used = beds)                                 AS days_completely_full
FROM vw_bed_daily
GROUP BY dept_name
ORDER BY occupancy_pct DESC;

-- Q4.3 Bed occupancy by month (whole hospital)
SELECT month_key, ROUND(100 * SUM(beds_used) / SUM(beds), 1) AS occupancy_pct
FROM vw_bed_daily
GROUP BY month_key
ORDER BY month_key;

-- Q4.4 30-day readmission by number of chronic conditions
SELECT chronic_conditions, COUNT(*) AS discharges, SUM(readmitted_30d) AS came_back,
       ROUND(100 * AVG(readmitted_30d), 1) AS readmission_pct
FROM vw_readmission
GROUP BY chronic_conditions
ORDER BY chronic_conditions;

-- Q4.5 Diagnoses with the highest 30-day readmission
SELECT diagnosis, COUNT(*) AS discharges, ROUND(100 * AVG(readmitted_30d), 1) AS readmission_pct
FROM vw_readmission
GROUP BY diagnosis
ORDER BY readmission_pct DESC
LIMIT 10;

-- Q4.6 Doctor performance, ranked inside each department by OPD visits
SELECT dept_name, doctor_name, completed_visits, avg_wait_minutes, avg_rating,
       RANK() OVER (PARTITION BY dept_name ORDER BY completed_visits DESC) AS rank_in_dept
FROM (
    SELECT dept_name, doctor_name, COUNT(*) AS completed_visits,
           ROUND(AVG(wait_minutes), 1) AS avg_wait_minutes, ROUND(AVG(rating), 2) AS avg_rating
    FROM vw_opd
    WHERE status = 'Completed'
    GROUP BY dept_name, doctor_name
) d
ORDER BY dept_name, rank_in_dept;

-- Q4.7 Patients still in hospital on 30 Nov 2026
SELECT dept_name, COUNT(*) AS patients_in_hospital, MAX(DATEDIFF('2026-11-30', admit_date)) AS longest_stay_so_far_days
FROM vw_ipd
WHERE discharge_date IS NULL
GROUP BY dept_name
ORDER BY patients_in_hospital DESC;
