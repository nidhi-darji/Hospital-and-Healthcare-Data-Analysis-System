"""Step 2 - Clean the raw data and check that it is consistent.

Input  : data/raw/*.csv
Output : data/clean/*.csv  and  data/clean/cleaning_log.csv
Run    : python scripts/step2_clean_data.py
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)
t = {n: pd.read_csv(RAW / f"{n}.csv") for n in
     ["departments", "doctors", "patients", "appointments", "admissions", "treatments", "bills"]}
log = []

def note(table, problem, rows, fix):
    log.append((table, problem, int(rows), fix))

# 1. duplicate rows
for name, key in [("appointments", "appointment_id"), ("admissions", "admission_id"), ("treatments", "treatment_id")]:
    dup = t[name].duplicated(key)
    note(name, "Duplicate rows", dup.sum(), "Kept the first copy")
    t[name] = t[name][~dup].reset_index(drop=True)

# 2. patients
p = t["patients"]
g = p.gender.str.strip().str.lower().map({"m": "Male", "male": "Male", "f": "Female", "female": "Female"})
note("patients", "Gender written in different ways (M, male, Male)", (g != p.gender).sum(), "Changed to Male / Female")
p["gender"] = g
c = p.city.str.strip().str.title()
note("patients", "City with extra spaces or capital letters", (c != p.city)[p.city.notna()].sum(), "Trimmed and made Title Case")
note("patients", "City missing", c.isna().sum(), "Set to Unknown")
p["city"] = c.fillna("Unknown")
note("patients", "Blood group missing", p.blood_group.isna().sum(), "Set to Unknown")
p["blood_group"] = p.blood_group.fillna("Unknown")
bad = ~p.age.between(0, 110)
note("patients", "Impossible age (below 0 or above 110)", bad.sum(), "Replaced with the median age")
p.loc[bad, "age"] = int(p.age[~bad].median())

# 3. appointments
a = t["appointments"]
slash = a.appointment_date.str.contains("/")
note("appointments", "Date written as DD/MM/YYYY", slash.sum(), "Changed to YYYY-MM-DD")
a.loc[slash, "appointment_date"] = pd.to_datetime(a.loc[slash, "appointment_date"], format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
s = a.status.str.title()
note("appointments", "Status in capital letters", (s != a.status).sum(), "Changed to Completed / No-Show / Cancelled")
a["status"] = s
neg = a.wait_minutes < 0
note("appointments", "Negative waiting time", neg.sum(), "Removed the minus sign")
a.loc[neg, "wait_minutes"] = -a.wait_minutes[neg]
unk = ~a.patient_id.isin(p.patient_id)
note("appointments", "Patient ID not in the patient list", unk.sum(), "Deleted the row")
a = a[~unk].reset_index(drop=True)
for col in ("wait_minutes", "rating"):
    a[col] = a[col].astype("Int64")
t["appointments"] = a

# 4. admissions
d = t["admissions"]
swap = d.discharge_date.notna() & (d.discharge_date < d.admit_date)
note("admissions", "Discharge date before admit date", swap.sum(), "Swapped the two dates")
d.loc[swap, ["admit_date", "discharge_date"]] = d.loc[swap, ["discharge_date", "admit_date"]].to_numpy()

# 5. final checks - the script stops here if anything is still wrong
b = t["bills"]
checks = {
    "IDs are unique": all(df.iloc[:, 0].is_unique for df in t.values()),
    "every appointment has a known patient and doctor": a.patient_id.isin(p.patient_id).all() and a.doctor_id.isin(t["doctors"].doctor_id).all(),
    "every admission has a known patient and doctor": d.patient_id.isin(p.patient_id).all() and d.doctor_id.isin(t["doctors"].doctor_id).all(),
    "every treatment and bill has an admission": t["treatments"].admission_id.isin(d.admission_id).all() and b.admission_id.isin(d.admission_id).all(),
    "no discharge before admission": not (d.discharge_date < d.admit_date).any(),
    "no booking after its appointment": (a.booked_date <= a.appointment_date).all(),
    "bill = room + treatment + medicine": (b.total_amount == b.room_charges + b.treatment_charges + b.medicine_charges).all(),
    "bill = insurance + pending + patient": (b.total_amount == b.insurance_paid + b.claim_pending + b.patient_paid).all(),
    "treatment charges match the treatment list": (b.set_index("admission_id").treatment_charges
        == t["treatments"].groupby("admission_id").cost.sum().reindex(b.admission_id).fillna(0)).all(),
}
for text, ok in checks.items():
    print(f"  {'OK  ' if ok else 'FAIL'} {text}")
if not all(checks.values()):
    raise SystemExit("Some checks failed - fix the data before going on.")

for name, df in t.items():
    df.to_csv(CLEAN / f"{name}.csv", index=False, lineterminator="\n")
L = pd.DataFrame(log, columns=["table", "problem", "rows_fixed", "fix"])
L.to_csv(CLEAN / "cleaning_log.csv", index=False, lineterminator="\n")
print(f"  {len(L)} types of problem fixed, {L.rows_fixed.sum():,} rows touched")
