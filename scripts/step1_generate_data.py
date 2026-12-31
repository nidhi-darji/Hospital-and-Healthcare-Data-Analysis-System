"""Step 1 - Create the raw hospital dataset (synthetic, no real patients).

Period : 1 Dec 2024 to 30 Nov 2026 (two full years)
Output : data/raw/*.csv  (7 files, with realistic data-entry errors left in on purpose)
Run    : python scripts/step1_generate_data.py
"""
import heapq
from pathlib import Path
import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(42)
START, END = pd.Timestamp("2024-12-01"), pd.Timestamp("2026-11-30")
DAYS = pd.date_range(START, END)
ND = len(DAYS)
N_PATIENTS, N_APPTS = 12000, 62000

# ---------------------------------------------------------------- departments
departments = pd.DataFrame([
    # id, name, floor, beds, room rate per day (INR)
    ("D01", "General Medicine", 1, 25, 2500), ("D02", "Cardiology", 3, 16, 5500),
    ("D03", "Orthopedics", 2, 13, 4000), ("D04", "Pediatrics", 1, 9, 3000),
    ("D05", "Obstetrics & Gynecology", 2, 11, 3500), ("D06", "General Surgery", 3, 9, 4000),
    ("D07", "Neurology", 4, 10, 5500), ("D08", "Oncology", 4, 10, 5000),
    ("D09", "Nephrology", 3, 9, 4500), ("D10", "Pulmonology", 1, 11, 3500),
], columns=["dept_id", "dept_name", "floor_no", "beds", "room_rate"])

# -------------------------------------------------------------------- doctors
first = ["Aarav", "Priya", "Rohan", "Sneha", "Vikram", "Anjali", "Karan", "Meera", "Suresh", "Kavita", "Amit", "Pooja",
         "Rahul", "Neha", "Manish", "Divya", "Harsh", "Ritu", "Deepak", "Swati", "Nikhil", "Isha", "Sanjay", "Tanvi"]
last = ["Shah", "Patel", "Mehta", "Desai", "Joshi", "Trivedi", "Iyer", "Reddy", "Nair", "Gupta", "Sharma", "Verma",
        "Rao", "Kulkarni", "Bose", "Khan", "Pandya", "Dave"]
docs_per_dept = {"D01": 8, "D02": 5, "D03": 5, "D04": 5, "D05": 6, "D06": 4, "D07": 3, "D08": 3, "D09": 3, "D10": 3}
fee_base = {"D01": 500, "D02": 1000, "D03": 800, "D04": 600, "D05": 800, "D06": 800, "D07": 1100, "D08": 1200, "D09": 1000, "D10": 800}
names = [f"Dr. {f} {l}" for f in first for l in last]
rng.shuffle(names)
rows, k = [], 0
for d, n in docs_per_dept.items():
    for _ in range(n):
        exp = int(rng.integers(3, 32))
        rows.append((f"DR{k + 1:03d}", names[k], d, exp, int(round((fee_base[d] * (1 + exp / 80)) / 50) * 50)))
        k += 1
doctors = pd.DataFrame(rows, columns=["doctor_id", "doctor_name", "dept_id", "experience_years", "consultation_fee"])
doc_by_dept = {d: g.doctor_id.to_numpy() for d, g in doctors.groupby("dept_id")}
doc_w = {d: (lambda w: w / w.sum())(rng.uniform(0.7, 1.3, len(v))) for d, v in doc_by_dept.items()}
fee_of = doctors.set_index("doctor_id").consultation_fee

# ------------------------------------------------------------------- patients
band = rng.choice(6, N_PATIENTS, p=[.17, .08, .27, .20, .18, .10])
lo, hi = np.array([0, 15, 25, 40, 55, 70])[band], np.array([15, 25, 40, 55, 70, 93])[band]
age = rng.integers(lo, hi)
gender = np.where(rng.random(N_PATIENTS) < np.where((age >= 18) & (age <= 45), .57, .48), "Female", "Male")
chronic = np.minimum(rng.poisson(np.clip((age - 25) / 38, 0.03, 1.5)), 4)
insurance = rng.choice(["Ayushman Bharat (PM-JAY)", "Private Insurance", "CGHS / ESI", "Self-Pay"], N_PATIENTS, p=[.29, .29, .10, .32])
city = rng.choice(["Ahmedabad", "Gandhinagar", "Sanand", "Mehsana", "Nadiad", "Anand", "Kalol", "Himatnagar"], N_PATIENTS,
                  p=[.52, .17, .08, .06, .06, .05, .04, .02])
