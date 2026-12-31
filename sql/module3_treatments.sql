-- =====================================================================
-- MODULE 3  Treatment and diagnosis analysis - what do we treat, and how well?
-- =====================================================================
USE hospital_analytics;

-- Q3.1 Top 10 reasons for admission
SELECT diagnosis, dept_name, COUNT(*) AS admissions,
       ROUND(AVG(stay_days), 1)     AS avg_stay_days,
       ROUND(AVG(total_amount))     AS avg_bill
FROM vw_ipd
GROUP BY diagnosis, dept_name
ORDER BY admissions DESC
LIMIT 10;

-- Q3.2 Seasonal illnesses: admissions in each calendar month (two years added together)
SELECT diagnosis,
       SUM(MONTH(admit_date) = 1) AS jan, SUM(MONTH(admit_date) = 2) AS feb, SUM(MONTH(admit_date) = 3) AS mar,
       SUM(MONTH(admit_date) = 4) AS apr, SUM(MONTH(admit_date) = 5) AS may, SUM(MONTH(admit_date) = 6) AS jun,
       SUM(MONTH(admit_date) = 7) AS jul, SUM(MONTH(admit_date) = 8) AS aug, SUM(MONTH(admit_date) = 9) AS sep,
       SUM(MONTH(admit_date) = 10) AS oct, SUM(MONTH(admit_date) = 11) AS nov, SUM(MONTH(admit_date) = 12) AS dece,
       COUNT(*) AS total
FROM admissions
WHERE diagnosis IN ('Dengue Fever', 'Typhoid', 'Viral Fever', 'Pneumonia', 'COPD / Asthma', 'Bronchiolitis (Child)', 'Kidney Stones')
GROUP BY diagnosis
ORDER BY total DESC;

-- Q3.3 Treatment types: how many and how much money
SELECT category, COUNT(*) AS treatments, SUM(cost) AS total_cost, ROUND(AVG(cost)) AS avg_cost,
       ROUND(100 * SUM(cost) / SUM(SUM(cost)) OVER (), 1) AS cost_share_pct
FROM treatments
GROUP BY category
ORDER BY total_cost DESC;

-- Q3.4 Top 10 treatments by total cost
SELECT treatment_name, category, COUNT(*) AS times_done, ROUND(AVG(cost)) AS avg_cost, SUM(cost) AS total_cost
FROM treatments
GROUP BY treatment_name, category
ORDER BY total_cost DESC
LIMIT 10;

-- Q3.5 Results of treatment for each diagnosis (finished stays only)
SELECT diagnosis, COUNT(*) AS discharges,
       ROUND(100 * AVG(outcome IN ('Recovered', 'Improved')), 1) AS recovered_or_improved_pct,
       ROUND(100 * AVG(outcome = 'Referred'), 1)                 AS referred_pct,
       ROUND(100 * AVG(outcome = 'Deceased'), 2)                 AS death_pct
FROM admissions
WHERE discharge_date IS NOT NULL
GROUP BY diagnosis
ORDER BY death_pct DESC;

-- Q3.6 Most common diagnosis in each department
SELECT dept_name, diagnosis, admissions
FROM (
    SELECT dept_name, diagnosis, COUNT(*) AS admissions,
           ROW_NUMBER() OVER (PARTITION BY dept_name ORDER BY COUNT(*) DESC) AS position_no
    FROM vw_ipd
    GROUP BY dept_name, diagnosis
) r
WHERE position_no = 1
ORDER BY admissions DESC;
