"""Customer Churn and Cohort Analysis.

Personal practice project on public data (IBM Telco Customer Churn).
Run:  python fetch_data.py && python analysis.py
Writes: charts/*.png, outputs/metrics.json, dashboard.html, README.md, explainer.md
"""
import json
import pathlib
import re
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dashboard import ensure_chartjs, render_dashboard

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT / "data" / "Telco-Customer-Churn.csv"
CHARTS = ROOT / "charts"
OUT = ROOT / "outputs"
for d in (CHARTS, OUT):
    d.mkdir(exist_ok=True)

INK, MUTED, GRID = "#1c2128", "#6b7280", "#e6e9ee"
ACCENT, ACCENT2, GREY = "#1f6f6b", "#c2703d", "#b8bec9"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "figure.dpi": 150, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": "#4a5057", "ytick.color": "#4a5057",
    "axes.edgecolor": "#c9ced6", "font.size": 10,
})
TEN_ORDER = ["0-6 mo", "7-12 mo", "13-24 mo", "25-48 mo", "49-72 mo"]
CONTRACTS = ["Month-to-month", "One year", "Two year"]


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.xaxis.grid(False)


def note(fig, text):
    fig.text(0.005, 0.005, text, fontsize=6.8, color="#8a8f98", ha="left", va="bottom")