blood = rng.choice(["O+", "B+", "A+", "AB+", "O-", "B-", "A-", "AB-"], N_PATIENTS, p=[.35, .32, .21, .08, .015, .014, .008, .003])
# 58% were already registered before the period; the rest join during it (slightly more each month)
old = rng.random(N_PATIENTS) < .58
reg_day = np.where(old, -rng.integers(1, 1800, N_PATIENTS), (ND * rng.random(N_PATIENTS) ** 0.88).astype(int))
patients = pd.DataFrame({
    "patient_id": [f"P{i + 1:05d}" for i in range(N_PATIENTS)], "gender": gender, "age": age, "blood_group": blood, "city": city,
    "insurance_type": insurance, "chronic_conditions": chronic, "registration_date": START + pd.to_timedelta(reg_day, unit="D")})
no_show_habit = rng.normal(0, .75, N_PATIENTS)     # some patients miss visits more often than others

# ----------------------------------------------------------------- admissions
# diagnosis: dept, admissions in 2 years, mean stay, emergency share, death rate, readmit rate, age range, sex, season months, season lift
DX = {
    "Dengue Fever": ("D01", 640, 4.6, .92, .006, .04, (5, 85), "", (7, 8, 9, 10), 4.5),
    "Typhoid": ("D01", 420, 4.8, .80, .003, .04, (8, 80), "", (6, 7, 8, 9), 2.0),
    "Viral Fever": ("D01", 760, 2.9, .85, .001, .03, (15, 90), "", (7, 8, 9), 2.0),
    "Diabetes Complications": ("D01", 700, 5.2, .62, .013, .13, (30, 90), "", (), 1),
    "Pneumonia": ("D01", 420, 6.2, .88, .032, .10, (18, 93), "", (12, 1, 2), 1.8),
    "Heart Attack": ("D02", 520, 5.6, .96, .062, .11, (38, 93), "", (12, 1), 1.3),
    "Heart Failure": ("D02", 460, 6.6, .80, .048, .20, (45, 93), "", (), 1),
    "Hypertensive Crisis": ("D02", 420, 3.2, .90, .008, .08, (35, 93), "", (), 1),
    "Bone Fracture": ("D03", 760, 4.6, .88, .003, .03, (5, 93), "", (7, 8), 1.2),
    "Knee Osteoarthritis": ("D03", 420, 5.4, .03, .002, .04, (50, 85), "", (), 1),
    "Slipped Disc": ("D03", 270, 4.4, .25, .001, .05, (25, 70), "", (), 1),
    "Gastroenteritis (Child)": ("D04", 700, 2.8, .88, .001, .04, (0, 14), "", (6, 7, 8), 1.9),
    "Bronchiolitis (Child)": ("D04", 440, 3.8, .90, .003, .06, (0, 6), "", (12, 1, 2), 2.0),
    "Viral Fever (Child)": ("D04", 480, 2.7, .84, .001, .03, (1, 14), "", (7, 8, 9), 1.9),
    "Normal Delivery": ("D05", 1250, 2.4, .55, .0002, .01, (19, 42), "Female", (), 1),
    "C-Section Delivery": ("D05", 800, 4.4, .40, .0004, .02, (20, 44), "Female", (), 1),
    "Uterine Fibroids": ("D05", 260, 3.8, .05, .001, .03, (30, 55), "Female", (), 1),
    "Appendicitis": ("D06", 560, 3.4, .93, .002, .03, (8, 70), "", (), 1),
    "Gallstones": ("D06", 560, 3.1, .25, .002, .03, (25, 80), "", (), 1),
    "Hernia": ("D06", 420, 2.9, .10, .001, .02, (25, 85), "", (), 1),
    "Stroke": ("D07", 480, 8.2, .97, .072, .12, (45, 93), "", (12, 1), 1.3),
    "Epilepsy": ("D07", 380, 3.6, .80, .004, .09, (8, 80), "", (), 1),
    "Breast Cancer": ("D08", 360, 5.0, .05, .014, .17, (32, 85), "Female", (), 1),
    "Oral Cancer": ("D08", 380, 6.0, .06, .018, .17, (35, 85), "Male", (), 1),
    "Lung Cancer": ("D08", 230, 6.6, .20, .050, .19, (45, 88), "", (), 1),
    "Chronic Kidney Disease": ("D09", 640, 5.0, .45, .022, .18, (35, 90), "", (), 1),
    "Kidney Stones": ("D09", 540, 2.8, .72, .001, .04, (20, 75), "", (4, 5, 6), 1.7),
    "COPD / Asthma": ("D10", 760, 4.8, .82, .017, .15, (20, 93), "", (11, 12, 1, 2), 2.0),
    "Tuberculosis": ("D10", 330, 7.0, .35, .016, .08, (18, 80), "", (), 1),
}
month = DAYS.month.to_numpy()
growth = np.linspace(.95, 1.09, ND)
wd = DAYS.dayofweek.to_numpy()
sick_w = (1 + .5 * chronic) * np.where(age > 60, 1.5, 1.0)
elective_day = np.array([1.35, 1.25, 1.15, 1.1, 1.0, .8, .1])

