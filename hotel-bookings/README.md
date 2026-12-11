# Hotel bookings and pricing

I analyzed daily completed bookings and booked nightly rates in the public Hotel booking demand dataset. The comparable sample contained 34,782 online travel agency reservations from two Portuguese hotels, with arrivals from July 2015 to August 2017.

## Method and result

I modeled completed bookings per hotel and arrival day against the median booked rate, accounting for each hotel's year and month and the arrival weekday. The pooled Poisson regression used 1,577 hotel-days and confidence intervals clustered by hotel and month.

A 10% higher booked nightly rate was associated with **0.15% more completed bookings per arrival day**. The 95% confidence interval ranged from **3.1% fewer to 3.5% more**. The data permit both directions, so a price decision would need a stronger test.

The sample contains people who made a reservation. Unobserved demand, availability and guest mix could influence both booked rates and booking volume. The estimates describe an association in the observed bookings.

## Data

Nuno Antonio, Ana de Almeida and Luís Nunes, *Hotel booking demand datasets* (2019). [Study and data dictionary](https://pmc.ncbi.nlm.nih.gov/articles/PMC6297060/) · [Public reservations used in the analysis](https://github.com/rfordatascience/tidytuesday/blob/main/data/2020/2020-02-11/hotels.csv).

Independent Python work sample prepared with AI assistance.
