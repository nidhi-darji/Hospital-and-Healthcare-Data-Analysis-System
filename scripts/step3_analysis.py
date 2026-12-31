"""Step 3 - Analyse the clean data in Python: charts and Power BI files.

Input  : data/clean/*.csv
Output : images/*.png  and  powerbi/data/*.csv
Run    : python scripts/step3_analysis.py
"""
# %% Load the clean data
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
IN_NOTEBOOK = "ipykernel" in sys.modules
if not IN_NOTEBOOK:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path(".")
CLEAN, IMG, PBI = ROOT / "data" / "clean", ROOT / "images", ROOT / "powerbi" / "data"
for folder in (IMG, PBI):
    folder.mkdir(parents=True, exist_ok=True)

def load(name, dates=()):
    return pd.read_csv(CLEAN / f"{name}.csv", parse_dates=list(dates))

departments, doctors = load("departments"), load("doctors")
patients = load("patients", ["registration_date"])
appointments = load("appointments", ["booked_date", "appointment_date"])
admissions = load("admissions", ["admit_date", "discharge_date"])
treatments, bills = load("treatments", ["treatment_date"]), load("bills", ["bill_date"])
START, END = pd.Timestamp("2024-12-01"), pd.Timestamp("2026-11-30")

staff = doctors[["doctor_id", "doctor_name", "dept_id"]].merge(departments[["dept_id", "dept_name"]])
person = patients.drop(columns="registration_date")
opd = appointments.merge(staff, on="doctor_id").merge(person, on="patient_id")
opd["lead_days"] = (opd.appointment_date - opd.booked_date).dt.days
opd["no_show"] = (opd.status == "No-Show").astype(int)
ipd = admissions.merge(staff, on="doctor_id").merge(person, on="patient_id").merge(bills.drop(columns=["bill_id", "bill_date"]), on="admission_id", how="left")
ipd["stay_days"] = (ipd.discharge_date - ipd.admit_date).dt.days
print(f"{len(patients):,} patients | {len(opd):,} appointments | {len(ipd):,} admissions | {len(treatments):,} treatments")

# %% Chart style (small helpers so that all charts look the same)
BLUE, LIGHT, ORANGE, INK, MUTED, GRID = "#257de0", "#b6d5f8", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 14,
                     "axes.axisbelow": True, "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": "white"})

def finish(fig, name):
    fig.tight_layout()
    fig.savefig(IMG / f"{name}.png", bbox_inches="tight")
    if not IN_NOTEBOOK:
        plt.close(fig)

def column_chart(labels, values, title, ylabel, name, fmt="{:.1f}%", highlight=None, size=(7.5, 4)):
    fig, ax = plt.subplots(figsize=size)
    colors = [BLUE if highlight is None or i in highlight else LIGHT for i in range(len(values))]
    ax.bar(range(len(values)), values, width=.55, color=colors)
    for i, v in enumerate(values):
        ax.text(i, v + max(values) * .015, fmt.format(v), ha="center", va="bottom", color=INK, fontsize=9.5)
    ax.set_xticks(range(len(values)), labels)
    ax.tick_params(length=0)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set(title=title, ylabel=ylabel, ylim=(0, max(values) * 1.13))
    finish(fig, name)

def bar_chart(series, title, name, fmt="{:.1f}%", line=None, line_label="", size=(7.5, 4.4)):
    s = series[::-1]
    fig, ax = plt.subplots(figsize=size)
    ax.barh(range(len(s)), s.values, height=.55, color=BLUE)
    for i, v in enumerate(s.values):
        if line:                                            # keep the number away from the target line
            ax.text(v - s.max() * .012, i, fmt.format(v), va="center", ha="right", color="white", fontsize=9.5, fontweight="bold")
        else:
            ax.text(v + s.max() * .012, i, fmt.format(v), va="center", color=INK, fontsize=9.5)
    if line:
        ax.axvline(line, color=MUTED, lw=1.5, ls=(0, (6, 4)))
        ax.text(line, len(s) - .35, line_label, ha="center", va="bottom", color=MUTED, fontsize=9)
    ax.set_yticks(range(len(s)), s.index, color=INK)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_xlim(0, max(s.max(), line or 0) * 1.14)
    ax.set_title(title, pad=24 if line else 14)
    finish(fig, name)

# %% Module 1 - Patient age and gender
age_bins, age_names = [-1, 14, 29, 44, 59, 74, 120], ["0-14", "15-29", "30-44", "45-59", "60-74", "75+"]
patients["age_group"] = pd.cut(patients.age, age_bins, labels=age_names).astype(str)
g = patients.groupby(["age_group", "gender"]).size().unstack().reindex(age_names)
fig, ax = plt.subplots(figsize=(7.5, 4))
x = np.arange(len(g))
ax.bar(x - .2, g.Female, .37, color=BLUE, label="Female")
ax.bar(x + .2, g.Male, .37, color=ORANGE, label="Male")
ax.set_xticks(x, g.index)
ax.yaxis.grid(True, color=GRID)
ax.tick_params(length=0)
ax.spines["left"].set_visible(False)
ax.set(title="Patients by age group and gender", ylabel="Patients", xlabel="Age (years)")
ax.legend(frameon=False, ncols=2, loc="upper right")
finish(fig, "01_patients_age_gender")

