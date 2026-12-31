-- =====================================================================
-- 03  Views and daily bed table, used by all the module files
-- =====================================================================
USE hospital_analytics;

-- OPD visits with department and patient details
CREATE OR REPLACE VIEW vw_opd AS
SELECT a.*,
       DATEDIFF(a.appointment_date, a.booked_date)  AS lead_days,
       DATE_FORMAT(a.appointment_date, '%Y-%m')     AS month_key,
       d.dept_id, d.dept_name, dr.doctor_name,
       p.age, p.gender, p.insurance_type, p.chronic_conditions
FROM appointments a
JOIN doctors dr    ON dr.doctor_id = a.doctor_id
JOIN departments d ON d.dept_id    = dr.dept_id
JOIN patients p    ON p.patient_id = a.patient_id;

-- Hospital stays with department, patient and bill details
CREATE OR REPLACE VIEW vw_ipd AS
SELECT ad.*,
       DATEDIFF(ad.discharge_date, ad.admit_date)   AS stay_days,
       d.dept_id, d.dept_name, dr.doctor_name,
       p.age, p.gender, p.insurance_type, p.chronic_conditions,
       b.total_amount, b.claim_status, b.insurance_paid, b.claim_pending, b.patient_paid
FROM admissions ad
JOIN doctors dr    ON dr.doctor_id = ad.doctor_id
JOIN departments d ON d.dept_id    = dr.dept_id
JOIN patients p    ON p.patient_id = ad.patient_id
LEFT JOIN bills b  ON b.admission_id = ad.admission_id;

-- 30-day readmission: did the same patient come back within 30 days of going home?
-- Left out: patients who died, and discharges after 31 Oct 2026 (30 days have not passed yet)
CREATE OR REPLACE VIEW vw_readmission AS
SELECT x.*, IF(DATEDIFF(x.next_admit, x.discharge_date) <= 30, 1, 0) AS readmitted_30d
FROM (
    SELECT i.admission_id, i.patient_id, i.dept_name, i.diagnosis, i.chronic_conditions, i.outcome,
           i.discharge_date,
           LEAD(i.admit_date) OVER (PARTITION BY i.patient_id ORDER BY i.admit_date) AS next_admit
    FROM vw_ipd i
) x
WHERE x.outcome <> 'Deceased' AND x.discharge_date <= '2026-10-31';

-- Beds in use every night, for every department.
-- A patient uses a bed from the admit day until the day before discharge.
-- This is saved as a table (not a view) so that the dashboard questions run fast.
DROP TABLE IF EXISTS bed_use;
CREATE TABLE bed_use (
    day_date   DATE    NOT NULL,
    dept_id    CHAR(3) NOT NULL,
    beds_used  INT     NOT NULL,
    PRIMARY KEY (day_date, dept_id)
);
INSERT INTO bed_use (day_date, dept_id, beds_used)
SELECT c.day_date, dr.dept_id, COUNT(*)
FROM admissions ad
JOIN doctors dr ON dr.doctor_id = ad.doctor_id
JOIN calendar c ON c.day_date BETWEEN ad.admit_date
                              AND COALESCE(DATE_SUB(ad.discharge_date, INTERVAL 1 DAY), '2026-11-30')
GROUP BY c.day_date, dr.dept_id;

CREATE OR REPLACE VIEW vw_bed_daily AS
SELECT c.day_date, c.month_key, c.data_year, d.dept_id, d.dept_name, d.beds,
       COALESCE(u.beds_used, 0) AS beds_used
FROM calendar c
CROSS JOIN departments d
LEFT JOIN bed_use u ON u.day_date = c.day_date AND u.dept_id = d.dept_id;
