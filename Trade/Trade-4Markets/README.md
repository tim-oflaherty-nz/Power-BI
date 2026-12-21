# Trade-4Markets: New Zealand imports and exports, four ASEAN markets

One Power BI report that combines New Zealand merchandise imports and exports with Singapore, Indonesia, Malaysia and Viet Nam, by month, product and country, from January 2015 to October 2026. It is intended to replace the separate Imports and Exports reports and adds trade balance, price and freight, seasonality and imports by end use.

It runs from the sample data in this repository, so it works after a clone. Every total covers the four markets, not all New Zealand trade. The all-countries version is [Trade-AllCountries](../Trade-AllCountries). Both are built by the same script and share one model design.

## Pages

| Page | What it shows |
|---|---|
| Overview | Year to date exports, imports, balance and re-exports, monthly trend, top 10 chapters |
| Rankings | Chapters and countries ranked by value over 1, 2, 5 or 10 years, top and bottom five, biggest movers, streaks, volatility |
| Products | Chapter to HS10 item with share and change |
| Countries | Trade with each of the four markets |
| Balance | Trade balance by chapter and month, change over the selected years |
| Price and freight | Unit values, price and volume effects, CIF against VFD freight gap by chapter |
| Import use | Imports as capital, intermediate and consumption goods, using BEC |
| Seasonality | Each month's share of its year, seasonal index, peak months, October to December imports |
| Detail | HS10 lines by month and country |
| Definitions and notes | Definitions, scope and caveats |

The all-countries report adds Partners, Concentration and Sectors and hub pages, which need more than four markets to mean anything.

## Slicers

- **Period** (1, 2, 5 or 10 years) and **Window** (rolling 12 months or calendar years) set the dates used for rankings and changes. Calendar years leaves out the part year; the Overview year to date measures cover it.
- **Import basis** switches imports, balance and total trade between CIF and VFD. Exports are always FOB.
- **Min base** hides a percentage change when the comparison value is below the chosen amount.

## Import use (BEC)

Imports only. The first six digits of each HS10 code are matched to the World Bank WITS concordance from HS to BEC, using the HS version in force: HS 2012 for 2015 and 2016, HS 2017 for 2017 to 2021, HS 2022 from 2022. BEC codes group as follows.

| Group | BEC codes |
|---|---|
| Capital goods | 41, 521 |
| Intermediate goods | 111, 121, 21, 22, 31, 32, 322, 42, 53 |
| Consumption goods | 112, 122, 51, 522, 61, 62, 63 |
| Other and unclassified | 7, 11, 12 and codes not in the concordance (for example chapter 98 and coins) |

Codes 11 and 12 are food and beverage parent codes with no stated use. Code 32 (processed fuels) is grouped with intermediate goods. These are my choices; change them in `BEC_ROWS` in the build script if you disagree.

## The data

Stats NZ overseas merchandise trade, filtered to the four markets with nothing else changed. Imports and exports are in `Imports/SampleData` and `Exports/SampleData`, with `HSC10.csv` (the current HS10 classification) and `BEC_Concordance.csv` (the three WITS concordances combined into one file) beside the imports. Licensed by Stats NZ under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The latest months are provisional.

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop).
2. Clone this repository.
3. Open `Trade-4Markets/trade-4markets.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataRoot` to the full path of the `Trade` folder, ending with a backslash.
5. Select **Refresh**.

## Rebuild it

The report and model are generated: `python build/build_trade.py <path to Trade folder>` writes both projects. Edit the script, not the project files, or the next build overwrites the change. Every measure is also saved as a `.dax` file under [DAX](DAX), grouped by display folder.
