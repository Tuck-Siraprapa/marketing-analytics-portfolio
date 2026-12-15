# Offer ranking and uplift modeling

These two Python notebooks compare targeting strategies with simple alternatives. Open either notebook to see the data source, method, saved results and limitations.

## [Which reward should the app show first?](mobile-offer-ranking.ipynb)

The Udacity and Starbucks rewards simulation contains 306,534 events for 17,000 members. Seven logistic regression models used 14 days of prior behavior to score offers in two later waves. The baseline ranked offers by their historical response rates. A response required a view followed by completion within 72 hours of delivery.

| Offline test | Popularity | Personalized |
| --- | ---: | ---: |
| Response ROC-AUC across 15,617 deliveries | 0.6022 | 0.7081 |
| First-choice completion among 3,366 members with two offers | 25.76% | 25.64% |

**Decision.** Keep the popularity rule pending an A/B test. Higher response ROC-AUC across members did not translate into better choices within each pair. The 95% paired bootstrap interval for the change in first-choice completion ran from −0.95 to +0.68 percentage points.

## [Should a retailer email only the top 30%?](hillstrom-uplift.ipynb)

Kevin Hillstrom’s experiment randomly assigned 64,000 customers to three groups. The men’s apparel email increased two-week purchase rates by **0.68 percentage points** over no email (95% confidence interval of 0.50 to 0.86 points).

A separate policy comparison used 21,307 held-out customers from those two groups. Both policies use the same denominator, including customers who would receive no email.

| Email policy | Estimated extra purchases per 1,000 eligible customers |
| --- | ---: |
| Email everyone | 7.29 |
| Email the top 30% by predicted uplift | 2.57 |

**Decision.** Keep broad outreach when the goal is total purchases and contact costs are low. Restricting outreach to the top 30% would cost an estimated 4.72 purchases per 1,000 eligible customers. The estimated gain per email was uncertain.

## Reproducing the analyses

Use Python 3.11 or later with NumPy 2, pandas 2.2, scikit-learn 1.8 and Matplotlib. Run each notebook from the first cell down. The opening cells link to the public data and describe how to use local copies. I reviewed the AI-assisted code and checked the results.

## Other analytics work samples

- [Term-deposit outreach in Power BI](power-bi/README.md) covers prospect ranking and the economics of a proposed outreach pilot.
- [Hotel bookings and pricing](hotel-bookings/README.md) examines daily bookings and rates with arrival-month and weekday controls.
- [Marketing experiments in SQL and Python](experiments/README.md) covers campaign measurement, mobile retention and paid search.

## Customer churn and retention

In the public IBM Telco Churn dataset (7,043 customers), **52.9%** of customers with up to six months of tenure had a churn label. A random forest reached **0.843 ROC-AUC** on 1,409 held-out customers. The top 20% of scores included **51.6%** of the observed churners in that holdout.

I proposed separate tests of early-tenure onboarding and retention offers.
