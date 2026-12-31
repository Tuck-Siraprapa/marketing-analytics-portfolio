# Group insurance sales and commission analysis

[Download the Excel dashboard](Group_Insurance_Sales.xlsx?raw=true)

This AI-assisted case study uses synthetic data for January–June 2026. All premiums, targets and commission rates are illustrative.

## Where should the sales team focus?

Written premium reached **93.8% of target**, a THB 975,000 shortfall. Broker health alone fell THB 1,035,000 short. Broker life offset THB 180,000 of the gap, while the two direct segments fell short by THB 120,000 combined.

Broker health converted 24.7% of closed quotes and renewed 77.5% of contracts due. Both rates were the lowest among the four segments. Review lost quotes and upcoming renewals first. Check client size, pricing changes, competitor offers and reasons for nonrenewal before drawing conclusions about the cause.

![Premium, conversion and renewal performance by segment and month](performance.png)

## What would a renewal condition cost?

A 4% commission on THB 14,685,000 pays THB 587,400. Only broker life cleared both the premium target and the 85% renewal threshold. Its THB 180,000 excess earns a 2% bonus of **THB 3,600**, raising total payouts to THB 591,000 (+0.6%).

Before a pilot, review incurred claims relative to earned premium and the margin after commission. The calculation holds sales constant. It cannot predict how brokers would respond.

![Commission assumptions, next steps and premium charts](commission.png)

## Reproduce the results

- **Inputs** contains 24 monthly observations across two channels and two products. Premium includes new and renewed contracts.
- **Dashboard** aggregates premium and target with SUMIF. Conversion divides total wins by closed quotes. Renewal divides renewed contracts by contracts due.
- Change the yellow cells in row 26 to test rates and the renewal floor. Set the bonus to zero or raise the floor to 90% to remove the bonus in this example. Restore the 2% bonus and 85% floor to reproduce the published case.
