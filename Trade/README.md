# Trade: New Zealand imports and exports

Two Power BI reports on New Zealand merchandise trade with four ASEAN markets: Singapore, Indonesia, Malaysia and Vietnam.

From 2015 to 2022 Indo-NZ Enterprises had two parts: import/export, and consulting, which was my part. I also supported the import/export side, which traded between New Zealand and those four markets. Reports like these tracked the units and value of goods imported, exported and re-exported, and the business used them to advise clients on trade volumes and dollar values. The originals carried more detail than suits a public portfolio, and I don't have them to hand, so these are rebuilds of the same analysis.

| Report | What it covers |
|---|---|
| [Imports](Imports) | Goods imported into New Zealand from the four markets, valued CIF and VFD |
| [Exports](Exports) | Goods exported from New Zealand to the four markets, split into domestic exports and re-exports, valued FOB |

Both reports use the same layout, model design and product classification.

## The data

The data is real, not synthetic. It is Stats NZ overseas merchandise trade data: monthly values and quantities by 10-digit Harmonised System (HS10) item and country, from January 2015 to October 2026. August to October 2026 are provisional.

The full yearly files cover every country and come to about 2 GB, which is too large for GitHub. Each report's `SampleData` folder holds the same files filtered to Singapore, Indonesia, Malaysia and Viet Nam (the name Stats NZ uses), with nothing else changed. Totals in the reports are therefore totals for those four markets, not for all New Zealand trade.

Each `SampleData` folder also holds `HSC10.csv`, the current HS10 classification, which the reports use for chapter, heading and subheading names. It sits beside the data so that Power BI reads a single folder and doesn't ask for privacy levels.

To run the reports on every country, download the yearly import and export files from [Stats NZ](https://www.stats.govt.nz/), put them in a folder with a copy of `HSC10.csv`, and point the `DataFolder` parameter at that folder, ending with a backslash.

Source: Stats NZ and licensed by Stats NZ for re-use under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/). The sample files are filtered to four countries; no values are changed.

## Open a report

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download or clone this repository.
3. Open `Imports/imports.pbip` or `Exports/exports.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of that report's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.
