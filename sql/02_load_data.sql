-- =====================================================================
-- 02  Load the clean CSV files into the tables   (MySQL 8.0 or newer)
--
-- BEFORE YOU RUN: copy the 7 CSV files from data/clean into this folder
--     C:\ProgramData\MySQL\MySQL Server 8.0\Uploads
-- (ProgramData is a hidden folder: paste the path into the File Explorer bar.)
-- Using another MySQL version? Run   SHOW VARIABLES LIKE 'secure_file_priv';
-- and replace the folder in this file with the one it shows.
-- =====================================================================
USE hospital_analytics;

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/departments.csv'
INTO TABLE departments
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(dept_id, dept_name, floor_no, beds, room_rate);

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/doctors.csv'
INTO TABLE doctors
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(doctor_id, doctor_name, dept_id, experience_years, consultation_fee);

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/patients.csv'
INTO TABLE patients
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(patient_id, gender, age, blood_group, city, insurance_type, chronic_conditions, registration_date);

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/appointments.csv'
INTO TABLE appointments
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(appointment_id, patient_id, doctor_id, booked_date, appointment_date, appointment_hour, visit_type,
 booking_channel, sms_reminder, status, @wait, @rating, fee_paid)
SET wait_minutes = NULLIF(@wait, ''), rating = NULLIF(@rating, '');

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/admissions.csv'
INTO TABLE admissions
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(admission_id, patient_id, doctor_id, admit_date, @discharge, admission_type, diagnosis, outcome)
SET discharge_date = NULLIF(@discharge, '');

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/treatments.csv'
INTO TABLE treatments
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(treatment_id, admission_id, treatment_name, category, treatment_date, cost);

LOAD DATA INFILE 'C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/bills.csv'
INTO TABLE bills
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(bill_id, admission_id, bill_date, room_charges, treatment_charges, medicine_charges, total_amount,
 claim_status, insurance_paid, claim_pending, patient_paid);

-- Check: the row counts should match the README
SELECT 'departments' AS table_name, COUNT(*) AS row_count FROM departments
UNION ALL SELECT 'doctors' AS table_name, COUNT(*) AS row_count FROM doctors
UNION ALL SELECT 'patients' AS table_name, COUNT(*) AS row_count FROM patients
UNION ALL SELECT 'appointments' AS table_name, COUNT(*) AS row_count FROM appointments
UNION ALL SELECT 'admissions' AS table_name, COUNT(*) AS row_count FROM admissions
UNION ALL SELECT 'treatments' AS table_name, COUNT(*) AS row_count FROM treatments
UNION ALL SELECT 'bills' AS table_name, COUNT(*) AS row_count FROM bills;
