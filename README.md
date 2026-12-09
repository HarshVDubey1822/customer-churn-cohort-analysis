# Customer Churn and Cohort Analysis

Personal practice project on public data. Not client work, not employment.

The file has 7,043 telco customers in it and 1,869 of them left: 26.5% churn. Everything below is me pulling that number apart by contract, tenure, payment method and internet service, and putting a monthly figure on what the churned customers were paying.

## Where churn sits

Contract type splits the file harder than anything else. Month-to-month churns at 42.7% (1,655 of 3,875). Two-year churns at 2.8% (48 of 1,695). That's 15 times the rate, on the same customers, same product.

Tenure does most of the rest. Customers in their first six months churn at 52.9% (784 of 1,481); customers past four years at 9.5% (213 of 2,239).

I also drew a retention curve per contract type: for each month m, the share of the group whose tenure is at least m. Half the month-to-month base is gone by month 13. The two-year group is still above half at month 65. Median tenure is 12 months against 64.

Payment method moves with churn too. Electronic check customers churn at 45.3% (1,071 of 2,365). Credit card (automatic) at 15.2% (232 of 1,522). Internet service splits it as well: Fiber optic 41.9% (1,297 of 3,096), against 7.4% for No.

Money already gone: the churned customers carried 139,131 in monthly charges, about 1,669,570 a year. The whole base carries 456,117 a month.

## The data

IBM Telco Customer Churn, 7,043 rows and 21 columns, one row per customer. `Telco-Customer-Churn.csv` from IBM's `telco-customer-churn-on-icp4d` code pattern (Apache-2.0 repository); the same data is on Kaggle as `blastchar/telco-customer-churn`.

I used contract, tenure in months, payment method, internet service, monthly charges, total charges and the churn flag. `TotalCharges` arrives as text with 11 blank values, so I converted it to numbers and kept those rows, since their churn outcome is still valid. Every other column was already typed.

`python fetch_data.py` downloads the raw file into `data/`. The CSV isn't committed.

## How I got there

1. Loaded the file, checked `customerID` is unique, converted `TotalCharges`, turned `Churn` into a 0/1 flag.
2. Cut tenure into bands (0-6, 7-12, 13-24, 25-48, 49-72 months) and computed churn in each.
3. Built the retention curve described above.
4. Added up monthly charges for the churned customers.
5. Ran the same aggregations in SQL (`queries.sql`, including a recursive CTE for the retention curve) and compared them with pandas row by row. The script fails on a mismatch. All 6 checks pass.

## Files and how to run it

`analysis.py` does the cleaning, the numbers, the four charts, the dashboard, and writes this README from `outputs/metrics.json`. `queries.sql` has the seven queries behind the findings. `dashboard.html` embeds Chart.js so it opens offline; the contract and internet-service filters recompute the four tiles and four charts in the browser. `explainer.md` is a 150-word walkthrough.

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib.

## Where this is weak

No dates anywhere. One snapshot per customer, no signup date, no exit date, no monthly history. So the retention curve is the tenure distribution at the snapshot, not a cohort I followed over time. The word "cohort" in the title is the honest label for the shape, not a claim about tracking.

No acquisition cost and no margin. Revenue at risk is monthly charges, not profit, and I don't claim a payback period.

Churn here is a label, not a cause. Month-to-month contracts, electronic check and fibre all travel with churn, and they overlap: fibre customers are more likely to be on month-to-month contracts in the first place. Nothing in this file separates those effects.

One company, 7,043 customers, no market context. The rates describe this file, not the industry.

11 rows had a blank `TotalCharges`. I kept them, and nothing in the findings depends on that column.