events, tie = [], 0
for dx, (dept, n, los, em, death, readm, (a0, a1), sex, sm, lift) in DX.items():
    ok = np.flatnonzero((age >= a0) & (age <= a1) & ((gender == sex) if sex else True))
    w = sick_w[ok] / sick_w[ok].sum()
    is_em = rng.random(n) < em
    season = np.where(np.isin(month, sm), lift, 1.0) if sm else np.ones(ND)
    we, wl = season * growth, season * growth * elective_day[wd]
    day = np.where(is_em, rng.choice(ND, n, p=we / we.sum()), rng.choice(ND, n, p=wl / wl.sum()))
    p = rng.choice(ok, n, p=w)
    for _ in range(25):                                   # patient must already be registered
        bad = reg_day[p] > day
        if not bad.any():
            break
        p[bad] = rng.choice(ok, bad.sum(), p=w)
    for d, pi, e in zip(day, p, is_em):
        if reg_day[pi] <= d:
            heapq.heappush(events, (int(d), tie, int(pi), dx, bool(e)))
            tie += 1

beds = departments.set_index("dept_id").beds.to_dict()
occ = {d: np.zeros(ND + 90, int) for d in beds}
free_from, dead_from, last_delivery = np.full(N_PATIENTS, -10 ** 6), np.full(N_PATIENTS, 10 ** 6), np.full(N_PATIENTS, -10 ** 6)
adm, diverted = [], 0
while events:
    d, _, pi, dx, e = heapq.heappop(events)
    dept, n, los, em, death, readm, *_ = DX[dx]
    if d < free_from[pi] or d >= dead_from[pi] or d >= ND:
        continue
    if "Delivery" in dx and d - last_delivery[pi] < 330:
        continue
    stay = max(1, int(round(rng.gamma(4.2, los / 4.2) * (1.12 if age[pi] > 65 else .97))))
    if occ[dept][d:d + stay].max() >= beds[dept]:         # ward full -> patient sent to another hospital
        diverted += 1
        continue
    occ[dept][d:d + stay] += 1
    died = rng.random() < death * (1.6 if age[pi] > 70 else .8)
    free_from[pi] = d + stay + 1
    if "Delivery" in dx:
        last_delivery[pi] = d
    outcome = "Deceased" if died else rng.choice(["Recovered", "Improved", "Referred"], p=[.70, .275, .025])
    if died:
        dead_from[pi] = d + stay
    elif rng.random() < min(.6, readm * (.55 + .38 * chronic[pi]) * (1.2 if age[pi] > 65 else 1)):
        heapq.heappush(events, (d + stay + int(rng.integers(2, 30)), tie, pi, dx, bool(rng.random() < .8)))
        tie += 1
    adm.append((pi, dept, d, stay, e, dx, outcome))
