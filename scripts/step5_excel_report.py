"""Step 5 - Build the Excel report. Every number on the report sheets is a live Excel formula.

Input  : data/clean/*.csv and powerbi/data/*.csv (made by step 3)
Output : excel/Hospital_Analytics_Report.xlsx
Run    : python scripts/step5_excel_report.py
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
CLEAN, PBI, OUT = ROOT / "data" / "clean", ROOT / "powerbi" / "data", ROOT / "excel"
OUT.mkdir(exist_ok=True)
dep = pd.read_csv(CLEAN / "departments.csv")
dname = dep.set_index("dept_id").dept_name
cal = pd.read_csv(PBI / "dim_date.csv")
month_of, year_of = cal.set_index("date").month_sort, cal.set_index("date").data_year
patients = pd.read_csv(PBI / "dim_patient.csv")
ins = patients.set_index("patient_id").insurance_type

# ------------------------------------------------------------- data for the data sheets
ad = pd.read_csv(PBI / "fact_admissions.csv")
bl = pd.read_csv(CLEAN / "bills.csv")
A = ad.merge(bl.drop(columns=["bill_id", "room_charges", "treatment_charges", "medicine_charges"]), on="admission_id", how="left")
A = pd.DataFrame({"Admission ID": A.admission_id, "Admit Date": pd.to_datetime(A.date), "Year": A.date.map(year_of), "Month": A.date.map(month_of), "Department": A.dept_id.map(dname),
    "Diagnosis": A.diagnosis, "Type": A.admission_type, "Outcome": A.outcome, "Stay Days": A.stay_days, "Readmitted 30d": A.readmitted_30d,
    "Bill Month": A.bill_date.map(month_of), "Bill Year": A.bill_date.map(year_of), "Insurance": A.patient_id.map(ins), "Bill Amount": A.total_amount,
    "Claim Status": A.claim_status, "Insurance Paid": A.insurance_paid, "Claim Pending": A.claim_pending, "Patient Paid": A.patient_paid})
ap = pd.read_csv(PBI / "fact_appointments.csv")
ap["Year"], ap["Month"], ap["Department"] = ap.date.map(year_of), ap.date.map(month_of), ap.dept_id.map(dname)
O = ap.groupby(["Year", "Month", "Department", "lead_group"]).agg(Appointments=("status", "size"), Completed=("status", lambda s: (s == "Completed").sum()),
    NoShow=("status", lambda s: (s == "No-Show").sum()), Cancelled=("status", lambda s: (s == "Cancelled").sum()), WaitTotal=("wait_minutes", "sum"),
    Fees=("fee_paid", "sum")).reset_index().rename(columns={"lead_group": "Booked Before", "NoShow": "No-Show", "WaitTotal": "Total Wait Minutes", "Fees": "Fees Collected"})
bd = pd.read_csv(PBI / "fact_beds.csv")
bd["Year"], bd["Month"], bd["Department"] = bd.date.map(year_of), bd.date.map(month_of), bd.dept_id.map(dname)
B = bd.groupby(["Year", "Month", "Department"]).agg(u=("beds_used", "sum"), a=("beds_available", "sum")).reset_index().rename(columns={"u": "Bed Days Used", "a": "Bed Days Available"})
P = patients[["patient_id", "gender", "age_group", "city", "insurance_type"]].copy()
P.columns = ["Patient ID", "Gender", "Age Group", "City", "Insurance"]
P["Age Group"] = P["Age Group"].astype(str) + " yrs"          # stops Excel reading 0-14 as a date

# ------------------------------------------------------------------------------- styles
FONT = "Arial"
NAVY, PALE = "0F4A96", "EAF2FC"
thin = Side(style="thin", color="D9D9D9")
def put(ws, ref, v, bold=False, size=10, color="191919", fill=None, fmt=None, align=None, wrap=False):
    c = ws[ref]
    c.value, c.font = v, Font(name=FONT, size=size, bold=bold, color=color)
    if fill: c.fill = PatternFill("solid", fgColor=fill)
    if fmt: c.number_format = fmt
    if align or wrap: c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap)
    return c
def title(ws, text, sub):
    ws.sheet_view.showGridLines = False
    put(ws, "B2", text, True, 16, NAVY)
    put(ws, "B3", sub, color="666666")
    ws.column_dimensions["A"].width = 2
def table(ws, row, heads, rows, fmts, widths=None):
    for j, h in enumerate(heads):
        put(ws, f"{L(j + 2)}{row}", h, True, color="FFFFFF", fill=NAVY, align="left" if j == 0 else "center", wrap=True)
        if widths: ws.column_dimensions[L(j + 2)].width = widths[j]
    ws.row_dimensions[row].height = 30
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            put(ws, f"{L(j + 2)}{row + 1 + i}", v, fmt=fmts[j]).border = Border(bottom=thin)
    return row + len(rows)
def total_style(ws, row, n):
    for j in range(n):
        c = ws.cell(row, j + 2)
        c.font, c.fill = Font(name=FONT, size=10, bold=True), PatternFill("solid", fgColor=PALE)
def clean_chart(ch, name, w, h):
    ch.title, ch.width, ch.height, ch.legend, ch.roundedCorners = name, w, h, None, False
    ch.title.overlay = False
    ch.x_axis.delete = ch.y_axis.delete = False
    for s in ch.series:
        s.graphicalProperties.solidFill = "257DE0"
        s.graphicalProperties.line.solidFill = "257DE0"

wb = Workbook()
S, M, D, X, I, Q = [wb.active if i == 0 else wb.create_sheet() for i in range(6)]
for ws, n in zip((S, M, D, X, I, Q), ("Summary", "Monthly", "Departments", "Diagnoses", "Insurance", "Patients")):
    ws.title = n
ref = {}
for name, df in (("Data_Admissions", A), ("Data_OPD", O), ("Data_Beds", B), ("Data_Patients", P)):
    ws = wb.create_sheet(name)
    df = df.astype(object).where(df.notna(), None)
    ws.append(list(df.columns))
    for r in df.itertuples(index=False):
        ws.append(list(r))
    for j, c in enumerate(df.columns):
        cell = ws.cell(1, j + 1)
        cell.font, cell.fill = Font(name=FONT, bold=True, color="FFFFFF"), PatternFill("solid", fgColor=NAVY)
        ws.column_dimensions[L(j + 1)].width = max(12, min(26, len(c) + 4))
        ref[name[5:], c] = f"{name}!${L(j + 1)}$2:${L(j + 1)}${len(df) + 1}"
    if name == "Data_Admissions":
        for row in range(2, len(df) + 2):
            ws.cell(row, 2).number_format = "dd-mmm-yyyy"
    ws.freeze_panes, ws.auto_filter.ref = "A2", ws.dimensions
    ws.sheet_properties.tabColor = "999999"
R = lambda t, c: ref[t, c]
INR, NUM, PCT = "#,##0", "#,##0", "0.0%"

# ----------------------------------------------------------------------------- Summary
title(S, "Hospital and Healthcare Data Analysis", "1 Dec 2024 to 30 Nov 2026. Year 1 = Dec 2024 to Nov 2025, Year 2 = Dec 2025 to Nov 2026. Synthetic data.")
for col, w in zip("BCDEFG", (34, 20, 4, 34, 20, 4)):
    S.column_dimensions[col].width = w
put(S, "B5", "Choose a year", True); put(S, "C5", "All", color="0000FF", fill="FFFF00", align="center")
put(S, "E5", "Choose a department", True); put(S, "F5", "All", color="0000FF", fill="FFFF00", align="center")
put(S, "B6", "Click a yellow cell and pick from its list. The 12 numbers below change.", color="666666")
v1 = DataValidation(type="list", formula1='"All,Year 1,Year 2"', allow_blank=False)
v2 = DataValidation(type="list", formula1="Departments!$K$6:$K$16", allow_blank=False)
S.add_data_validation(v1); S.add_data_validation(v2); v1.add("C5"); v2.add("F5")
yr, dp = 'IF($C$5="All","*",$C$5)', 'IF($F$5="All","*",$F$5)'
def fa(kind, extra="", col=None, year="Year"):
    base = f'{R("Admissions", year)},{yr},{R("Admissions", "Department")},{dp}{extra}'
    return f"COUNTIFS({base})" if kind == "n" else f'SUMIFS({R("Admissions", col)},{base})'
def fo(col): return f'SUMIFS({R("OPD", col)},{R("OPD", "Year")},{yr},{R("OPD", "Department")},{dp})'
def fb(col): return f'SUMIFS({R("Beds", col)},{R("Beds", "Year")},{yr},{R("Beds", "Department")},{dp})'
adm = lambda c, v: f',{R("Admissions", c)},{v}'
left = [("OPD appointments", "=" + fo("Appointments"), NUM), ("Completed visits", "=" + fo("Completed"), NUM),
        ("No-show rate", f'=IFERROR({fo("No-Show")}/{fo("Appointments")},0)', PCT), ("Average waiting time (minutes)", f'=IFERROR({fo("Total Wait Minutes")}/{fo("Completed")},0)', "0.0"),
        ("OPD fees collected (₹)", "=" + fo("Fees Collected"), INR), ("Hospital bills (₹)", "=" + fa("s", "", "Bill Amount", "Bill Year"), INR)]
right = [("Admissions", "=" + fa("n"), NUM), ("Emergency share", f'=IFERROR({fa("n", adm("Type", chr(34) + "Emergency" + chr(34)))}/{fa("n")},0)', PCT),
         ("Average stay (days)", f'=IFERROR({fa("s", "", "Stay Days")}/{fa("n", adm("Stay Days", chr(34) + ">0" + chr(34)))},0)', "0.0"),
         ("Bed occupancy", f'=IFERROR({fb("Bed Days Used")}/{fb("Bed Days Available")},0)', PCT),
         ("Readmitted within 30 days", f'=IFERROR({fa("s", "", "Readmitted 30d")}/{fa("n", adm("Readmitted 30d", chr(34) + ">=0" + chr(34)))},0)', PCT),
         ("Total revenue (₹)", "=C13+C14", INR)]
for i in range(6):
    for c1, c2, (lab, f, fmt) in (("B", "C", left[i]), ("E", "F", right[i])):
        put(S, f"{c1}{9 + i}", lab).border = Border(bottom=thin)
        put(S, f"{c2}{9 + i}", f, True, 13, fmt=fmt, align="right").border = Border(bottom=thin)
        S.row_dimensions[9 + i].height = 24
put(S, "B8", "Outpatients and money", True, color="FFFFFF", fill=NAVY); put(S, "C8", None, fill=NAVY)
put(S, "E8", "Inpatients and beds", True, color="FFFFFF", fill=NAVY); put(S, "F8", None, fill=NAVY)

# ----------------------------------------------------------------------------- Monthly
title(M, "Month by month", "Change % compares with the same month one year earlier. Dec 2024 is low because the data starts with empty beds.")
months = cal.drop_duplicates("month_sort")
rows = []
for i, (k, name) in enumerate(zip(months.month_sort, months.month_year)):
    r = 6 + i
    s = lambda t, c, m="Month": f'SUMIFS({R(t, c)},{R(t, m)},$K{r})'
    rows.append([name, "=" + s("OPD", "Appointments"), f'=IFERROR({s("OPD", "No-Show")}/C{r},0)', f'=COUNTIFS({R("Admissions", "Month")},$K{r})',
                 f'=IFERROR({s("Beds", "Bed Days Used")}/{s("Beds", "Bed Days Available")},0)', "=" + s("OPD", "Fees Collected"), "=" + s("Admissions", "Bill Amount", "Bill Month"),
                 f"=G{r}+H{r}", f"=I{r}/I{r - 12}-1" if i >= 12 else None, k])
end = table(M, 5, ["Month", "OPD appointments", "No-show rate", "Admissions", "Bed occupancy", "OPD fees (₹)", "Hospital bills (₹)", "Total revenue (₹)", "Revenue change", "Month code"], rows,
            [None, NUM, PCT, NUM, PCT, INR, INR, INR, '+0.0%;-0.0%;0.0%', "0"], [14, 14, 12, 12, 12, 15, 17, 17, 12, 11])
t = end + 1
table_row = ["Total", f"=SUM(C6:C{end})", f'=SUM({R("OPD", "No-Show")})/C{t}', f"=SUM(E6:E{end})", f'=SUM({R("Beds", "Bed Days Used")})/SUM({R("Beds", "Bed Days Available")})',
             f"=SUM(G6:G{end})", f"=SUM(H6:H{end})", f"=SUM(I6:I{end})"]
for j, (v, f) in enumerate(zip(table_row, [None, NUM, PCT, NUM, PCT, INR, INR, INR])):
    put(M, f"{L(j + 2)}{t}", v, fmt=f)
total_style(M, t, 10)
M.freeze_panes = "C6"
for j, (col, nm) in enumerate(((3, "OPD appointments"), (5, "Hospital admissions"), (9, "Total revenue (₹)"))):
    ch = LineChart()
    ch.add_data(Reference(M, min_col=col, min_row=6, max_row=end)); ch.set_categories(Reference(M, min_col=2, min_row=6, max_row=end))
    clean_chart(ch, nm, 17, 7)
    ch.series[0].smooth = False
    ch.series[0].graphicalProperties.line.width = 25000
    ch.y_axis.scaling.min, ch.y_axis.number_format, ch.x_axis.tickLblSkip = 0, NUM, 3
    M.add_chart(ch, f"M{5 + j * 15}")

# ------------------------------------------------------------------------- Departments
title(D, "Department scorecard", "Both years together.")
rows = []
for i, r0 in enumerate(dep.itertuples()):
    r = 6 + i
    a = lambda extra="": f'COUNTIFS({R("Admissions", "Department")},$B{r}{extra})'
    s = lambda tt, c: f'SUMIFS({R(tt, c)},{R(tt, "Department")},$B{r})'
    rows.append([r0.dept_name, "=" + s("OPD", "Appointments"), f'={s("OPD", "Total Wait Minutes")}/{s("OPD", "Completed")}', "=" + a(),
                 f'={s("Admissions", "Stay Days")}/{a(adm("Stay Days", chr(34) + ">0" + chr(34)))}', f'={s("Beds", "Bed Days Used")}/{s("Beds", "Bed Days Available")}',
                 f'={s("Admissions", "Readmitted 30d")}/{a(adm("Readmitted 30d", chr(34) + ">=0" + chr(34)))}', f'={s("Admissions", "Bill Amount")}+{s("OPD", "Fees Collected")}'])
end = table(D, 5, ["Department", "OPD appointments", "Average wait (min)", "Admissions", "Average stay (days)", "Bed occupancy", "Readmitted in 30 days", "Revenue (₹)"], rows,
            [None, NUM, "0.0", NUM, "0.0", PCT, PCT, INR], [27, 14, 12, 12, 12, 12, 13, 17])
t = end + 1
for j, (v, f) in enumerate(zip(["Hospital", f"=SUM(C6:C{end})", f'=SUM({R("OPD", "Total Wait Minutes")})/SUM({R("OPD", "Completed")})', f"=SUM(E6:E{end})", f'=AVERAGE({R("Admissions", "Stay Days")})',
        f'=SUM({R("Beds", "Bed Days Used")})/SUM({R("Beds", "Bed Days Available")})', f'=AVERAGE({R("Admissions", "Readmitted 30d")})', f"=SUM(I6:I{end})"], [None, NUM, "0.0", NUM, "0.0", PCT, PCT, INR])):
    put(D, f"{L(j + 2)}{t}", v, fmt=f)
total_style(D, t, 8)
for col in "DGHI":
    D.conditional_formatting.add(f"{col}6:{col}{end}", DataBarRule("num", 0, "max", color="9DC8F7"))
put(D, "K5", "List for the Summary menu", color="999999")
for i, n in enumerate(["All"] + list(dep.dept_name)):
    put(D, f"K{6 + i}", n, color="999999")
D.column_dimensions["K"].width = 27
for j, (col, nm, f) in enumerate(((9, "Revenue by department (₹)", NUM), (8, "Readmitted within 30 days", "0%"))):
    ch = BarChart(); ch.type, ch.gapWidth = "bar", 60
    ch.add_data(Reference(D, min_col=col, min_row=6, max_row=end)); ch.set_categories(Reference(D, min_col=2, min_row=6, max_row=end))
    clean_chart(ch, nm, 14 + j, 9)
    ch.x_axis.scaling.orientation, ch.y_axis.number_format, ch.y_axis.scaling.min = "maxMin", f, 0
    D.add_chart(ch, f"{'BG'[j]}19")

# --------------------------------------------------------------------------- Diagnoses
title(X, "Diagnoses", "Sorted by number of admissions, both years together.")
order = A.Diagnosis.value_counts()
rows = []
for i, dx in enumerate(order.index):
    r = 6 + i
    k = f'{R("Admissions", "Diagnosis")},$B{r}'
    rows.append([dx, A.loc[A.Diagnosis == dx, "Department"].iat[0], f"=COUNTIFS({k})", f"=D{r}/SUM($D$6:$D${5 + len(order)})", f'=AVERAGEIFS({R("Admissions", "Stay Days")},{k})',
                 f'=AVERAGEIFS({R("Admissions", "Bill Amount")},{k})', f'=COUNTIFS({k}{adm("Outcome", chr(34) + "Deceased" + chr(34))})/COUNTIFS({k}{adm("Stay Days", chr(34) + ">0" + chr(34))})',
                 f'=AVERAGEIFS({R("Admissions", "Readmitted 30d")},{k})'])
end = table(X, 5, ["Diagnosis", "Department", "Admissions", "Share", "Average stay (days)", "Average bill (₹)", "Death rate", "Readmitted in 30 days"], rows,
            [None, None, NUM, PCT, "0.0", INR, "0.0%", PCT], [27, 27, 12, 10, 12, 14, 11, 13])
X.freeze_panes = "C6"
for col in "DGI":
    X.conditional_formatting.add(f"{col}6:{col}{end}", DataBarRule("num", 0, "max", color="9DC8F7"))

# --------------------------------------------------------------------------- Insurance
title(I, "Insurance claims and who pays", "Rejection rate = rejected / (approved + rejected). Pending claims are not counted in it.")
rows = []
for i, n in enumerate(["Ayushman Bharat (PM-JAY)", "Private Insurance", "CGHS / ESI", "Self-Pay"]):
    r = 6 + i
    k = f'{R("Admissions", "Insurance")},$B{r}'
    cs = lambda v: f'=COUNTIFS({k}{adm("Claim Status", chr(34) + v + chr(34))})'
    ss = lambda c: f'SUMIFS({R("Admissions", c)},{k})'
    rows.append([n, "=" + ss("Bill Amount"), cs("Approved"), cs("Rejected"), cs("Pending"), f'=IF(D{r}+E{r}=0,"No claims",E{r}/(D{r}+E{r}))', f'={ss("Insurance Paid")}/C{r}',
                 f'={ss("Claim Pending")}/C{r}', f'={ss("Patient Paid")}/C{r}', "=" + ss("Claim Pending")])
end = table(I, 5, ["Insurance type", "Total billed (₹)", "Approved", "Rejected", "Pending", "Rejection rate", "Paid by insurance", "Pending", "Paid by patient", "Money pending (₹)"], rows,
            [None, INR, NUM, NUM, NUM, PCT, PCT, PCT, PCT, INR], [27, 17, 11, 11, 11, 12, 12, 11, 12, 16])
t = end + 1
for j, (v, f) in enumerate(zip(["All patients", f"=SUM(C6:C{end})", f"=SUM(D6:D{end})", f"=SUM(E6:E{end})", f"=SUM(F6:F{end})", f"=E{t}/(D{t}+E{t})", f'=SUM({R("Admissions", "Insurance Paid")})/C{t}',
        f"=K{t}/C{t}", f'=SUM({R("Admissions", "Patient Paid")})/C{t}', f"=SUM(K6:K{end})"], [None, INR, NUM, NUM, NUM, PCT, PCT, PCT, PCT, INR])):
    put(I, f"{L(j + 2)}{t}", v, fmt=f)
total_style(I, t, 10)
for r in range(6, t + 1):
    I[f"G{r}"].alignment = Alignment(horizontal="right")

# ---------------------------------------------------------------------------- Patients
title(Q, "Registered patients", "Counted from the patient list.")
rows = []
for i, n in enumerate(["0-14 yrs", "15-29 yrs", "30-44 yrs", "45-59 yrs", "60-74 yrs", "75+ yrs"]):
    r = 6 + i
    c = lambda s: f'=COUNTIFS({R("Patients", "Age Group")},$B{r},{R("Patients", "Gender")},"{s}")'
    rows.append([n, c("Female"), c("Male"), f"=C{r}+D{r}", f"=E{r}/$E$12"])
table(Q, 5, ["Age group", "Female", "Male", "Total", "Share"], rows, [None, NUM, NUM, NUM, PCT], [24, 12, 12, 12, 12])
for j, (v, f) in enumerate(zip(["All ages", "=SUM(C6:C11)", "=SUM(D6:D11)", "=SUM(E6:E11)", "=SUM(F6:F11)"], [None, NUM, NUM, NUM, PCT])):
    put(Q, f"{L(j + 2)}12", v, fmt=f)
total_style(Q, 12, 5)
rows = [[c, f'=COUNTIFS({R("Patients", "City")},$B{16 + i})', f"=C{16 + i}/$E$12"] for i, c in enumerate(P.City.value_counts().index)]
table(Q, 15, ["City", "Patients", "Share"], rows, [None, NUM, PCT])

for ws in (S, M, D, X, I, Q):
    ws.sheet_properties.tabColor = "257DE0"
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT / "Hospital_Analytics_Report.xlsx")
print("Saved excel/Hospital_Analytics_Report.xlsx")
