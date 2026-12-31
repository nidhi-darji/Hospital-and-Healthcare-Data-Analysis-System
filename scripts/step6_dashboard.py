"""Step 6 - Build the interactive web dashboard (one HTML file, works offline and on GitHub Pages).

Input  : powerbi/data/*.csv (made by steps 3 and 4) and scripts/dashboard_template.html
Output : docs/index.html
Run    : python scripts/step6_dashboard.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi" / "data"
read = lambda n: pd.read_csv(PBI / f"{n}.csv", keep_default_na=True)
cal, dep, docs, pat = read("dim_date"), read("dim_department"), read("dim_doctor"), read("dim_patient")
months = list(cal.month_sort.unique())
m_of = cal.set_index("date").month_sort.map({m: i for i, m in enumerate(months)})
d_of = {d: i for i, d in enumerate(dep.dept_id)}
lead = ["Same day", "1-3 days", "4-7 days", "8-14 days", "15+ days"]
ages = ["0-14", "15-29", "30-44", "45-59", "60-74", "75+"]
insur = ["Ayushman Bharat (PM-JAY)", "Private Insurance", "CGHS / ESI"]

def cube(df, extra, **measures):
    """Add up measures for every month x department (x extra) -> nested lists the web page can filter."""
    shape = [len(months), len(dep)] + [n for _, n in extra]
    idx = [df.m, df.d] + [df[c] for c, _ in extra]
    out = {}
    for name, col in measures.items():
        a = np.zeros(shape)
        np.add.at(a, tuple(i.astype(int).to_numpy() for i in idx), df[col].fillna(0).to_numpy(float) if isinstance(col, str) else col.fillna(0).to_numpy(float))
        out[name] = a.astype(int).tolist()
    return out

def prep(name):
    df = read(name)
    df["m"], df["d"], df["one"] = df.date.map(m_of), df.dept_id.map(d_of), 1
    return df

a, i, b, bed = prep("fact_appointments"), prep("fact_admissions"), prep("fact_bills"), prep("fact_beds")
a["ns"], a["done"], a["rated"] = (a.status == "No-Show") * 1, (a.status == "Completed") * 1, a.rating.notna() * 1
a["l"], a["h"] = a.lead_group.map({n: k for k, n in enumerate(lead)}), a.appointment_hour - 9
a["doc"] = a.doctor_id.map({n: k for k, n in enumerate(docs.doctor_id)})
i = i.merge(pat[["patient_id", "gender", "age_group", "chronic_conditions"]])
dx = i.diagnosis.value_counts().index.tolist()
i["dx"], i["ag"], i["g"] = i.diagnosis.map({n: k for k, n in enumerate(dx)}), i.age_group.map({n: k for k, n in enumerate(ages)}), (i.gender == "Male") * 1
i["out"], i["em"], i["base"] = i.discharge_date.notna() * 1, (i.admission_type == "Emergency") * 1, i.readmitted_30d.notna() * 1
b = b.merge(pat[["patient_id", "insurance_type"]])
c = b[b.insurance_type.isin(insur)].copy()
c["k"] = c.insurance_type.map({n: k for k, n in enumerate(insur)})
c["ap"], c["rj"], c["pe"] = [(c.claim_status == s) * 1 for s in ("Approved", "Rejected", "Pending")]
model = read("no_show_model_results")
doc_year = a[a.done == 1].assign(y=lambda x: (x.m >= 12) * 1).groupby(["doc", "y"]).agg(v=("done", "sum"), w=("wait_minutes", "sum"), r=("rating", "sum"), n=("rated", "sum"))

data = {
    "months": cal.drop_duplicates("month_sort").month_year.tolist(), "depts": dep.dept_name.tolist(), "lead": lead, "ages": ages, "ins": insur, "dx": dx,
    "opd": cube(a, [], n="one", ns="ns", done="done", wait="wait_minutes", fee="fee_paid"),
    "lead_": cube(a, [("l", 5)], n="one", ns="ns"), "hour": cube(a, [("h", 10)], done="done", wait="wait_minutes"),
    "ipd": cube(i, [], n="one", em="em", out="out", stay="stay_days", base="base", back="readmitted_30d"),
    "dxs": cube(i, [("dx", len(dx))], n="one"), "chron": cube(i, [("chronic_conditions", 5)], base="base", back="readmitted_30d"),
    "age": cube(i, [("ag", 6), ("g", 2)], n="one"), "bill": cube(b, [], amt="total_amount"),
    "claim": cube(c, [("k", 3)], ap="ap", rj="rj", pe="pe"), "beds": cube(bed, [], used="beds_used", avail="beds_available"),
    "docs": [[r.doctor_name, d_of[dep.dept_id[dep.dept_name == r.doctor_department].iat[0]],
              [[int(v) for v in doc_year.loc[(k, y)]] if (k, y) in doc_year.index else [0, 0, 0, 0] for y in (0, 1)]] for k, r in enumerate(docs.itertuples())],
    "model": {"rate": (model.no_show_rate * 100).round(1).tolist(), "group": model.risk_group.tolist(), "auc": float(model.test_auc[0]), "top": float(model.share_of_no_shows_in_top_20[0])},
}
html = (ROOT / "scripts" / "dashboard_template.html").read_text(encoding="utf-8")
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "index.html").write_text(html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))), encoding="utf-8")
print("Saved docs/index.html")