A = pd.DataFrame(adm, columns=["pi", "dept", "day", "stay", "em", "diagnosis", "outcome"]).sort_values("day", kind="stable").reset_index(drop=True)
nA = len(A)
A["doctor_id"] = [rng.choice(doc_by_dept[d], p=doc_w[d]) for d in A.dept]
out_day = A.day + A.stay
still_in = out_day > ND - 1                               # not yet discharged on 30 Nov 2026
admissions = pd.DataFrame({
    "admission_id": [f"ADM{i + 1:06d}" for i in range(nA)], "patient_id": patients.patient_id.to_numpy()[A.pi], "doctor_id": A.doctor_id,
    "admit_date": START + pd.to_timedelta(A.day, unit="D"),
    "discharge_date": (START + pd.to_timedelta(out_day, unit="D")).where(~still_in),
    "admission_type": np.where(A.em, "Emergency", "Elective"), "diagnosis": A.diagnosis,
    "outcome": np.where(still_in, "Admitted", A.outcome)})

# ----------------------------------------------------------------- treatments
# name, category, chance, min cost, max cost
TX = {
    "Dengue Fever": [("IV Fluid Therapy", "Medical Therapy", 1, 1500, 5000), ("Platelet Transfusion", "Medical Therapy", .28, 9000, 26000)],
    "Typhoid": [("IV Antibiotics", "Medical Therapy", 1, 3000, 9000)],
    "Viral Fever": [("IV Fluid Therapy", "Medical Therapy", .8, 1500, 4000)],
    "Diabetes Complications": [("Insulin Therapy", "Medical Therapy", 1, 2500, 8000), ("Wound Debridement", "Surgery", .18, 15000, 40000)],
    "Pneumonia": [("IV Antibiotics", "Medical Therapy", 1, 4000, 12000), ("Oxygen / Ventilator Support", "Critical Care", .32, 15000, 70000), ("Chest X-Ray", "Imaging", 1, 500, 1200)],
    "Heart Attack": [("Angioplasty", "Surgery", .68, 140000, 230000), ("Angiography", "Imaging", .9, 14000, 25000), ("Bypass Surgery", "Surgery", .10, 240000, 380000)],
    "Heart Failure": [("Echocardiogram", "Imaging", 1, 1800, 3500), ("Cardiac ICU Care", "Critical Care", .45, 20000, 80000)],
    "Hypertensive Crisis": [("IV Antihypertensives", "Medical Therapy", 1, 3000, 9000), ("ECG", "Imaging", 1, 300, 700)],
    "Bone Fracture": [("Fracture Fixation Surgery", "Surgery", .62, 45000, 120000), ("Plaster Cast", "Medical Therapy", .38, 3000, 8000), ("X-Ray", "Imaging", 1, 500, 1500)],
    "Knee Osteoarthritis": [("Knee Replacement", "Surgery", .85, 160000, 270000), ("Physiotherapy", "Medical Therapy", 1, 3000, 10000)],
    "Slipped Disc": [("MRI Scan", "Imaging", 1, 6000, 11000), ("Spine Surgery", "Surgery", .35, 120000, 220000), ("Physiotherapy", "Medical Therapy", .9, 3000, 10000)],
    "Gastroenteritis (Child)": [("IV Fluid Therapy", "Medical Therapy", 1, 1500, 4000)],
    "Bronchiolitis (Child)": [("Nebulization", "Medical Therapy", 1, 1500, 5000), ("Oxygen / Ventilator Support", "Critical Care", .15, 12000, 45000)],
    "Viral Fever (Child)": [("IV Fluid Therapy", "Medical Therapy", .7, 1200, 3500)],
    "Normal Delivery": [("Delivery Procedure", "Surgery", 1, 18000, 38000)],
    "C-Section Delivery": [("C-Section Surgery", "Surgery", 1, 45000, 85000)],
    "Uterine Fibroids": [("Hysterectomy / Myomectomy", "Surgery", .8, 60000, 120000), ("Ultrasound", "Imaging", 1, 1000, 2200)],
    "Appendicitis": [("Appendectomy", "Surgery", .96, 40000, 80000), ("Ultrasound", "Imaging", 1, 1000, 2200)],
    "Gallstones": [("Gallbladder Removal", "Surgery", .92, 50000, 95000), ("Ultrasound", "Imaging", 1, 1000, 2200)],
    "Hernia": [("Hernia Repair", "Surgery", .97, 40000, 85000)],
    "Stroke": [("CT Scan", "Imaging", 1, 3000, 6500), ("Clot Removal / Thrombolysis", "Critical Care", .3, 60000, 190000), ("Physiotherapy", "Medical Therapy", .8, 4000, 14000)],
    "Epilepsy": [("EEG", "Imaging", 1, 1800, 4000), ("Anti-Seizure Therapy", "Medical Therapy", 1, 3000, 9000)],
    "Breast Cancer": [("Chemotherapy", "Cancer Therapy", .7, 25000, 80000), ("Tumour Surgery", "Surgery", .35, 90000, 190000)],
    "Oral Cancer": [("Tumour Surgery", "Surgery", .4, 100000, 220000), ("Radiation Therapy", "Cancer Therapy", .55, 40000, 110000)],
    "Lung Cancer": [("Chemotherapy", "Cancer Therapy", .8, 35000, 100000), ("CT Scan", "Imaging", 1, 3000, 6500)],
    "Chronic Kidney Disease": [("Dialysis", "Medical Therapy", .85, 6000, 22000), ("Kidney Function Tests", "Lab Test", 1, 800, 2000)],
    "Kidney Stones": [("Lithotripsy", "Surgery", .55, 28000, 55000), ("Ultrasound", "Imaging", 1, 1000, 2200)],
    "COPD / Asthma": [("Nebulization", "Medical Therapy", 1, 2000, 6000), ("Oxygen / Ventilator Support", "Critical Care", .25, 14000, 65000), ("Lung Function Test", "Lab Test", .7, 1000, 2500)],
    "Tuberculosis": [("Anti-TB Therapy", "Medical Therapy", 1, 3000, 9000), ("Chest X-Ray", "Imaging", 1, 500, 1200)],
}
common = [("Blood Test Panel", "Lab Test", .97, 800, 2500)]
rows = []
for i, (dx, d, stay) in enumerate(zip(A.diagnosis, A.day, A.stay)):
    for name, cat, p, c0, c1 in common + TX[dx]:
        if rng.random() < p:
            off = 0 if cat in ("Lab Test", "Imaging") else int(rng.integers(0, min(stay, 3)))
            if d + off < ND:
                rows.append((admissions.admission_id[i], name, cat, START + pd.Timedelta(days=int(d + off)), round(rng.uniform(c0, c1), -1)))
