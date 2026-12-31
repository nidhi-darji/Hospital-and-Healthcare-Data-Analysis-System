-- =====================================================================
-- MODULE 5  Billing and insurance - where the money comes from
-- Revenue = OPD consultation fees + hospital bills (counted on the day of discharge)
-- =====================================================================
USE hospital_analytics;

-- Q5.1 Revenue by month
SELECT month_key, SUM(opd) AS opd_revenue, SUM(ipd) AS ipd_revenue, SUM(opd + ipd) AS total_revenue
FROM (
    SELECT DATE_FORMAT(appointment_date, '%Y-%m') AS month_key, fee_paid AS opd, 0 AS ipd FROM appointments
    UNION ALL
    SELECT DATE_FORMAT(bill_date, '%Y-%m'), 0, total_amount FROM bills
) x
GROUP BY month_key
ORDER BY month_key;

-- Q5.2 Year 2 compared with Year 1
SELECT c.data_year, SUM(x.opd) AS opd_revenue, SUM(x.ipd) AS ipd_revenue, SUM(x.opd + x.ipd) AS total_revenue
FROM (
    SELECT appointment_date AS d, fee_paid AS opd, 0 AS ipd FROM appointments
    UNION ALL
    SELECT bill_date, 0, total_amount FROM bills
) x
JOIN calendar c ON c.day_date = x.d
GROUP BY c.data_year
ORDER BY c.data_year;

-- Q5.3 Hospital-bill revenue by department
SELECT dept_name, COUNT(total_amount) AS bills, SUM(total_amount) AS ipd_revenue,
       ROUND(AVG(total_amount)) AS avg_bill,
       ROUND(100 * SUM(total_amount) / SUM(SUM(total_amount)) OVER (), 1) AS share_pct
FROM vw_ipd
GROUP BY dept_name
ORDER BY ipd_revenue DESC;

-- Q5.4 Insurance claims: approved, rejected, pending
-- Rejection rate = rejected / (approved + rejected), so pending claims are not counted
SELECT insurance_type,
       SUM(claim_status = 'Approved') AS approved, SUM(claim_status = 'Rejected') AS rejected,
       SUM(claim_status = 'Pending')  AS pending,
       ROUND(100 * SUM(claim_status = 'Rejected') / SUM(claim_status IN ('Approved', 'Rejected')), 1) AS rejection_pct,
       SUM(insurance_paid) AS insurance_paid, SUM(claim_pending) AS money_pending
FROM vw_ipd
WHERE claim_status <> 'No Claim'
GROUP BY insurance_type
ORDER BY rejection_pct DESC;

-- Q5.5 Who pays the hospital bill?
SELECT insurance_type, SUM(total_amount) AS billed,
       ROUND(100 * SUM(insurance_paid) / SUM(total_amount), 1) AS paid_by_insurance_pct,
       ROUND(100 * SUM(claim_pending) / SUM(total_amount), 1)  AS pending_pct,
       ROUND(100 * SUM(patient_paid) / SUM(total_amount), 1)   AS paid_by_patient_pct
FROM vw_ipd
WHERE total_amount IS NOT NULL
GROUP BY insurance_type
ORDER BY billed DESC;

-- Q5.6 Most expensive diagnoses (average bill)
SELECT diagnosis, COUNT(*) AS bills, ROUND(AVG(total_amount)) AS avg_bill, MAX(total_amount) AS highest_bill
FROM vw_ipd
WHERE total_amount IS NOT NULL
GROUP BY diagnosis
ORDER BY avg_bill DESC
LIMIT 10;
