"""Step 4 - Predict which booked patients will miss their visit (no-show).

Trained on Dec 2024 - May 2026, tested on Jun - Nov 2026 (the model never sees the test months).
Output : images/10_no_show_model.png  and  powerbi/data/no_show_model_results.csv
Run    : python scripts/step4_no_show_model.py
"""
# %% Prepare the data for the model
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
IN_NOTEBOOK = "ipykernel" in sys.modules
if not IN_NOTEBOOK:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.compose import make_column_transformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path(".")
CLEAN = ROOT / "data" / "clean"
a = pd.read_csv(CLEAN / "appointments.csv", parse_dates=["booked_date", "appointment_date"])
a = a.merge(pd.read_csv(CLEAN / "doctors.csv")[["doctor_id", "dept_id"]])
a = a.merge(pd.read_csv(CLEAN / "patients.csv")[["patient_id", "age", "insurance_type", "chronic_conditions"]])
a["no_show"] = (a.status == "No-Show").astype(int)
a["lead_days"] = (a.appointment_date - a.booked_date).dt.days
a["weekday"] = a.appointment_date.dt.dayofweek

# History before this visit: only earlier dates are used, so the model cannot "see the future"
day = a.groupby(["patient_id", "appointment_date"]).agg(n=("no_show", "size"), miss=("no_show", "sum")).reset_index()
day["past_visits"] = day.groupby("patient_id").n.cumsum() - day.n
day["past_no_shows"] = day.groupby("patient_id").miss.cumsum() - day.miss
a = a.merge(day[["patient_id", "appointment_date", "past_visits", "past_no_shows"]])

# Walk-in patients are already in the hospital, and cancelled visits are not no-shows
m = a[(a.booking_channel != "Walk-in") & (a.status != "Cancelled")].sort_values("appointment_id")
num = ["lead_days", "sms_reminder", "age", "chronic_conditions", "past_visits", "past_no_shows", "appointment_hour"]
cat = ["booking_channel", "visit_type", "insurance_type", "dept_id", "weekday"]
train, test = m[m.appointment_date < "2026-06-01"], m[m.appointment_date >= "2026-06-01"]
print(f"Train: {len(train):,} visits, {train.no_show.mean():.1%} missed | Test: {len(test):,} visits, {test.no_show.mean():.1%} missed")

# %% Train two models and compare them on the test months
def columns():
    return make_column_transformer((StandardScaler(), num), (OneHotEncoder(handle_unknown="ignore"), cat))

models = {"Logistic Regression": make_pipeline(columns(), LogisticRegression(max_iter=1000)),
          "Random Forest": make_pipeline(columns(), RandomForestClassifier(300, min_samples_leaf=25, random_state=42, n_jobs=-1))}
auc = {}
for name, model in models.items():
    model.fit(train[num + cat], train.no_show)
    auc[name] = roc_auc_score(test.no_show, model.predict_proba(test[num + cat])[:, 1])
    print(f"{name:20s} test AUC = {auc[name]:.3f}   (0.5 = guessing, 1.0 = perfect)")
best = max(auc, key=auc.get)
print("Best model:", best)

# %% How useful is it? Call the riskiest 20% of patients
t = test.assign(risk=models[best].predict_proba(test[num + cat])[:, 1]).sort_values("risk", ascending=False)
cut = int(len(t) * .2)
found = t.no_show.head(cut).sum() / t.no_show.sum()
print(f"Calling the riskiest 20% ({cut:,} patients) reaches {found:.0%} of all no-shows")
t["risk_group"] = pd.qcut(t.risk.rank(method="first"), 5, labels=["Lowest 20%", "Low", "Medium", "High", "Highest 20%"])
g = t.groupby("risk_group", observed=True).no_show.agg(["size", "mean"])

fig, ax = plt.subplots(figsize=(7.5, 4))
ax.bar(range(5), g["mean"] * 100, width=.55, color=["#b6d5f8"] * 4 + ["#257de0"])
for i, v in enumerate(g["mean"] * 100):
    ax.text(i, v + .6, f"{v:.1f}%", ha="center", color="#191919")
ax.set_xticks(range(5), g.index)
ax.set_yticks([])
ax.tick_params(length=0)
for s in ("left", "top", "right"):
    ax.spines[s].set_visible(False)
ax.set_title("Actual no-show rate in each predicted risk group (test months)", loc="left", fontsize=12, fontweight="bold", pad=12)
ax.set_xlabel("Risk predicted by the model")
fig.tight_layout()
(ROOT / "images").mkdir(exist_ok=True)
fig.savefig(ROOT / "images" / "10_no_show_model.png", dpi=160, bbox_inches="tight")
if not IN_NOTEBOOK:
    plt.close(fig)

res = g.reset_index().rename(columns={"size": "visits", "mean": "no_show_rate"})
res["no_show_rate"] = res.no_show_rate.round(4)
res["risk_sort"] = range(1, 6)
res["model"], res["test_auc"], res["share_of_no_shows_in_top_20"] = best, round(auc[best], 3), round(found, 3)
(ROOT / "powerbi" / "data").mkdir(parents=True, exist_ok=True)
res.to_csv(ROOT / "powerbi" / "data" / "no_show_model_results.csv", index=False, lineterminator="\n")

# %% What matters most to the model? (AUC lost when one column is shuffled)
rng = np.random.default_rng(0)
loss = {}
for col in num + cat:
    x = test[num + cat].copy()
    x[col] = rng.permutation(x[col].to_numpy())
    loss[col] = auc[best] - roc_auc_score(test.no_show, models[best].predict_proba(x)[:, 1])
print(pd.Series(loss).sort_values(ascending=False).round(4).head(6).to_string())