treatments = pd.DataFrame(rows, columns=["admission_id", "treatment_name", "category", "treatment_date", "cost"])
treatments.insert(0, "treatment_id", [f"T{i + 1:06d}" for i in range(len(treatments))])

# ---------------------------------------------------------------------- bills (made at discharge)
B = admissions[~still_in.to_numpy()][["admission_id", "discharge_date"]].copy()
idx = B.index
rate = departments.set_index("dept_id").room_rate
B["room_charges"] = A.stay[idx] * A.dept[idx].map(rate)
B["treatment_charges"] = B.admission_id.map(treatments.groupby("admission_id").cost.sum()).fillna(0)
B["medicine_charges"] = np.round(A.stay[idx] * rng.uniform(700, 2600, len(B)), -1)
B["total_amount"] = B.room_charges + B.treatment_charges + B.medicine_charges
ins = pd.Series(insurance[A.pi[idx]], index=idx)
late = B.discharge_date > END - pd.Timedelta(days=45)
u1, u2 = rng.random(len(B)), rng.random(len(B))
rej = ins.map({"Ayushman Bharat (PM-JAY)": .105, "Private Insurance": .07, "CGHS / ESI": .04, "Self-Pay": 0})
B["claim_status"] = np.select([ins == "Self-Pay", late & (u1 < .6), u2 < rej], ["No Claim", "Pending", "Rejected"], "Approved")
cover = np.select([ins == "Ayushman Bharat (PM-JAY)", ins == "Private Insurance", ins == "CGHS / ESI"],
                  [np.minimum(B.total_amount, 500000), B.total_amount * .85, B.total_amount], 0.0).round(0)
