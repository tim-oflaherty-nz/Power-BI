# Radiology contracts and activity

A report for a funder managing community radiology contracts. It tracks spend against contract budgets, procedure volumes and patients, invoice reconciliation, and how long patients wait between referral and report.

All data in this repository is synthetic. Providers, contracts, invoices, patients and dollar values are invented, so the figures do not describe any real service.

## Pages

| Page | What it shows |
|---|---|
| Introduction | How to use the report |
| Overview | Headline spend, volumes and patients, with a metric and date grain the user can switch |
| Provider & Contract | Budget against actual spend by provider and contract |
| Demand & Volumes | Procedures and patients over time, by modality and body site |
| Expenditure & Invoices | Spend over time and as a rolling 12 months, and invoiced totals reconciled to procedure-level spend |
| Service & Turnaround | Days from referral to report, by stage and provider |
| Provider Detail | Drill-through detail for one provider (hidden, reached by right-clicking a provider) |

## The model

A star schema with two fact tables (procedures and invoices), a generated monthly budget fact, and dimensions for date, provider, contract and procedure pricing.

Things worth a look:

- **Budget table built in DAX.** `Fact_Budget` spreads each contract's total budget across its active months with `GENERATE` and `GENERATESERIES`, so budget and actual can share the date dimension.
- **Field parameters.** `Metric`, `Date Grain` and `Period Basis` let one visual switch between spend, procedures, patients and invoiced totals, and between financial year, quarter and month.
- **Time intelligence on a July to June financial year.** The model holds year to date, financial year to date, prior year, year on year and rolling 12 month measures. The pages use prior year and rolling 12 months.
- **Inactive relationships.** Procedures relate to the date table on procedure date. `USERELATIONSHIP` switches to the filing date where invoices are reconciled.
- **Data quality handling.** `Turnaround Days (Clean)` drops negative intervals (referral dated after the report) and caps outliers at 90 days. The sample data includes a small share of these errors on purpose.

Every measure and calculated column is also saved as a `.dax` file under [DAX](DAX), grouped by subject.

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download or clone this repository.
3. Open `Radiology.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this project's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.

## Sample data

`SampleData/Radiology_Sample.xlsx` holds about 30,000 procedures and 1,800 invoices for July 2021 to June 2024. The script that builds it is [tools/synthetic-data/radiology.py](../tools/synthetic-data/radiology.py).
