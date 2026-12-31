# Hospital and Healthcare Data Analysis System

This project analyses two years of hospital records: patients, appointments, treatments, beds and billing. It shows where a hospital loses time, beds and money, and what it can do about it.

**Tools:** Python, SQL (MySQL), Excel, Power BI

![Dashboard](images/dashboard.png)

> **About the data:** it is synthetic. A Python script made it to behave like an Indian multi-speciality hospital, because real patient records are private. The patterns below were built into the data, so they show that the analysis works. They are not medical facts.

## The hospital in numbers

| | |
|---|---|
| Period | 1 Dec 2024 to 30 Nov 2026 |
| Size | 10 departments, 45 doctors, 123 beds |
| Patients | 12,000 |
| OPD appointments | 61,075 |
| Admissions | 14,338 |
| Treatments | 35,265 |
| Revenue | ₹100.94 crore |
| Bed occupancy | 71.0% |
| No-show rate | 12.5% |
| Average OPD wait | 33 minutes |
| Average stay | 4.4 days |
| Readmitted within 30 days | 13.3% |

## Modules

| # | Module | Question it answers | Files |
|---|---|---|---|
| 1 | Patient data analysis | Who are our patients? | `sql/module1_patients.sql` |
| 2 | Appointment analysis | Who misses visits, and when are waits longest? | `sql/module2_appointments.sql` |
| 3 | Treatment and diagnosis analysis | What do we treat, in which season, with what result? | `sql/module3_treatments.sql` |
| 4 | Hospital operations | Are there enough beds? Who comes back? | `sql/module4_operations.sql` |
| 5 | Billing and insurance | Where does the money come from? | `sql/module5_billing.sql` |
| 6 | Analytics dashboard | Everything in one place | `docs/index.html`, `powerbi/` |
| + | No-show prediction | Which patients should we call? | `scripts/step4_no_show_model.py` |

## What the analysis found

**1. Early bookings are missed most.** 33.9% of visits booked 15 or more days ahead are missed, against 13.3% for 1 to 3 days ahead. With an SMS reminder, phone bookings are missed 18.7% of the time. Without one it is 28.7%.

![No-show rate](images/03_no_show_by_lead_time.png)

**2. The morning is the bottleneck.** The average wait is about 42 minutes from 10 am to 1 pm and about 22 minutes in the early afternoon. Ratings fall from 4.5 to 2.9 as the wait grows from under 15 minutes to over an hour.

![Waiting time](images/04_wait_by_hour.png)

**3. Average occupancy hides full wards.** Every department averages below the 85% safety line, but Oncology is above it on 42% of days and Nephrology on 36%.

![Bed occupancy](images/06_bed_occupancy.png)

**4. Patients with several chronic conditions come back.** The 30-day readmission rate goes from 7.0% with no chronic condition to 39.3% with four. Cardiology is highest at 23.1%.

![Readmission](images/07_readmission_by_chronic.png)

**5. Illness follows the season.** About 69% of dengue admissions come from July to October. Pneumonia, bronchiolitis and COPD rise in winter.

![Seasonal illness](images/05_seasonal_illness.png)

**6. Claims are being lost.** 9.7% of Ayushman Bharat (PM-JAY) claims are rejected, against 4.3% for CGHS / ESI. ₹2.41 crore is still pending.

## Predicting no-shows

Two models were trained on December 2024 to May 2026 and tested on June to November 2026, months they had never seen.

| Model | Test AUC |
|---|---|
| Logistic Regression | **0.692** |
| Random Forest | 0.685 |

AUC is 0.5 for guessing and 1.0 for perfect, so this is a moderate model. It is still useful: calling the riskiest 20% of patients reaches 38% of all no-shows.

![Model result](images/10_no_show_model.png)

## Recommendations

1. Send an SMS for every booking, and call the patients the model marks as highest risk.
2. Add a doctor or token system in General Medicine and Pediatrics from 10 am to 1 pm.
3. Let Oncology and Nephrology borrow beds from quieter wards on full days.
4. Make a follow-up call in the first week to discharged patients with two or more chronic conditions.
5. Prepare beds and dengue testing before July each year.
6. Check PM-JAY claim papers before sending them.

## Folders

```
hospital-analytics/
├── data/raw/          7 raw CSV files with errors left in
├── data/clean/        7 clean CSV files + cleaning_log.csv
├── scripts/           6 Python steps
├── sql/               tables, loading, views, 5 module files
│   └── results/       output of all 33 queries as CSV
├── notebooks/         the Python work in one notebook (runs in Google Colab)
├── excel/             report with live formulas and a year / department menu
├── powerbi/           data files, DAX measures, theme, step-by-step guide
├── docs/index.html    interactive web dashboard
├── images/            charts
└── run_all.py         runs every Python step
```

## How the tables connect

```mermaid
erDiagram
    departments ||--o{ doctors : has
    doctors ||--o{ appointments : sees
    patients ||--o{ appointments : books
    patients ||--o{ admissions : stays
    doctors ||--o{ admissions : treats
    admissions ||--o{ treatments : receives
    admissions ||--o| bills : "is billed"
```

## How to run it

**Python, in Google Colab (easiest).** Upload `notebooks/hospital_analysis.ipynb` and click **Runtime > Run all**. It needs no other file.

**Python, on your computer**
```
pip install -r requirements.txt
python run_all.py
```

**SQL, in MySQL Workbench 8**
1. Run `sql/01_schema.sql`.
2. Copy the 7 table files from `data/clean` to `C:\ProgramData\MySQL\MySQL Server 8.0\Uploads`.
3. Run `sql/02_load_data.sql`, then `sql/03_views.sql`.
4. Run any module file.

**Excel.** Open `excel/Hospital_Analytics_Report.xlsx` and pick a year or department in the yellow cells.

**Power BI.** Follow `powerbi/POWERBI_GUIDE.md`.

**Web dashboard.** Download and open `docs/index.html`. To put it online: repository **Settings > Pages > Deploy from a branch > main > /docs**.

## Data cleaning

13 kinds of problem were fixed in 5,063 rows. The full list is in `data/clean/cleaning_log.csv`.

| Problem | Rows | Fix |
|---|---|---|
| Duplicate rows (3 tables) | 530 | Kept the first copy |
| Gender written as M, male, Male | 1,264 | Changed to Male / Female |
| Dates in two formats | 1,500 | Changed to YYYY-MM-DD |
| Impossible ages such as 999 | 24 | Replaced with the median |
| Discharge before admission | 35 | Swapped the dates |

## How the numbers are defined

- **Bed occupancy:** beds in use each night / beds available.
- **30-day readmission:** the same patient is admitted again within 30 days of going home. Deaths are left out, and so are discharges after 31 Oct 2026, because 30 days have not passed.
- **Revenue:** OPD fees + hospital bills, counted on the discharge date.
- **Claim rejection rate:** rejected / (approved + rejected). Pending claims are not counted.

## Limits

- The data is synthetic, so the results must not be used for real medical decisions.
- December 2024 looks low because the data starts with empty beds.
- The SMS result is a comparison, not an experiment. A real hospital should test it.
