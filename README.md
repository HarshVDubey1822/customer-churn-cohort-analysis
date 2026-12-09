# Customer Churn and Cohort Analysis

**Personal practice project on public data.** Not client work and not employment. The question is the one a subscription business asks every month: which customers leave, when, and where retention effort pays.

## Problem

Churn compounds: a customer lost in month two never reaches the revenue that makes acquisition pay back. Using 7,043 customer records from a telco, this project measures churn by contract type, tenure, payment method and internet service, and puts a monthly figure on the revenue the churned customers were carrying.

## Data

- **Dataset:** IBM Telco Customer Churn, 7,043 rows and 21 columns, one row per customer.
- **Source:** `Telco-Customer-Churn.csv` in IBM's `telco-customer-churn-on-icp4d` code pattern (Apache-2.0 licensed repository); the same data is published on Kaggle as `blastchar/telco-customer-churn`.
- **Fields used:** contract, tenure in months, payment method, internet service, monthly charges, total charges, churn flag.
- **Cleaning:** `TotalCharges` arrives as text with 11 blank values; it is converted to numbers. Those rows are kept because their churn outcome is valid. Every other column was already typed.

The raw file is not committed here; `python fetch_data.py` downloads it into `data/`.

## Approach

1. Load the file, check `customerID` is unique, convert `TotalCharges` to numeric, and turn `Churn` into a 0/1 flag.
2. Cut tenure into bands (0-6, 7-12, 13-24, 25-48, 49-72 months) and compute the churn rate in each.
3. Build a retention curve per contract type: for every month m, the share of that group whose tenure is at least m. This is a cross-section of the tenure column, not a tracked cohort, and Limits says so.
4. Add up the monthly charges of the customers who churned, which is the recurring revenue already lost.
5. Run the same aggregations in SQL (`queries.sql`, including a recursive CTE for the retention curve) and compare them with the pandas results. The script fails if they disagree; all 6 checks pass.

## Findings

- **Churn rate: 26.5%.** 1,869 of 7,043 customers left.
- **Contract type is the biggest split.** Month-to-month churns at 42.7% (1,655 of 3,875), two-year at 2.8% (48 of 1,695): 15 times the rate.
- **The first months decide.** Customers in their first six months churn at 52.9% (784 of 1,481); those past four years at 9.5% (213 of 2,239).
- **Retention curves separate early.** Half of the month-to-month base is gone by month 13; the two-year group is still above half at month 65. Median tenure is 12 months for month-to-month against 64 for two-year.
- **Payment method tracks churn closely.** Electronic check customers churn at 45.3% (1,071 of 2,365); Credit card (automatic) at 15.2% (232 of 1,522).
- **Internet service:** Fiber optic churns at 41.9% (1,297 of 3,096), against 7.4% for No.
- **Money already lost:** the churned customers carried 139,131 in monthly charges, about 1,669,570 a year, against 456,117 of monthly charges across the whole base.

## Limits

- **No dates.** The file is one snapshot per customer. There is no signup date, no exit date and no monthly history, so the retention curve is the tenure distribution at the snapshot, not a cohort followed over time.
- **No acquisition cost and no margin.** Revenue at risk is monthly charges, not profit, and the project does not claim a payback period.
- **Churn is a label, not a cause.** Month-to-month contracts, electronic check payments and fibre customers churn more, but these features overlap: fibre customers are more likely to be on month-to-month contracts. This analysis does not separate those effects.
- **One company, 7,043 customers, no market context.** The rates describe this file, not the industry.
- **11 rows had a blank `TotalCharges`.** They are kept, and nothing in the findings depends on that column.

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
