-- =====================================================================
-- Hospital and Healthcare Data Analysis System
-- 01  Create the database and tables            (MySQL 8.0 or newer)
-- Run this file first. It deletes any old copy of the database.
-- =====================================================================
DROP DATABASE IF EXISTS hospital_analytics;
CREATE DATABASE hospital_analytics CHARACTER SET utf8mb4;
USE hospital_analytics;

CREATE TABLE departments (
    dept_id     CHAR(3)      PRIMARY KEY,
    dept_name   VARCHAR(40)  NOT NULL,
    floor_no    INT          NOT NULL,
    beds        INT          NOT NULL,
    room_rate   INT          NOT NULL              -- INR per day
);

CREATE TABLE doctors (
    doctor_id         CHAR(5)      PRIMARY KEY,
    doctor_name       VARCHAR(60)  NOT NULL,
    dept_id           CHAR(3)      NOT NULL,
    experience_years  INT          NOT NULL,
    consultation_fee  INT          NOT NULL,
    FOREIGN KEY (dept_id) REFERENCES departments (dept_id)
);

CREATE TABLE patients (
    patient_id          CHAR(6)      PRIMARY KEY,  -- no names: patient identity is kept private
    gender              VARCHAR(10)  NOT NULL,
    age                 INT          NOT NULL,
    blood_group         VARCHAR(10)  NOT NULL,
    city                VARCHAR(30)  NOT NULL,
    insurance_type      VARCHAR(30)  NOT NULL,
    chronic_conditions  INT          NOT NULL,     -- how many long-term conditions
    registration_date   DATE         NOT NULL
);

CREATE TABLE appointments (                        -- OPD (outpatient) visits
    appointment_id    CHAR(7)      PRIMARY KEY,
    patient_id        CHAR(6)      NOT NULL,
    doctor_id         CHAR(5)      NOT NULL,
    booked_date       DATE         NOT NULL,
    appointment_date  DATE         NOT NULL,
    appointment_hour  INT          NOT NULL,       -- 9 to 18
    visit_type        VARCHAR(10)  NOT NULL,       -- New / Follow-up
    booking_channel   VARCHAR(15)  NOT NULL,       -- Walk-in / Phone / Website / Mobile App
    sms_reminder      INT          NOT NULL,       -- 1 = reminder sent
    status            VARCHAR(10)  NOT NULL,       -- Completed / No-Show / Cancelled
    wait_minutes      INT          NULL,           -- only for completed visits
    rating            INT          NULL,           -- 1 to 5, only if the patient gave one
    fee_paid          INT          NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients (patient_id),
    FOREIGN KEY (doctor_id)  REFERENCES doctors (doctor_id),
    INDEX idx_appt_date (appointment_date)
);

CREATE TABLE admissions (                          -- IPD (inpatient) stays
    admission_id    CHAR(9)      PRIMARY KEY,
    patient_id      CHAR(6)      NOT NULL,
    doctor_id       CHAR(5)      NOT NULL,
    admit_date      DATE         NOT NULL,
    discharge_date  DATE         NULL,             -- NULL = still in hospital
    admission_type  VARCHAR(10)  NOT NULL,         -- Emergency / Elective
    diagnosis       VARCHAR(40)  NOT NULL,
    outcome         VARCHAR(10)  NOT NULL,         -- Recovered / Improved / Referred / Deceased / Admitted
    FOREIGN KEY (patient_id) REFERENCES patients (patient_id),
    FOREIGN KEY (doctor_id)  REFERENCES doctors (doctor_id),
    INDEX idx_adm_dates (admit_date, discharge_date)
);

CREATE TABLE treatments (
    treatment_id    CHAR(7)      PRIMARY KEY,
    admission_id    CHAR(9)      NOT NULL,
    treatment_name  VARCHAR(50)  NOT NULL,
    category        VARCHAR(30)  NOT NULL,
    treatment_date  DATE         NOT NULL,
    cost            INT          NOT NULL,
    FOREIGN KEY (admission_id) REFERENCES admissions (admission_id)
);

CREATE TABLE bills (                               -- one bill per discharged admission
    bill_id            CHAR(7)      PRIMARY KEY,
    admission_id       CHAR(9)      NOT NULL UNIQUE,
    bill_date          DATE         NOT NULL,
    room_charges       INT          NOT NULL,
    treatment_charges  INT          NOT NULL,
    medicine_charges   INT          NOT NULL,
    total_amount       INT          NOT NULL,
    claim_status       VARCHAR(10)  NOT NULL,      -- Approved / Rejected / Pending / No Claim
    insurance_paid     INT          NOT NULL,
    claim_pending      INT          NOT NULL,
    patient_paid       INT          NOT NULL,
    FOREIGN KEY (admission_id) REFERENCES admissions (admission_id)
);

-- One row per day, used to count beds in use each day.
-- data_year: Year 1 = Dec 2024 to Nov 2025, Year 2 = Dec 2025 to Nov 2026
CREATE TABLE calendar (
    day_date   DATE        PRIMARY KEY,
    month_key  CHAR(7)     NOT NULL,
    data_year  VARCHAR(6)  NOT NULL
);
INSERT INTO calendar (day_date, month_key, data_year)
WITH RECURSIVE d AS (
    SELECT DATE('2024-12-01') AS day_date
    UNION ALL
    SELECT DATE_ADD(day_date, INTERVAL 1 DAY) FROM d WHERE day_date < '2026-11-30'
)
SELECT day_date, DATE_FORMAT(day_date, '%Y-%m'), IF(day_date < '2025-12-01', 'Year 1', 'Year 2') FROM d;
