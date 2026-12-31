-- =====================================================================
-- MODULE 1  Patient data analysis - who are our patients?
-- =====================================================================
USE hospital_analytics;

-- Q1.1 Patient summary
SELECT COUNT(*)                                          AS patients,
       ROUND(AVG(age), 1)                                AS average_age,
       ROUND(100 * AVG(gender = 'Female'), 1)            AS female_pct,
       ROUND(100 * AVG(chronic_conditions > 0), 1)       AS with_chronic_condition_pct,
       SUM(registration_date >= '2024-12-01')            AS new_in_last_2_years
FROM patients;

-- Q1.2 Patients by age group and gender
SELECT CASE WHEN age < 15 THEN '00-14' WHEN age < 30 THEN '15-29' WHEN age < 45 THEN '30-44'
            WHEN age < 60 THEN '45-59' WHEN age < 75 THEN '60-74' ELSE '75+' END AS age_group,
       SUM(gender = 'Female') AS female,
       SUM(gender = 'Male')   AS male,
       COUNT(*)               AS total
FROM patients
GROUP BY age_group
ORDER BY age_group;

-- Q1.3 Patients by city
SELECT city, COUNT(*) AS patients,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM patients
GROUP BY city
ORDER BY patients DESC;

-- Q1.4 Patients by insurance type
SELECT insurance_type, COUNT(*) AS patients,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
       ROUND(AVG(age), 1) AS average_age
FROM patients
GROUP BY insurance_type
ORDER BY patients DESC;

-- Q1.5 New patients registered each month
SELECT DATE_FORMAT(registration_date, '%Y-%m') AS month_key, COUNT(*) AS new_patients
FROM patients
WHERE registration_date >= '2024-12-01'
GROUP BY month_key
ORDER BY month_key;

-- Q1.6 Do patients with more chronic conditions use the hospital more?
SELECT p.chronic_conditions, COUNT(*) AS patients,
       ROUND(AVG(COALESCE(o.visits, 0)), 2) AS opd_visits_per_patient,
       ROUND(AVG(COALESCE(i.stays, 0)), 2)  AS admissions_per_patient
FROM patients p
LEFT JOIN (SELECT patient_id, COUNT(*) AS visits FROM appointments WHERE status = 'Completed' GROUP BY patient_id) o
       ON o.patient_id = p.patient_id
LEFT JOIN (SELECT patient_id, COUNT(*) AS stays FROM admissions GROUP BY patient_id) i
       ON i.patient_id = p.patient_id
GROUP BY p.chronic_conditions
ORDER BY p.chronic_conditions;
