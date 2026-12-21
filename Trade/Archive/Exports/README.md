# Exports: New Zealand exports to four ASEAN markets

A Power BI report on goods exported from New Zealand to Singapore, Indonesia, Malaysia and Vietnam, by month, product and country, from January 2015 to October 2026. It separates goods produced in New Zealand from re-exports, and compares each with the previous year.

It is a rebuild of analysis I used while supporting the import/export side of Indo-NZ Enterprises, which traded between New Zealand and these markets (2015 to 2022). See the [Trade README](..) for background, the data source and licence.

**Sample data: four countries only.** The `SampleData` folder holds Stats NZ exports data for Singapore, Indonesia, Malaysia and Viet Nam only. Every total, share and trend in the report covers those four markets, not all New Zealand exports. Stats NZ publishes the full files for every country; see the [Trade README](..) to load them.

## Pages

| Page | What it shows |
|---|---|
| Overview | Total, domestic and re-export FOB value, year to date change on last year, the monthly trend, and exports by chapter and country |
| Products | A matrix from HS chapter down through heading and subheading to HS10 item, with share and change on last year, and a treemap of the product mix |
| Countries | Exports by country of destination, the trend for each, and each country's share and change on last year |
| Detail | HS10 items by month with total, domestic and re-export value, quantity, unit and data status, filtered by year, chapter, country and status |
| Definitions | Plain-language definitions of every measure and term, and notes on the data |

## The model

The same star schema as the Imports report: one fact table of monthly export lines (about 200,000 rows in the sample), with Date, HS and Country dimensions, and a measures table.

Things worth a look:

- **Domestic exports and re-exports.** Total exports are split into goods produced in New Zealand and goods re-exported without substantial change, with re-exports as a share of the total.
- **Like-for-like year to date.** Prior-year year to date is capped at the latest month with data, so a part year is compared with the same months of the previous year.
- **Product hierarchy built from the code.** Chapter, heading and subheading come from the HS10 code, named from the current classification, with retired codes flagged.
- **Quantity only where it means something.** Quantity returns a value only when one unit of measure is in context.
- **Changed file headers handled.** The 2026 export file uses different column names, so Power Query reads columns by position.
- **Built from the Imports report.** The project was generated from the finished Imports report and rewritten for exports, so the two stay consistent.

Every measure is also saved as a `.dax` file under [DAX](DAX), grouped by display folder.

## Open it

See [Open a report](../README.md#open-a-report) in the Trade README.
