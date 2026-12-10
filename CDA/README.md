# CDA annual review: dental funding scenarios

A Power BI rebuild of an Excel model used in an annual review of the Combined Dental Agreement, which funds dental care for adolescents in New Zealand. It shows a year of claims and lets the reader test pricing changes: what they would cost, where, and for whom.

All data in this repository is synthetic. Districts, patients and claims are invented, so totals do not match the real review. Schedule prices are the 2024/25 schedule prices held in the model.

## Pages

| Page | What it shows |
|---|---|
| At A Glance | Headline volumes and costs, and the result of each scenario, on one page |
| CON1 FIL1 FIS1 | Annual consultations, fillings and fissure sealants by district and band |
| High Caries | Claims for patients with high caries risk |
| RCT4 RCT5 | Pulpotomies and molar root canals by district and region |
| Volumes and Cost | Volume, recorded cost and schedule cost for every purchase unit code |
| Regional | Volume, cost and patients by region and funding district |
| Model - CON FIL FIS | Scenario: pay fillings and sealants separately in chosen bands, with or without lowering the consultation fee to stay cost neutral |
| Model - High Caries | Scenario: the cost of a percentage increase in high caries patients |
| Model - RCT | Scenario: move pulpotomy volume to a target, with or without a matching fall in root canals, and change either price |
| Model - Volumes and Cost | Scenario: a price uplift across codes, with codes excluded by slicer |

## The model

One fact table of claim lines, a date table, a purchase unit code table holding schedule prices and descriptions, an EQI band table holding the three consultation prices, and disconnected tables that drive the scenarios.

Things worth a look:

- **Scenario inputs as slicers.** Price uplifts, volume uplifts, the RCT4 target and the high caries increase are `GENERATESERIES` tables. The yes or no switches (cost neutral, pay FIL1 or FIS1 in each band) are small `DATATABLE`s. Measures read them with `SELECTEDVALUE` and a default, so each page works with nothing selected.
- **Cost neutral recalculation.** When fillings and sealants are paid separately, the consultation price for each band can be lowered so the total stays the same.
- **Scenario arithmetic at district level.** RCT scenario volumes are allocated and rounded by district, then summed, as the original workbook did, so the two give the same answer.
- **Prices held as data, not typed into measures.** Schedule prices live in the PUC and EQI Band tables.

Every measure is also saved as a `.dax` file under [DAX](DAX), grouped by page.

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download or clone this repository.
3. Open `CDA.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this project's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.

## Sample data

`SampleData/CDA_Sample.xlsx` holds about 70,000 claim lines for the 2023/24 financial year (1 July 2023 to 30 June 2024). The script that builds it is [tools/synthetic-data/cda.py](../tools/synthetic-data/cda.py).
