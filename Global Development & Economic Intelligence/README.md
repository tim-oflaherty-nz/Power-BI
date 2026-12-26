# Global Development & Economic Intelligence

A report on how countries compare on income, health, trade and energy, and how that has changed since 1990. It uses 16 World Bank indicators and covers 266 countries and country groups.

The data is real and public. It has gaps: about 15% of the country, indicator and year combinations have no value. The report leaves those blank and never treats them as zero.

## Written report

[Catching up, falling behind: Indonesia, its peers and the world, 1990 to 2025](<Report/Catching up, falling behind - Indonesia, its peers and the world, 1990 to 2025.pdf>) (PDF, 52 pages) uses this data to compare Indonesia with five other Asian countries, its region and the world. The [workings workbook](<Report/Catching up, falling behind - workings.xlsx>) shows how the averages the World Bank doesn't publish were calculated.

## Pages

| Page | What it shows |
|---|---|
| Global overview | World population, GDP growth, GDP per capita and life expectancy, the ten highest GDP per capita figures, and the median by region |
| Growth versus Wellbeing | Life expectancy against income, and the countries where people live longer or shorter lives than income suggests |
| Country Comparison | One indicator across the countries you choose: trend, yearly change, global rank and latest figure |
| Country Profile | One country or region at a glance, beside its region and the world |

## The model

A star schema: one fact table (country, indicator and year) with dimensions for country, indicator and year.

Things worth a look:

- **Regression in DAX.** `Expected Life Expectancy` uses `LINESTX` to fit life expectancy to the log of GDP per capita across all economies. `Years vs Expected` is the gap between a country and that line. It shows an association, not a cause.
- **No adding up things that don't add.** `Indicator Value` returns blank unless exactly one country, one indicator and one year are in context, so percentages and indexes are never summed.
- **Latest available year.** Indicators finish in different years. The latest value measures find the most recent year with data, and the tables show that year beside the figure.
- **Rank that ignores the slicers.** `Global Rank` compares a country with every economy that has a value, whatever region or countries are selected. Rank 1 is the highest value, which isn't always the best result.
- **Countries and groups kept apart.** The World Bank data mixes countries with groups such as World and South Asia. `IsAggregate` keeps the groups out of rankings and medians.
- **Checks kept in Power Query.** Six `Check_` queries test for duplicate keys, unmatched codes and missing values.

All 26 measures are explained in [DAX measures.md](<DAX measures.md>), and each is saved as a `.dax` file under [DAX](DAX).

## Open it

1. Install a current version of [Power BI Desktop](https://www.microsoft.com/power-bi/desktop). The report was built with the December 2026 release.
2. Download or clone this repository.
3. Open `GDEI.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this project's `SampleData` folder, ending with a backslash.
5. Select **Refresh**. You need to be online, because regions and income groups come from the World Bank's country API.

If Power BI asks about privacy levels, set both sources to **Public**. If it asks how to sign in to the World Bank API, choose **Anonymous**.

## The data

`SampleData` holds two files:

- `Global Development & Economic Intelligence - Data.csv`, exported from the World Bank's World Development Indicators (last updated by the World Bank on 16 December 2026). It isn't a sample; the folder name matches the other projects. The file also has eight breakdowns by sex, which the report filters out.
- `16-indicator data dictionary.csv`, a short guide to the 16 indicators, based on World Bank information, with themes, units, definitions and notes on how to read them.

Source: World Bank, [World Development Indicators](https://datatopics.worldbank.org/world-development-indicators/), licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The World Bank compiles many of these series from other organisations, including the United Nations, the International Monetary Fund, the International Labour Organization and the International Energy Agency.

## Known limits

- Five series stop before 2025: life expectancy, under-five mortality, electricity access and CO2 emissions end in 2024, and renewable energy in 2022.
- The Gini index has no regional or world figures, so those comparisons are blank.
- Regions and income groups are the World Bank's current ones, applied to every year.
