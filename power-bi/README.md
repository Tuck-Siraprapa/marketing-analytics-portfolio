# Term-deposit outreach in Power BI

The model's highest-scoring 10% subscribed at **41.3%**, compared with **11.7%** across held-out bank customers.

[Download the published Power BI report and semantic model](bank-outreach-power-bi.zip)

![Browser preview of the Power BI work sample showing 41.3% versus 11.7% subscription rates](report-preview.jpg)

Extract the archive and open **BankOutreach.pbip** in Power BI Desktop.

The Python model used public bank marketing data. It excluded completed call duration when ranking prospects and achieved a held-out ROC-AUC of **0.728**. The Power BI report uses the case-study aggregates to compare the ranking results and explore pilot economics.

At an assumed 2.3 percentage-point increase in funded deposits and THB 1,000 contribution per additional deposit, a pilot would break even at THB 23 per contact. A randomized outreach and no-contact comparison would estimate the actual lift.

Source data by S. Moro, P. Rita, and P. Cortez. [UCI Bank Marketing dataset](https://archive.ics.uci.edu/dataset/222/bank+marketing) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