B["insurance_paid"] = np.where(B.claim_status == "Approved", cover, 0)
B["claim_pending"] = np.where(B.claim_status == "Pending", cover, 0)
B["patient_paid"] = B.total_amount - B.insurance_paid - B.claim_pending
bills = B.rename(columns={"discharge_date": "bill_date"}).reset_index(drop=True)
bills.insert(0, "bill_id", [f"B{i + 1:06d}" for i in range(len(bills))])

# --------------------------------------------------------------- appointments
w = growth * np.array([1.30, 1.12, 1.05, 1.0, 1.02, .82, 0])[wd] * np.where(np.isin(month, (7, 8, 9)), 1.13, 1.0)
for diwali in ("2025-10-20", "2026-11-08"):               # OPD is quiet around Diwali
    gap = (DAYS - pd.Timestamp(diwali)).days
    w = np.where((gap >= -1) & (gap <= 4), w * .35, w)
day = rng.choice(ND, N_APPTS, p=w / w.sum())
vis_w = (1 + .6 * chronic) * np.where(age > 60, 1.3, 1) * np.where(age < 6, 1.4, 1)
vis_w = vis_w / vis_w.sum()
p = rng.choice(N_PATIENTS, N_APPTS, p=vis_w)
for _ in range(25):
    bad = reg_day[p] > day
    if not bad.any():
        break
    p[bad] = rng.choice(N_PATIENTS, bad.sum(), p=vis_w)
keep = (reg_day[p] <= day) & (day < dead_from[p])
day, p = day[keep], p[keep]
n = len(day)
ids = departments.dept_id.to_numpy()
#                 GM   Car  Ort  Ped  OBG  Sur  Neu  Onc  Nep  Pul
prob = np.array([[.00, .01, .07, .80, .00, .04, .03, .00, .01, .04],   # child
                 [.27, .03, .11, .00, .36, .08, .05, .02, .04, .04],   # woman 15-49
                 [.36, .07, .19, .00, .00, .13, .07, .02, .08, .08],   # man 15-49
                 [.27, .19, .19, .00, .04, .08, .07, .05, .06, .05]])  # 50+
grp = np.select([age[p] < 15, (age[p] < 50) & (gender[p] == "Female"), age[p] < 50], [0, 1, 2], 3)
P = prob[grp]
P[:, 0] *= np.where(np.isin(month[day], (7, 8, 9, 10)), 1.35, 1)
P[:, 9] *= np.where(np.isin(month[day], (11, 12, 1, 2)), 1.7, 1)
cum = (P / P.sum(1, keepdims=True)).cumsum(1)
dept = ids[(rng.random(n)[:, None] > cum).sum(1).clip(0, 9)]
doc = np.empty(n, dtype=object)
for d in ids:
    m = dept == d
    doc[m] = rng.choice(doc_by_dept[d], m.sum(), p=doc_w[d])
channel = rng.choice(["Walk-in", "Phone", "Website", "Mobile App"], n, p=[.33, .30, .15, .22])
lead = np.where(channel == "Walk-in", 0, np.minimum(1 + rng.gamma(1.15, 6.2, n).astype(int), 45))
follow = rng.random(n) < np.clip(.32 + .10 * chronic[p], 0, .75)
sms = np.where(channel == "Walk-in", 0, (rng.random(n) < .58).astype(int))
hour = rng.choice(np.arange(9, 19), n, p=[.09, .16, .17, .13, .07, .05, .06, .09, .11, .07])
z = (-2.2 + .072 * lead - .60 * sms + np.select([channel == "Phone", channel == "Mobile App"], [.50, -.1], 0) - .35 * follow
     + np.where((age[p] >= 15) & (age[p] < 40), .38, 0) + np.where(insurance[p] == "Self-Pay", .22, 0) + no_show_habit[p])
