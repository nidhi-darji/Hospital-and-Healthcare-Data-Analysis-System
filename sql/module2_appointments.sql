-- =====================================================================
-- MODULE 2  Appointment analysis - who misses visits, who waits longest?
-- =====================================================================
USE hospital_analytics;

-- Q2.1 Appointment status summary
SELECT status, COUNT(*) AS appointments,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM appointments
GROUP BY status
ORDER BY appointments DESC;

-- Q2.2 Monthly appointments and change from the month before
SELECT month_key, appointments, no_show_pct, avg_wait_minutes,
       ROUND(100 * (appointments - LAG(appointments) OVER (ORDER BY month_key))
                 / LAG(appointments) OVER (ORDER BY month_key), 1) AS change_from_last_month_pct
FROM (
    SELECT month_key, COUNT(*) AS appointments,
           ROUND(100 * AVG(status = 'No-Show'), 1) AS no_show_pct,
           ROUND(AVG(wait_minutes), 1)             AS avg_wait_minutes
    FROM vw_opd
    GROUP BY month_key
) m
ORDER BY month_key;

-- Q2.3 No-show rate by how early the visit was booked
SELECT CASE WHEN lead_days = 0 THEN '1. Same day' WHEN lead_days <= 3 THEN '2. 1-3 days'
            WHEN lead_days <= 7 THEN '3. 4-7 days' WHEN lead_days <= 14 THEN '4. 8-14 days'
            ELSE '5. 15+ days' END AS booked_before,
       COUNT(*) AS appointments,
       ROUND(100 * AVG(status = 'No-Show'), 1) AS no_show_pct
FROM vw_opd
GROUP BY booked_before
ORDER BY booked_before;

-- Q2.4 No-show rate by booking channel, with and without an SMS reminder
SELECT booking_channel,
       COUNT(*) AS appointments,
       ROUND(100 * AVG(status = 'No-Show'), 1) AS no_show_pct,
       ROUND(100 * AVG(CASE WHEN sms_reminder = 1 THEN status = 'No-Show' END), 1) AS with_sms_pct,
       ROUND(100 * AVG(CASE WHEN sms_reminder = 0 THEN status = 'No-Show' END), 1) AS without_sms_pct
FROM appointments
GROUP BY booking_channel
ORDER BY no_show_pct DESC;

-- Q2.5 Waiting time by hour of the day
SELECT appointment_hour, COUNT(*) AS completed_visits, ROUND(AVG(wait_minutes), 1) AS avg_wait_minutes
FROM appointments
WHERE status = 'Completed'
GROUP BY appointment_hour
ORDER BY appointment_hour;

-- Q2.6 Appointments, no-shows and waiting time by department
SELECT dept_name, COUNT(*) AS appointments,
       ROUND(100 * AVG(status = 'No-Show'), 1) AS no_show_pct,
       ROUND(AVG(wait_minutes), 1)             AS avg_wait_minutes,
       ROUND(AVG(rating), 2)                   AS avg_rating
FROM vw_opd
GROUP BY dept_name
ORDER BY avg_wait_minutes DESC;

-- Q2.7 Does a longer wait give a lower rating?
SELECT CASE WHEN wait_minutes <= 15 THEN '1. 0-15 min' WHEN wait_minutes <= 30 THEN '2. 16-30 min'
            WHEN wait_minutes <= 45 THEN '3. 31-45 min' WHEN wait_minutes <= 60 THEN '4. 46-60 min'
            ELSE '5. Over 60 min' END AS wait_time,
       COUNT(*) AS rated_visits, ROUND(AVG(rating), 2) AS avg_rating
FROM appointments
WHERE rating IS NOT NULL
GROUP BY wait_time
ORDER BY wait_time;

-- Q2.8 Busiest days of the week
SELECT DAYNAME(appointment_date) AS weekday_name, COUNT(*) AS appointments,
       ROUND(COUNT(*) / COUNT(DISTINCT appointment_date), 1) AS average_per_day
FROM appointments
GROUP BY weekday_name, WEEKDAY(appointment_date)
ORDER BY WEEKDAY(appointment_date);
