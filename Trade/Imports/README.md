# Imports: New Zealand imports from four ASEAN markets

A Power BI report on goods imported into New Zealand from Singapore, Indonesia, Malaysia and Vietnam, by month, product and country, from January 2015 to October 2026. It shows value and quantity by product and country, and the change on the previous year.

It is a rebuild of analysis I used while supporting the import/export side of Indo-NZ Enterprises, which traded between New Zealand and these markets (2015 to 2022). See the [Trade README](..) for background, the data source and licence.

**Sample data: four countries only.** The `SampleData` folder holds Stats NZ imports data for Singapore, Indonesia, Malaysia and Viet Nam only. Every total, share and trend in the report covers those four markets, not all New Zealand imports. Stats NZ publishes the full files for every country; see the [Trade README](..) to load them.

## Pages

| Page | What it shows |
|---|---|
| Overview | CIF and VFD value, freight and insurance, year to date change on last year, the monthly trend, and imports by chapter and country |
| Products | A matrix from HS chapter down through heading and subheading to HS10 item, with share and change on last year, and a treemap of the product mix |
| Countries | Imports by country of origin, the trend for each, and each country's share and change on last year |
| Detail | HS10 items by month with value, quantity, unit and data status, filtered by year, chapter, country and status |
| Definitions | Plain-language definitions of every measure and term, and notes on the data |

## The model

A star schema: one fact table of monthly import lines (about 560,000 rows in the sample), with Date, HS and Country dimensions, and a measures table.

Things worth a look:

- **Two valuations.** Imports are valued CIF (cost, insurance and freight) and VFD (value for duty). The difference gives an approximate freight and insurance cost.
- **Like-for-like year to date.** Prior-year year to date is capped at the latest month with data, so a part year is compared with the same months of the previous year, not the whole of it.
- **Product hierarchy built from the code.** Chapter, heading and subheading come from the first 2, 4 and 6 digits of the HS10 code, named from the current classification. Codes retired by HS revisions keep the description from the import files and are flagged as not in the current HS.
- **Quantity only where it means something.** Quantity returns a value only when one unit of measure is in context, so kilograms and litres are never added together.
- **Provisional data flagged.** A data note on each page states the latest month and which months are provisional.
- **New years load on refresh.** Power Query reads every yearly file in the folder, so adding next year's file needs no change to the model.

Every measure is also saved as a `.dax` file under [DAX](DAX), grouped by display folder.

## Open it

See [Open a report](../README.md#open-a-report) in the Trade README.