# %% Module 1 and 2 - Appointments and admissions each month
fig, axes = plt.subplots(2, 1, figsize=(8.5, 5.4), sharex=True)
for ax, s, title in [(axes[0], opd.groupby(opd.appointment_date.dt.to_period("M")).size(), "OPD appointments per month"),
                     (axes[1], ipd.groupby(ipd.admit_date.dt.to_period("M")).size(), "Hospital admissions per month")]:
    labels = [m.strftime("%b %y") for m in s.index]
    ax.plot(range(len(s)), s.values, color=BLUE, lw=2)
    for i in {int(np.argmax(s.values)), len(s) - 1}:
        ax.plot(i, s.values[i], "o", color=BLUE, ms=8, mec="white", mew=2)
        ax.annotate(f"{s.values[i]:,}", (i, s.values[i]), xytext=(0, -17 if i == len(s) - 1 else 9), textcoords="offset points", ha="center", color=INK)
    ax.set_ylim(0, s.max() * 1.25)
    for start in (7, 19):                                   # July to September, both years
        ax.axvspan(start - .5, start + 2.5, color="#f1f1f1", lw=0, zorder=0)
        ax.text(start + 1, s.max() * .07, "Monsoon", ha="center", color=MUTED, fontsize=9)
    ax.yaxis.grid(True, color=GRID)
    ax.tick_params(length=0)
    ax.spines["left"].set_visible(False)
    ax.set_title(title, fontsize=11.5)
axes[1].set_xticks(range(0, 24, 3), labels[::3])
finish(fig, "02_monthly_trend")

# %% Module 2 - No-show rate by how early the visit was booked
lead_names = ["Same day", "1-3 days", "4-7 days", "8-14 days", "15+ days"]
opd["lead_group"] = pd.cut(opd.lead_days, [-1, 0, 3, 7, 14, 999], labels=lead_names).astype(str)
v = opd.groupby("lead_group").no_show.mean().reindex(lead_names) * 100
column_chart(lead_names, v.values, "Visits booked early are missed more often", "No-show rate", "03_no_show_by_lead_time", highlight=[4])

# %% Module 2 - Waiting time by hour
v = opd.groupby("appointment_hour").wait_minutes.mean()
column_chart([f"{h}:00" for h in v.index], v.values, "Patients wait longest from 10 am to 1 pm", "Average wait (minutes)",
             "04_wait_by_hour", fmt="{:.0f}", highlight=[1, 2, 3], size=(8, 4))

# %% Module 3 - Seasonal illnesses
sick = ["Dengue Fever", "Viral Fever", "Typhoid", "Pneumonia", "Bronchiolitis (Child)", "COPD / Asthma", "Kidney Stones"]
order = [6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5]
m = ipd[ipd.diagnosis.isin(sick)].groupby(["diagnosis", ipd.admit_date.dt.month]).size().unstack(fill_value=0).loc[sick, order]
share = m.div(m.sum(axis=1), axis=0) * 100                   # share of the year's cases that fall in each month
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#f3f8fe", "#b6d5f8", "#6aabf1", "#257de0", "#0e3d7e"])
fig, ax = plt.subplots(figsize=(9, 3.9))
ax.imshow(share, cmap=cmap, aspect="auto", vmin=0, vmax=share.values.max())
for i in range(len(sick)):
    for j in range(12):
        ax.text(j, i, f"{share.iat[i, j]:.0f}", ha="center", va="center", fontsize=9, color="white" if share.iat[i, j] > 11 else INK)
ax.set_xticks(range(12), [pd.Timestamp(2025, k, 1).strftime("%b") for k in order])
ax.set_yticks(range(len(sick)), sick, color=INK)
ax.set_xticks(np.arange(-.5, 12), minor=True)
ax.set_yticks(np.arange(-.5, len(sick)), minor=True)
ax.grid(which="minor", color="white", lw=2)
ax.tick_params(which="both", length=0)
for sp in ax.spines.values():
    sp.set_visible(False)
ax.set_title("When each illness brings patients in (% of its yearly cases)")
finish(fig, "05_seasonal_illness")

# %% Module 4 - Bed occupancy (beds in use each night / beds available)
stays = ipd[["dept_id", "admit_date"]].assign(out=ipd.discharge_date.fillna(END + pd.Timedelta(days=1)))
nights = {}
for day in pd.date_range(START, END):
    here = stays[(stays.admit_date <= day) & (stays.out > day)]
    nights[day] = here.dept_id.value_counts().reindex(departments.dept_id, fill_value=0)
beds_used = (pd.DataFrame(nights).T.rename_axis("date").reset_index().melt("date", var_name="dept_id", value_name="beds_used")
             .merge(departments[["dept_id", "dept_name", "beds"]], on="dept_id"))
