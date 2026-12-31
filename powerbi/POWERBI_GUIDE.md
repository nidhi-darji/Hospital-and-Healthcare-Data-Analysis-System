# Power BI dashboard: step by step

The `data` folder has 10 CSV files made for Power BI. You build the report and save it as `hospital_dashboard.pbix` in this folder.

## 1. Load the files
1. Open Power BI Desktop, then **Home > Get data > Text/CSV**.
2. Open `dim_date.csv` and click **Load**.
3. Repeat for the other 9 files.
4. **View > Themes > Browse for themes** and pick `theme.json`.

If a table shows `Column1, Column2` as names: right-click the table > **Edit query** > **Use First Row as Headers** > **Close & Apply**.

## 2. Check the relationships
Open **Model view** (left side, third icon). Power BI makes most of these lines by itself. Drag a column onto the other to add a missing one. Every line goes from one (1) to many (*), with a single arrow.

| From (1) | To (*) |
|---|---|
| dim_date[date] | fact_appointments, fact_admissions, fact_bills, fact_treatments, fact_beds [date] |
| dim_department[dept_id] | fact_appointments, fact_admissions, fact_bills, fact_treatments, fact_beds [dept_id] |
| dim_doctor[doctor_id] | fact_appointments, fact_admissions, fact_bills, fact_treatments [doctor_id] |
| dim_patient[patient_id] | fact_appointments, fact_admissions, fact_bills, fact_treatments [patient_id] |

- Delete any line that joins two `fact_` tables.
- `no_show_model_results` stays alone, with no lines.

## 3. Set the sort order
Click the column, then **Column tools > Sort by column**:

| Table | Column | Sort by |
|---|---|---|
| dim_date | month_year | month_sort |
| dim_date | month_name | month_no |
| dim_date | weekday | weekday_no |
| fact_appointments | lead_group | lead_sort |
| no_show_model_results | risk_group | risk_sort |

## 4. Add the measures
Open `measures.dax` in Notepad. For each block: **Home > New measure**, paste, press Enter.
Set the rates (No-Show Rate, Bed Occupancy, Readmission Rate and so on) to **%** in **Measure tools**.

## 5. Build 5 pages
Put two slicers on every page: `dim_date[data_year]` and `dim_department[dept_name]`.

| Page | Visuals |
|---|---|
| **1. Overview** | Cards: Total Appointments, Total Admissions, Total Revenue, Bed Occupancy, No-Show Rate, Readmission Rate. Line chart: month_year by Total Admissions. Bar chart: dept_name by Total Revenue |
| **2. Patients** | Column chart: age_group by count of patient_id, legend gender. Bar chart: city. Donut: insurance_type |
| **3. Appointments** | Column chart: lead_group by No-Show Rate. Column chart: appointment_hour by Average Wait. Bar chart: booking_channel by No-Show Rate. Column chart: risk_group by no_show_rate |
| **4. Beds and treatment** | Bar chart: dept_name by Bed Occupancy, with a constant line at 0.85. Bar chart: diagnosis by Total Admissions. Column chart: chronic_conditions by Readmission Rate. Matrix: diagnosis by month_name |
| **5. Billing** | Cards: Total Revenue, Average Bill, Money Pending, Claim Rejection Rate. Line chart: month_year by Total Revenue. Bar chart: insurance_type by Claim Rejection Rate |

## 6. Check your numbers
With no slicer selected you should see:

| Measure | Value |
|---|---|
| Total Appointments | 61,075 |
| Total Admissions | 14,338 |
| Total Revenue | 1,009,355,760 (₹100.94 crore) |
| No-Show Rate | 12.5% |
| Average Wait | 33.1 |
| Bed Occupancy | 71.0% |
| Average Stay | 4.4 |
| Readmission Rate | 13.3% |
| Claim Rejection Rate | 7.8% |

If one is different, look at the relationships first.
