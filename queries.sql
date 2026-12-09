-- Telco churn: the queries behind every figure in the README.
-- Run by analysis.py against a SQLite copy of the raw CSV; results are checked
-- against the pandas output in the same script.

-- @query: overall
SELECT COUNT(*) AS customers,
       SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) AS churned,
       ROUND(100.0 * SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS churn_pct
FROM customers;

-- @query: by_contract
SELECT "Contract" AS contract,
       COUNT(*) AS customers,
       SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) AS churned,
       ROUND(100.0 * SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS churn_pct,
       ROUND(AVG("tenure"), 1) AS avg_tenure_months
FROM customers
GROUP BY "Contract"
ORDER BY churn_pct DESC;

-- @query: by_tenure_band
WITH tagged AS (
  SELECT "Churn" AS churn,
         CASE WHEN "tenure" <= 6  THEN '0-6 mo'
              WHEN "tenure" <= 12 THEN '7-12 mo'
              WHEN "tenure" <= 24 THEN '13-24 mo'
              WHEN "tenure" <= 48 THEN '25-48 mo'
              ELSE '49-72 mo' END AS tenure_band
  FROM customers
)
SELECT tenure_band,
       COUNT(*) AS customers,
       SUM(CASE WHEN churn = 'Yes' THEN 1 ELSE 0 END) AS churned,
       ROUND(100.0 * SUM(CASE WHEN churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS churn_pct
FROM tagged
GROUP BY tenure_band
ORDER BY tenure_band;

-- @query: by_payment_method
SELECT "PaymentMethod" AS payment_method,
       COUNT(*) AS customers,
       SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) AS churned,
       ROUND(100.0 * SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS churn_pct
FROM customers
GROUP BY "PaymentMethod"
ORDER BY churn_pct DESC;

-- @query: by_internet_service
SELECT "InternetService" AS internet_service,
       COUNT(*) AS customers,
       SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) AS churned,
       ROUND(100.0 * SUM(CASE WHEN "Churn" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS churn_pct
FROM customers
GROUP BY "InternetService"
ORDER BY churn_pct DESC;

-- @query: monthly_revenue_at_risk
SELECT ROUND(SUM("MonthlyCharges"), 2) AS monthly_charges_churned,
       ROUND(SUM("MonthlyCharges") * 12, 2) AS annualised_charges_churned,
       COUNT(*) AS churned
FROM customers
WHERE "Churn" = 'Yes';

-- @query: retention_curve
-- Share of each contract group still a customer at m months of tenure.
WITH RECURSIVE months(m) AS (
  SELECT 0
  UNION ALL
  SELECT m + 1 FROM months WHERE m < 72
),
totals AS (
  SELECT "Contract" AS contract, COUNT(*) AS customers FROM customers GROUP BY "Contract"
)
SELECT months.m AS months_tenure,
       c."Contract" AS contract,
       COUNT(*) AS still_active,
       t.customers,
       ROUND(100.0 * COUNT(*) / t.customers, 2) AS pct_active
FROM months
JOIN customers c ON c."tenure" >= months.m
JOIN totals t ON t.contract = c."Contract"
GROUP BY months.m, c."Contract"
ORDER BY c."Contract", months.m;
