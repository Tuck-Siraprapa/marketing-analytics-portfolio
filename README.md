# Customer analytics and machine learning

These projects ask when a model changes a decision. Each example uses public or simulated data and explains the comparison behind the recommendation.

## Travel and marketplace operations

- [Hotel pricing in Portugal](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/work-samples/hotel-bookings/README.md) · In 34,782 online travel agency bookings, the relationship between rates and completed bookings was inconclusive. I would test a rate change before rolling it out.
- [Olist pickup alerts](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/olist-delivery-alerts/Olist.md) · In a 727-day replay, skipping the wait for urgent orders flagged 77 more late deliveries by the promised date, adding 0.17 reviews per day.

## Which customers should receive a call?

[Term-deposit targeting and Power BI report](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/work-samples/power-bi/README.md) · UCI Bank Marketing

The top 10% of prospects by score had a subscription rate of **41.3%**, compared with **11.7%** across the full test set. The model excluded call duration because it would be unknown at decision time. A randomized call versus no-call pilot would measure how many extra deposits the outreach generates.

## Which offer should appear first?

[Mobile offer ranking notebook](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/offer-personalization/mobile-offer-ranking.ipynb) · Udacity and Starbucks rewards simulation

Personalization improved response ROC-AUC from **0.602 to 0.708** across 15,617 later deliveries. For 3,366 members with two offers, first-choice completion was nearly unchanged. I would keep the popularity rule until a randomized test shows that changing the order helps.

## Should a retailer email only the top 30%?

[Uplift modeling notebook](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/offer-personalization/hillstrom-uplift.ipynb) · Hillstrom randomized email experiment

For every 1,000 eligible customers, the holdout estimates suggest **7.29 extra purchases** from emailing everyone and **2.57** from emailing the top 30% by predicted uplift. When contact costs are low and the goal is total purchases, I would keep the full audience.

Both notebooks include data sources, setup instructions and results. I reviewed the AI-assisted code and checked the outputs.

## More work samples

- [Customer churn and marketing analytics](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/work-samples/README.md) includes a churn model evaluated on IBM Telco data, SQL experiments and hotel pricing analysis.
- [Thai and English refund policy checks](https://github.com/Tuck-Siraprapa/marketing-analytics-portfolio/blob/bilingual-policy-validation/policy-validation/README.md) covers 24 simulated scenarios in both languages. The check withheld all 17 unsupported drafts and three valid ones. I would keep a person responsible for the final reply.