ns = (rng.random(n) < 1 / (1 + np.exp(-z))) & (channel != "Walk-in")
canc = ~ns & (channel != "Walk-in") & (rng.random(n) < .07)
status = np.select([ns, canc], ["No-Show", "Cancelled"], "Completed")
base = pd.Series({"D01": 33, "D02": 29, "D03": 27, "D04": 31, "D05": 26, "D06": 20, "D07": 22, "D08": 18, "D09": 20, "D10": 22})
peak = np.select([(hour >= 10) & (hour <= 12), (hour >= 16) & (hour <= 17)], [1.45, 1.1], .78)
wait = np.maximum(1, base[dept].to_numpy() * peak * np.where(wd[day] == 0, 1.22, 1) * rng.gamma(5, .2, n)).round()
rating = np.clip(np.round(4.9 - .026 * wait + rng.normal(0, .65, n)), 1, 5)
done = status == "Completed"
appointments = pd.DataFrame({
    "patient_id": patients.patient_id.to_numpy()[p], "doctor_id": doc, "booked_date": START + pd.to_timedelta(day - lead, unit="D"),
    "appointment_date": START + pd.to_timedelta(day, unit="D"), "appointment_hour": hour, "visit_type": np.where(follow, "Follow-up", "New"),
    "booking_channel": channel, "sms_reminder": sms, "status": status, "wait_minutes": np.where(done, wait, np.nan),
    "rating": np.where(done & (rng.random(n) < .46), rating, np.nan), "fee_paid": np.where(done, fee_of[doc].to_numpy(), 0)})
appointments = appointments.sort_values(["appointment_date", "appointment_hour"], kind="stable").reset_index(drop=True)
appointments.insert(0, "appointment_id", [f"A{i + 1:06d}" for i in range(n)])

# -------------------------------------------- put data-entry errors into the raw files (cleaned in step 2)
def pick(df, k):
    return rng.choice(df.index.to_numpy(), k, replace=False)

for df in (patients, appointments, admissions, treatments, bills):
    for c in df.columns[df.columns.str.contains("date")]:
        df[c] = df[c].dt.strftime("%Y-%m-%d")
r = pick(patients, 900)
patients.loc[r, "gender"] = patients.loc[r, "gender"].map({"Male": "M", "Female": "F"})
r = pick(patients, 400)
patients.loc[r, "gender"] = patients.loc[r, "gender"].str.lower()
r = pick(patients, 500)
patients.loc[r, "city"] = "  " + patients.loc[r, "city"].str.upper()
patients.loc[pick(patients, 180), "city"] = np.nan
patients.loc[pick(patients, 260), "blood_group"] = np.nan
patients["age"] = patients.age.astype("Int64")
r = rng.choice(patients.index[patients.age > 25], 24, replace=False)
patients.loc[r, "age"] = rng.choice([-1, 199, 220, 999], 24)
r = pick(appointments, 1500)
appointments.loc[r, "appointment_date"] = pd.to_datetime(appointments.loc[r, "appointment_date"]).dt.strftime("%d/%m/%Y")
r = rng.choice(appointments.index[done[np.arange(n)] & appointments.status.eq("Completed")], 60, replace=False)
appointments.loc[r, "wait_minutes"] = -appointments.loc[r, "wait_minutes"]
r = pick(appointments, 700)
appointments.loc[r, "status"] = appointments.loc[r, "status"].str.upper()
appointments.loc[pick(appointments, 18), "patient_id"] = "P99999"
appointments = pd.concat([appointments, appointments.sample(320, random_state=1)]).sort_values("appointment_id", kind="stable")
r = rng.choice(admissions.index[admissions.discharge_date.notna()], 35, replace=False)
admissions.loc[r, ["admit_date", "discharge_date"]] = admissions.loc[r, ["discharge_date", "admit_date"]].to_numpy()
admissions = pd.concat([admissions, admissions.sample(70, random_state=1)]).sort_values("admission_id", kind="stable")
treatments = pd.concat([treatments, treatments.sample(140, random_state=1)]).sort_values("treatment_id", kind="stable")

for c in ("wait_minutes", "rating"):
    appointments[c] = appointments[c].astype("Int64")
for name, df in {"departments": departments, "doctors": doctors, "patients": patients, "appointments": appointments,
                 "admissions": admissions, "treatments": treatments, "bills": bills}.items():
    num = df.select_dtypes("float").columns
    df[num] = df[num].round(0).astype("Int64")
    df.to_csv(RAW / f"{name}.csv", index=False, lineterminator="\n")
    print(f"  {name:13s}{len(df):>8,} rows")
print(f"  ({diverted} admission requests turned away because the ward was full)")