o = beds_used.groupby("dept_name")[["beds_used", "beds"]].sum()
occupancy = (o.beds_used / o.beds * 100).sort_values(ascending=False)
bar_chart(occupancy, "Average bed occupancy by department", "06_bed_occupancy", line=85, line_label="85% safety line")
print(f"Whole-hospital occupancy: {beds_used.beds_used.sum() / beds_used.beds.sum():.1%}")

# %% Module 4 - 30-day readmission
r = ipd.sort_values(["patient_id", "admit_date"]).copy()
r["next_admit"] = r.groupby("patient_id").admit_date.shift(-1)
r = r[(r.outcome != "Deceased") & (r.discharge_date <= END - pd.Timedelta(days=30))].copy()
r["readmitted_30d"] = ((r.next_admit - r.discharge_date).dt.days <= 30).astype(int)
v = r.groupby("chronic_conditions").readmitted_30d.mean() * 100
column_chart(["None", "1", "2", "3", "4"], v.values, "Patients with more chronic conditions come back more often", "Readmitted within 30 days",
             "07_readmission_by_chronic", highlight=[3, 4])
print(f"30-day readmission rate: {r.readmitted_30d.mean():.1%}")

# %% Module 5 - Revenue by department and insurance claims
rev = (ipd.groupby("dept_name").total_amount.sum() + opd.groupby("dept_name").fee_paid.sum()).sort_values(ascending=False) / 1e7
bar_chart(rev, "Revenue by department, 2 years (₹ crore)", "08_revenue_by_department", fmt="{:.1f}")
c = ipd[ipd.claim_status.isin(["Approved", "Rejected"])]
v = ((c.claim_status == "Rejected").groupby(c.insurance_type).mean() * 100).sort_values(ascending=False)
column_chart(v.index, v.values, "Insurance claims rejected (% of decided claims)", "Rejection rate", "09_claim_rejection", size=(7, 3.8))
print(f"Total revenue: Rs {rev.sum():.2f} crore")

# %% Save the Power BI files (star schema: 4 dimension tables + 5 fact tables)
cal = pd.DataFrame({"date": pd.date_range(START, END)})
cal["year"], cal["month_no"], cal["month_name"] = cal.date.dt.year, cal.date.dt.month, cal.date.dt.strftime("%b")
cal["month_year"], cal["month_sort"] = cal.date.dt.strftime("%b %Y"), cal.date.dt.year * 100 + cal.date.dt.month
cal["weekday"], cal["weekday_no"] = cal.date.dt.strftime("%a"), cal.date.dt.dayofweek + 1
cal["data_year"] = np.where(cal.date < "2025-12-01", "Year 1", "Year 2")
lead_sort = {n: i + 1 for i, n in enumerate(lead_names)}
keys = ipd[["admission_id", "patient_id", "doctor_id", "dept_id"]]
ipd_out = ipd.merge(r[["admission_id", "readmitted_30d"]], on="admission_id", how="left")
out = {
    "dim_date": cal,
    "dim_department": departments,
    "dim_doctor": doctors.merge(departments[["dept_id", "dept_name"]])[["doctor_id", "doctor_name", "dept_name", "experience_years", "consultation_fee"]]
        .rename(columns={"dept_name": "doctor_department"}),
    "dim_patient": patients[["patient_id", "gender", "age", "age_group", "city", "insurance_type", "chronic_conditions"]],
    "fact_appointments": opd.assign(date=opd.appointment_date, lead_sort=opd.lead_group.map(lead_sort))[
        ["appointment_id", "date", "patient_id", "doctor_id", "dept_id", "appointment_hour", "visit_type", "booking_channel",
         "lead_group", "lead_sort", "sms_reminder", "status", "wait_minutes", "rating", "fee_paid"]],
    "fact_admissions": ipd_out.assign(date=ipd_out.admit_date)[
        ["admission_id", "date", "discharge_date", "patient_id", "doctor_id", "dept_id", "admission_type", "diagnosis",
         "outcome", "stay_days", "readmitted_30d"]],
    "fact_bills": bills.merge(keys).rename(columns={"bill_date": "date"})[
        ["bill_id", "date", "patient_id", "doctor_id", "dept_id", "room_charges", "treatment_charges", "medicine_charges",
         "total_amount", "claim_status", "insurance_paid", "claim_pending", "patient_paid"]],
    "fact_treatments": treatments.merge(keys).rename(columns={"treatment_date": "date"})[
        ["treatment_id", "date", "patient_id", "doctor_id", "dept_id", "treatment_name", "category", "cost"]],
    "fact_beds": beds_used[["date", "dept_id", "beds_used", "beds"]].rename(columns={"beds": "beds_available"}),
}
for name, df in out.items():
    df = df.copy()
    for col in df.select_dtypes("float"):
        df[col] = df[col].astype("Int64")
    df.to_csv(PBI / f"{name}.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
print("Power BI files saved:", ", ".join(out))
