# DataLensAPT

Profile pandas tables and measure churn without counting customers twice. Python 3.10+. MIT licensed.

## Try the synthetic example
From the unzipped project folder, run `python -m pip install .` and then run this Python snippet from the same folder.

```python
import pandas as pd
import datalensapt as dl

df = pd.read_csv("examples/trials.csv")
print(dl.churn_analysis(df, group="channel", event="lost", customer="id"))
print(dl.generate_report(df, "trial-profile.html"))
```

Referral has one loss among two customers (50%). Search has one among three (33.3%). These small groups illustrate the calculation. They cannot establish which channel performs better.

## Reading the results

| Call | Result |
|---|---|
| data_summary(df) | Types, non-null counts and unique non-null values |
| missing_report(df) | Missing counts and percentages from 0 to 100 |
| duplicate_report(df, subset=None) | All matching rows including the first |
| outlier_report(df) | Numeric values outside 1.5 IQR fences, counted per column |
| correlation_report(df) | Pairwise Pearson correlations, undefined for constant columns |
| churn_analysis(df, group, event, customer) | Group totals, event counts and fractional rates |
| generate_report(df, path="datalensapt.html") | Writes or replaces a local HTML file and returns its path |

Use flat tables with unique string column names. Numeric checks ignore infinities. Exclude identifiers from correlations. The report includes column names and aggregate statistics, so review before sharing. For churn, use one observation per customer and numeric 0/1 events. IDs and groups are converted to trimmed text. Load IDs as strings to preserve leading zeros.

## Contributing

Run `python -m unittest discover -s tests` after installing. Include a minimal synthetic example and expected values with bug reports. Add a regression test in each fix. Never submit customer records.