def save(fig, name):
    p = CHARTS / name
    fig.savefig(p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


def pct(x):
    return f"{x:.1f}%"


# ---------------------------------------------------------------- load and clean
raw = pd.read_csv(RAW)
assert raw["customerID"].is_unique, "customer id is not unique"
n_rows, n_cols = raw.shape
df = raw.copy()
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
blank_total = int(df["TotalCharges"].isna().sum())
blank_total_tenure = sorted(int(t) for t in df.loc[df["TotalCharges"].isna(), "tenure"].unique())
df["churn"] = (df["Churn"] == "Yes").astype(int)
df["tenure_band"] = pd.cut(df["tenure"], [-1, 6, 12, 24, 48, 100], labels=TEN_ORDER)
assert df["tenure_band"].notna().all()


def rate_table(frame, col, order=None):
    g = frame.groupby(col, observed=True).agg(customers=("churn", "size"), churned=("churn", "sum"))
    g["churn_pct"] = (100 * g.churned / g.customers).round(1)
    return g.reindex(order) if order else g


customers = int(len(df))
churned = int(df.churn.sum())
base_rate = 100 * churned / customers

contract = rate_table(df, "Contract").sort_values("churn_pct", ascending=False)
contract["avg_tenure"] = df.groupby("Contract", observed=True)["tenure"].mean().round(1)
ten = rate_table(df, "tenure_band", TEN_ORDER)
pay = rate_table(df, "PaymentMethod").sort_values("churn_pct", ascending=False)
inet = rate_table(df, "InternetService").sort_values("churn_pct", ascending=False)

revenue_at_risk = float(df.loc[df.churn == 1, "MonthlyCharges"].sum())
monthly_total = float(df["MonthlyCharges"].sum())

months = np.arange(0, 73)
retention = {}
for c in CONTRACTS:
    sub = df[df.Contract == c]
    retention[c] = np.array([100 * (sub["tenure"] >= m).mean() for m in months])
median_tenure = {c: float(df.loc[df.Contract == c, "tenure"].median()) for c in CONTRACTS}

# ---------------------------------------------------------------- charts
fig, ax = plt.subplots(figsize=(9.2, 5.0))
c0 = contract.reset_index()
bars = ax.bar(c0["Contract"], c0["churn_pct"], color=ACCENT, width=0.55)
bars[0].set_color(ACCENT2)
for b, (_, r) in zip(bars, c0.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, r["churn_pct"] + 0.6,
            f"{r['churn_pct']:.1f}%\n{r['churned']} of {r['customers']}", ha="center", va="bottom", fontsize=9.5)
ax.axhline(base_rate, color=GREY, lw=1.2, ls="--")
ax.text(len(c0) - 0.45, base_rate + 0.8, f"overall {base_rate:.1f}%", ha="right", fontsize=8.5, color=MUTED)
ax.set_ylim(0, max(c0["churn_pct"]) * 1.35)
ax.set_ylabel("Churn rate")
ax.set_yticks([])
tidy(ax)
ratio = contract.iloc[0]["churn_pct"] / contract.iloc[-1]["churn_pct"]
ax.set_title(f"Month-to-month churns at {contract.iloc[0]['churn_pct']:.1f}%, {ratio:.0f} times the two-year rate",
             loc="left", fontsize=12.5, pad=26)
ax.text(0, 1.015, "Churn rate by contract type, with churned customers and group size", transform=ax.transAxes,
        fontsize=9.5, color=MUTED)
note(fig, "Source: IBM Telco Customer Churn, 7,043 customers. Personal practice project on public data.")
save(fig, "01-churn-by-contract.png")

fig, ax = plt.subplots(figsize=(9.6, 5.2))
colors = {"Month-to-month": ACCENT2, "One year": ACCENT, "Two year": "#5b7fa6"}
for c in CONTRACTS:
    ax.plot(months, retention[c], color=colors[c], lw=2.2,
            label=f"{c} (median tenure {median_tenure[c]:.0f} mo)")
ax.set_xlabel("Months as a customer")
ax.set_ylabel("Share still a customer")
ax.set_xlim(0, 72)
ax.set_ylim(0, 105)
ax.set_yticks([0, 25, 50, 75, 100])
ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
ax.legend(frameon=False, fontsize=9, loc="lower left")
tidy(ax)
ax.set_title("Contract type decides how long customers stay", loc="left", fontsize=13, pad=24)
ax.text(0, 1.015, "Share of each contract group still a customer at each tenure, read from the tenure column",
        transform=ax.transAxes, fontsize=9.5, color=MUTED)
note(fig, "Source: IBM Telco Customer Churn, 7,043 customers. Personal practice project on public data.")
save(fig, "02-retention-curve-by-contract.png")

fig, ax = plt.subplots(figsize=(9.2, 5.0))
t0 = ten.reset_index()
bars = ax.bar(t0["tenure_band"], t0["churn_pct"], color=ACCENT, width=0.6)
bars[0].set_color(ACCENT2)
for b, (_, r) in zip(bars, t0.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, r["churn_pct"] + 1.2,
            f"{r['churn_pct']:.1f}%\n{r['churned']} of {r['customers']}", ha="center", va="bottom", fontsize=9)
ax.set_ylabel("Churn rate")
ax.set_yticks([])
ax.set_ylim(0, max(t0["churn_pct"]) * 1.32)
ax.set_xlabel("Months as a customer")
tidy(ax)
ax.set_title(f"The first six months churn at {ten.loc['0-6 mo', 'churn_pct']:.1f}%", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Churn rate by tenure band", transform=ax.transAxes, fontsize=9.5, color=MUTED)
note(fig, "Source: IBM Telco Customer Churn, 7,043 customers. Personal practice project on public data.")
save(fig, "03-churn-by-tenure-band.png")

fig, ax = plt.subplots(figsize=(9.8, 4.8))
p0 = pay.reset_index().sort_values("churn_pct")
labels = [f"{r['PaymentMethod']}  (n={r['customers']})" for _, r in p0.iterrows()]
colors_p = [ACCENT2 if v == p0["churn_pct"].max() else ACCENT for v in p0["churn_pct"]]
bars = ax.barh(labels, p0["churn_pct"], color=colors_p, height=0.6)
for b, (_, r) in zip(bars, p0.iterrows()):
    ax.text(r["churn_pct"] + 0.5, b.get_y() + b.get_height() / 2, f"{r['churn_pct']:.1f}%", va="center", fontsize=9)
ax.axvline(base_rate, color=GREY, ls="--", lw=1.2)
ax.set_xlim(0, max(p0["churn_pct"]) * 1.18)
ax.set_xlabel("Churn rate")
ax.set_xticks([])
tidy(ax)
ax.set_title("Electronic check customers churn most, automatic payments least", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Churn rate by payment method; dashed line is the overall rate", transform=ax.transAxes,
        fontsize=9.5, color=MUTED)
note(fig, "Source: IBM Telco Customer Churn, 7,043 customers. Personal practice project on public data.")
save(fig, "04-churn-by-payment-method.png")

# ---------------------------------------------------------------- SQL check
con = sqlite3.connect(":memory:")
raw.to_sql("customers", con, index=False)
sql_text = (ROOT / "queries.sql").read_text()
blocks = dict(re.findall(r"--\s*@query:\s*(\w+)\s*\n(.*?)(?=--\s*@query:|\Z)", sql_text, re.S))
need = {"overall", "by_contract", "by_tenure_band", "by_payment_method", "by_internet_service",
        "monthly_revenue_at_risk", "retention_curve"}
assert need <= set(blocks), need - set(blocks)
q = {k: pd.read_sql(v.strip().rstrip(";"), con) for k, v in blocks.items()}
con.close()

rc = q["retention_curve"]
checkpoints = [0, 6, 12, 24, 48, 72]
sql_curve = {(row["contract"], int(row["months_tenure"])): float(row["pct_active"])
             for _, row in rc.iterrows() if int(row["months_tenure"]) in checkpoints}
py_curve = {(c, m): float(retention[c][m]) for c in CONTRACTS for m in checkpoints}

checks = {
    "overall_matches": int(q["overall"]["churned"].iloc[0]) == churned,
    "contract_rates_match": bool(np.allclose(
        q["by_contract"].set_index("contract")["churn_pct"].reindex(contract.index).astype(float),
        contract["churn_pct"].astype(float), atol=0.05)),
    "tenure_rates_match": bool(np.allclose(
        q["by_tenure_band"].set_index("tenure_band")["churn_pct"].reindex(TEN_ORDER).astype(float),
        ten["churn_pct"].astype(float), atol=0.05)),
    "payment_rates_match": bool(np.allclose(
        q["by_payment_method"].set_index("payment_method")["churn_pct"].reindex(pay.index).astype(float),
        pay["churn_pct"].astype(float), atol=0.05)),
    "revenue_at_risk_matches": bool(abs(float(q["monthly_revenue_at_risk"]["monthly_charges_churned"].iloc[0]) - revenue_at_risk) < 0.01),
    "retention_curve_matches": bool(all(abs(sql_curve[k] - py_curve[k]) < 0.01 for k in py_curve)),
}
assert all(checks.values()), checks


def table(frame):
    return [{"group": str(idx), "customers": int(row["customers"]), "churned": int(row["churned"]),
             "churn_pct": float(row["churn_pct"])} for idx, row in frame.iterrows()]


metrics = {
    "dataset": {
        "name": "IBM Telco Customer Churn",
        "rows": int(n_rows), "columns": int(n_cols),
        "source": "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv",
        "licence": "published by IBM in the Apache-2.0 licensed telco-customer-churn-on-icp4d code pattern",
        "blank_total_charges_rows": blank_total,
        "blank_total_charges_tenure_values": blank_total_tenure,
    },
    "overall": {"customers": customers, "churned": churned, "churn_pct": round(base_rate, 1),
                "monthly_revenue_at_risk": round(revenue_at_risk, 2),
                "monthly_revenue_total": round(monthly_total, 2),
                "annualised_revenue_at_risk": round(revenue_at_risk * 12, 2)},
    "by_contract": [{**row, "avg_tenure_months": float(contract.loc[row["group"], "avg_tenure"])} for row in table(contract)],
    "by_tenure_band": table(ten),
    "by_payment_method": table(pay),
    "by_internet_service": table(inet),
    "retention_curve": {c: {"median_tenure_months": median_tenure[c],
                            "pct_active": {int(m): round(float(retention[c][m]), 2) for m in checkpoints}}
                        for c in CONTRACTS},
    "sql_checks": checks,
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

# ---------------------------------------------------------------- dashboard
dims = ["Contract", "InternetService", "tenure_band", "PaymentMethod"]
df["churn_charges"] = df["MonthlyCharges"] * df["churn"]
grp = df.groupby(dims, observed=True).agg(
    n=("churn", "size"), k=("churn", "sum"), v=("MonthlyCharges", "sum"), w=("churn_charges", "sum")).reset_index()
rows = []
for _, r in grp.iterrows():
    rec = {d: str(r[d]) for d in dims}
    rec.update({"n": int(r["n"]), "k": int(r["k"]), "v": float(r["v"]), "w": float(r["w"])})
    rows.append(rec)

spec = {
    "title": "Telco churn: who stays, who leaves",
    "subtitle": ("Built from 7,043 customer records in IBM's public telco churn dataset. Filter by contract or "
                 "internet service and every tile and chart recalculates."),
    "footer": ("Source: IBM Telco Customer Churn, 7,043 rows. Personal practice project on public data, not client "
               "work. Figures match analysis.py and outputs/metrics.json."),
    "filters": [
        {"id": "contract", "label": "Contract", "field": "Contract"},
        {"id": "inet", "label": "Internet service", "field": "InternetService"},
    ],
    "kpis": [
        {"id": "cust", "label": "Customers in view", "kind": "sum_n"},
        {"id": "churn", "label": "Churned", "kind": "sum_k"},
        {"id": "rate", "label": "Churn rate", "kind": "rate"},
        {"id": "risk", "label": "Monthly charges lost", "kind": "sum_w", "hint": "monthly charges of churned customers"},
    ],
    "charts": [
        {"id": "ten", "title": "Churn rate by months as a customer", "group": "tenure_band", "kind": "rate",
         "order": TEN_ORDER, "note": "Months as a customer at the snapshot."},
        {"id": "pay", "title": "Churn rate by payment method", "group": "PaymentMethod", "kind": "rate", "rotate": 18,
         "note": "Churn rate for each payment method."},
        {"id": "inet", "title": "Churn rate by internet service", "group": "InternetService", "kind": "rate"},
        {"id": "charge", "title": "Average monthly charge", "group": "Contract", "kind": "mean",
         "note": "What the customers in view pay each month, on average."},
    ],
}
size = render_dashboard(ROOT / "dashboard.html", spec, rows, ensure_chartjs(ROOT))

# ---------------------------------------------------------------- write-up
c_top, c_low = contract.index[0], contract.index[-1]
p_top, p_low = pay.index[0], pay.index[-1]
i_top, i_low = inet.index[0], inet.index[-1]
mtm_half = int(next(m for m in months if retention["Month-to-month"][m] < 50))
two_half = int(next((m for m in months if retention["Two year"][m] < 50), 72))

readme = f"""# Customer Churn and Cohort Analysis

**Personal practice project on public data.** Not client work and not employment. The question is the one a subscription business asks every month: which customers leave, when, and where retention effort pays.

## Problem

Churn compounds: a customer lost in month two never reaches the revenue that makes acquisition pay back. Using {customers:,} customer records from a telco, this project measures churn by contract type, tenure, payment method and internet service, and puts a monthly figure on the revenue the churned customers were carrying.

## Data

- **Dataset:** IBM Telco Customer Churn, {n_rows:,} rows and {n_cols} columns, one row per customer.
- **Source:** `Telco-Customer-Churn.csv` in IBM's `telco-customer-churn-on-icp4d` code pattern (Apache-2.0 licensed repository); the same data is published on Kaggle as `blastchar/telco-customer-churn`.
- **Fields used:** contract, tenure in months, payment method, internet service, monthly charges, total charges, churn flag.
- **Cleaning:** `TotalCharges` arrives as text with {blank_total} blank values; it is converted to numbers. Those rows are kept because their churn outcome is valid. Every other column was already typed.

The raw file is not committed here; `python fetch_data.py` downloads it into `data/`.

## Approach

1. Load the file, check `customerID` is unique, convert `TotalCharges` to numeric, and turn `Churn` into a 0/1 flag.
2. Cut tenure into bands (0-6, 7-12, 13-24, 25-48, 49-72 months) and compute the churn rate in each.
3. Build a retention curve per contract type: for every month m, the share of that group whose tenure is at least m. This is a cross-section of the tenure column, not a tracked cohort, and Limits says so.
4. Add up the monthly charges of the customers who churned, which is the recurring revenue already lost.
5. Run the same aggregations in SQL (`queries.sql`, including a recursive CTE for the retention curve) and compare them with the pandas results. The script fails if they disagree; all {len(checks)} checks pass.

## Findings

- **Churn rate: {pct(base_rate)}.** {churned:,} of {customers:,} customers left.
- **Contract type is the biggest split.** Month-to-month churns at {pct(contract.loc[c_top, "churn_pct"])} ({int(contract.loc[c_top, "churned"]):,} of {int(contract.loc[c_top, "customers"]):,}), two-year at {pct(contract.loc[c_low, "churn_pct"])} ({int(contract.loc[c_low, "churned"]):,} of {int(contract.loc[c_low, "customers"]):,}): {contract.loc[c_top, "churn_pct"] / contract.loc[c_low, "churn_pct"]:.0f} times the rate.
- **The first months decide.** Customers in their first six months churn at {pct(ten.loc["0-6 mo", "churn_pct"])} ({int(ten.loc["0-6 mo", "churned"]):,} of {int(ten.loc["0-6 mo", "customers"]):,}); those past four years at {pct(ten.loc["49-72 mo", "churn_pct"])} ({int(ten.loc["49-72 mo", "churned"]):,} of {int(ten.loc["49-72 mo", "customers"]):,}).
- **Retention curves separate early.** Half of the month-to-month base is gone by month {mtm_half}; the two-year group is still above half at month {two_half}. Median tenure is {median_tenure["Month-to-month"]:.0f} months for month-to-month against {median_tenure["Two year"]:.0f} for two-year.
- **Payment method tracks churn closely.** {p_top} customers churn at {pct(pay.loc[p_top, "churn_pct"])} ({int(pay.loc[p_top, "churned"]):,} of {int(pay.loc[p_top, "customers"]):,}); {p_low} at {pct(pay.loc[p_low, "churn_pct"])} ({int(pay.loc[p_low, "churned"]):,} of {int(pay.loc[p_low, "customers"]):,}).
- **Internet service:** {i_top} churns at {pct(inet.loc[i_top, "churn_pct"])} ({int(inet.loc[i_top, "churned"]):,} of {int(inet.loc[i_top, "customers"]):,}), against {pct(inet.loc[i_low, "churn_pct"])} for {i_low}.
- **Money already lost:** the churned customers carried {revenue_at_risk:,.0f} in monthly charges, about {revenue_at_risk * 12:,.0f} a year, against {monthly_total:,.0f} of monthly charges across the whole base.

## Limits

- **No dates.** The file is one snapshot per customer. There is no signup date, no exit date and no monthly history, so the retention curve is the tenure distribution at the snapshot, not a cohort followed over time.
- **No acquisition cost and no margin.** Revenue at risk is monthly charges, not profit, and the project does not claim a payback period.
- **Churn is a label, not a cause.** Month-to-month contracts, electronic check payments and fibre customers churn more, but these features overlap: fibre customers are more likely to be on month-to-month contracts. This analysis does not separate those effects.
- **One company, {customers:,} customers, no market context.** The rates describe this file, not the industry.
- **{blank_total} rows had a blank `TotalCharges`.** They are kept, and nothing in the findings depends on that column.

## Files

| File | What it is |
| --- | --- |
| `fetch_data.py` | Downloads the raw CSV into `data/` and prints its SHA-256 |
| `analysis.py` | Cleans the data, computes every figure, draws the charts, builds the dashboard and writes this README |
| `queries.sql` | The seven SQL queries behind the findings, including the retention-curve CTE, executed and checked by `analysis.py` |
| `charts/01-churn-by-contract.png` ... `04-churn-by-payment-method.png` | The four static charts |
| `dashboard.html` | Self-contained interactive dashboard (Chart.js embedded, works offline) |
| `outputs/metrics.json` | Every number in this README, machine-readable |
| `explainer.md` | 150-word spoken walkthrough for an interview |

## Reproduce

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib. `analysis.py` stops with an assertion error if the SQL and pandas numbers disagree.

## Dashboard

`dashboard.html` embeds Chart.js, so it opens with no network. The contract and internet-service filters recompute the four tiles and four charts from the same aggregates as `outputs/metrics.json`.
"""
(ROOT / "README.md").write_text(readme)

explainer_body = (
    f"This is a public telco churn dataset: {customers:,} customers, and {pct(base_rate)} of them left, which is {churned:,} people. "
    f"The question was who leaves and when, because that is where a retention budget does the most good.\n\n"
    f"The clearest split is the contract. Month-to-month customers churn at {pct(contract.loc[c_top, 'churn_pct'])}, two-year customers at "
    f"{pct(contract.loc[c_low, 'churn_pct'])}. The second split is time: in the first six months churn runs at {pct(ten.loc['0-6 mo', 'churn_pct'])}, "
    f"and past four years it falls to {pct(ten.loc['49-72 mo', 'churn_pct'])}. Half the month-to-month base is gone by month {mtm_half}.\n\n"
    f"The churned customers were carrying {revenue_at_risk:,.0f} of monthly charges, about {revenue_at_risk * 12:,.0f} a year.\n\n"
    f"What I would not say is that any of this causes churn. Contract, payment method and internet service overlap heavily in this file, so the next "
    f"step would be a model that separates them. The data is one snapshot, so the retention curve comes from tenure, not from tracked cohorts."
)
words = len(explainer_body.split())
assert 120 <= words <= 195, words
(ROOT / "explainer.md").write_text(
    "# Explainer: customer churn and cohort analysis\n\n"
    f"*Spoken walkthrough, {words} words.*\n\n" + explainer_body + "\n")

print(json.dumps({
    "customers": customers, "churned": churned, "churn_pct": round(base_rate, 1),
    "contract": {k: float(contract.loc[k, "churn_pct"]) for k in contract.index},
    "tenure": {k: float(ten.loc[k, "churn_pct"]) for k in TEN_ORDER},
    "pay_top": [str(p_top), float(pay.loc[p_top, "churn_pct"])],
    "inet": {k: float(inet.loc[k, "churn_pct"]) for k in inet.index},
    "revenue_at_risk": round(revenue_at_risk, 2),
    "mtm_half": mtm_half, "two_half": two_half,
    "blank_total": blank_total, "blank_total_tenure": blank_total_tenure,
    "sql_checks": checks, "explainer_words": words, "dashboard_bytes": size,
}, indent=1))
