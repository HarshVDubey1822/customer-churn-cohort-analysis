# Explainer: customer churn and cohort analysis

*Spoken walkthrough, 145 words.*

This is a public telco churn dataset: 7,043 customers, and 26.5% of them left, which is 1,869 people. The question was who leaves and when, because that is where a retention budget does the most good.

The clearest split is the contract. Month-to-month customers churn at 42.7%, two-year customers at 2.8%. The second split is time: in the first six months churn runs at 52.9%, and past four years it falls to 9.5%. Half the month-to-month base is gone by month 13.

The churned customers were carrying 139,131 of monthly charges, about 1,669,570 a year.

What I would not say is that any of this causes churn. Contract, payment method and internet service overlap heavily in this file, so the next step would be a model that separates them. The data is one snapshot, so the retention curve comes from tenure, not from tracked cohorts.
