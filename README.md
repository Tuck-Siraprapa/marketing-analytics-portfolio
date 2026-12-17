# Next-month default scorecard

**Finding.** The model predicted 21.98% defaults overall against 22.12% observed. That close average hides a problem in the middle risk band. The model predicted about 245 defaults among 1,816 accounts, but 302 defaulted. Investigate this 3.16 percentage point gap and validate on a later cohort before considering lending use.

[Two-page validation memo](Credit_Scorecard_Validation_Memo.pdf) · [Scorecard code](scorecard.py) · [Independent checks](verify.py) · [Calibration by band](calibration.csv)

| Test on 9,000 accounts | Result |
|---|---:|
| ROC-AUC | 0.758 |
| Gini | 0.516 |
| KS | 0.398 |
| Brier score | 0.1403 |
| Train vs. test PSI | 0.00032 |

## Model and limits

Logistic regression uses repayment history, credit limit, bill utilization and payment amount. Fixed bins and training-only weight of evidence keep test labels out of model fitting. The score is 600 at 20:1 good-to-bad odds. Each additional 20 points doubles those odds.

The stratified random split covers one historical cohort. PSI measures similarity across splits only. It cannot demonstrate stability over time.

Increasing the odds of default by 50% changes each probability p to 1.5p / (1 + 0.5p). With NT$10,000 exposure per account and 45% loss severity, illustrative one-month loss rises from NT$8.90 million to NT$11.33 million. This is a sensitivity test outside IFRS 9.

## Reproduce

Use Python 3.12. Save the [CSV mirror](https://github.com/baopuzi/Credit_Default/blob/master/UCI_Credit_Card.csv) as UCI_Credit_Card.csv beside scorecard.py. Run these commands in that directory.

```bash
python -m pip install -r requirements.txt
python verify.py
```

The verification script runs the model, reconstructs points and probabilities, checks ranking and calibration, and recomputes the loss scenarios. It writes points.csv, information_value.csv and calibration.csv.

Data from I. Yeh (2009), [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Results are derived from the CSV mirror.

Independent case study with AI assistance. AI generated the initial code and memo. I ran the model and checked the calculations. This educational example uses public data only.
