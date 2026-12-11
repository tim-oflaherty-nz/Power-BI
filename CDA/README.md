# CDA annual review: dental funding scenarios

A Power BI rebuild of an Excel model used in an annual review of the Combined Dental Agreement, which funds dental care for adolescents in New Zealand. It shows a year of claims and lets the reader test pricing changes: what they would cost, where, and for whom.

All data in this repository is synthetic. Districts, patients and claims are invented, so totals do not match the real review. Schedule prices are the 2024/25 schedule prices held in the model.

## Pages

| Page | What it shows |
|---|---|
| At A Glance | Headline volumes and costs, and the result of each scenario, on one page |
| SPU-DEN-003 SPU-DEN-028 SPU-DEN-034 | Annual consultations, fillings and fissure sealants by district and band |
| High Caries | Claims for patients with high caries risk |
| SPU-DEN-050 SPU-DEN-051 | Pulpotomies and molar root canals by district and region |
| Volumes and Cost | Volume, recorded cost and schedule cost for every purchase unit code |
| Regional | Volume, cost and patients by region and funding district |
| Model - CON FIL FIS | Scenario: pay fillings and sealants separately in chosen bands, with or without lowering the consultation fee to stay cost neutral |
| Model - High Caries | Scenario: the cost of a percentage increase in high caries patients |
| Model - RCT | Scenario: move pulpotomy volume to a target, with or without a matching fall in root canals, and change either price |
| Model - Volumes and Cost | Scenario: a price uplift across codes, with codes excluded by slicer |

## The model

One fact table of claim lines, a date table, a purchase unit code table holding schedule prices and descriptions, an EQI band table holding the three consultation prices, and disconnected tables that drive the scenarios.

Things worth a look:

- **Scenario inputs as slicers.** Price uplifts, volume uplifts, the SPU-DEN-050 target and the high caries increase are `GENERATESERIES` tables. The yes or no switches (cost neutral, pay SPU-DEN-028 or SPU-DEN-034 in each band) are small `DATATABLE`s. Measures read them with `SELECTEDVALUE` and a default, so each page works with nothing selected.
- **Cost neutral recalculation.** When fillings and sealants are paid separately, the consultation price for each band can be lowered so the total stays the same.
- **Scenario arithmetic at district level.** The SPU-DEN-050 target is shared across districts in proportion to current volume. Districts are not rounded, so they always add back to the target.
- **Prices held as data, not typed into measures.** Schedule prices live in the PUC and EQI Band tables.

Every measure is also saved as a `.dax` file under [DAX](DAX), grouped by page.

## Corrections to the original workbook

Before rebuilding, I checked the Excel dashboard against its source data. These problems are corrected in this version:

- **Proposed cost counted unpaid work.** The workbook priced every line at schedule price, including fillings, sealants and other lines already covered by the consultation fee and recorded at $0. That added about $2.8 million to a $3.7 million difference. Here only paid volume is priced, unless a scenario pays it separately.
- **Codes with no schedule price fell to zero.** Three codes with recorded cost but no schedule price dropped out of the proposed total. Here they keep their recorded cost.
- **High caries prices were recorded amounts.** The prices labelled as new prices were the year's recorded amounts. Here the scenario uses schedule prices.
- **Two scopes on one page.** The high caries scenario uses four codes and the district tables use all codes. Each visual now says which.
- **Typed text and thresholds went stale.** Patient counts, totals and comparison lines were typed in and no longer matched the data. Here every figure is a measure, and comparison lines are national averages calculated from the data.
- **Volume called patients.** RCT and high caries tables labelled volume as patients. Here patients are a distinct count of patients, and volume is labelled as volume.
- **Regional averages added together.** Region totals summed district averages. Here averages are recalculated at each level.
- **Rounding drift.** District SPU-DEN-050 volumes were rounded, so at some targets they did not add to the target. Here they always do.
- **Scenario labels swapped.** The notes described scenarios 2 and 3 the other way round to the formulas. The labels here match what each scenario does.

One behaviour is kept as the workbook's formulas had it, although its notes said otherwise: a volume uplift only costs money in bands where fillings or sealants are paid separately, and the cost neutral switch absorbs that cost too.

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download or clone this repository.
3. Open `CDA.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this project's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.

## Sample data

`SampleData/CDA_Sample.xlsx` holds about 70,000 claim lines for the 2023/24 financial year (1 July 2023 to 30 June 2024). The script that builds it is [tools/synthetic-data/cda.py](../tools/synthetic-data/cda.py).
