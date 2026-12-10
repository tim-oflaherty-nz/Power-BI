# Power BI portfolio

Four Power BI reports I have built, mostly in New Zealand health funding and service analysis, published so you can open them, click through them and read how they are built.

Each one is a Power BI Project (`.pbip`): the report layout and the semantic model are saved as readable text, so you can browse the DAX, Power Query and page design here on GitHub without opening Power BI.

All the data is synthetic. The real data stays private. Each report comes with invented data in the same shape as the original, built by the scripts in [tools/synthetic-data](tools/synthetic-data), so the reports refresh and behave as they did with real data, but no figure describes a real person, provider or service.

## The reports

| Report | What it covers | Worth a look |
|---|---|---|
| [CDA annual review](CDA) | Claims under the Combined Dental Agreement, and scenarios for changing how it pays | What-if parameters, cost neutral price recalculation, district-level scenario allocation |
| [Radiology](Radiology) | Community radiology contracts: spend against budget, volumes, invoices and turnaround | Star schema, field parameters, financial year time intelligence, budget table generated in DAX |
| [Healthy Hospitals International](<Healthy Hospitals International>) | Emergency Department presentations across a fictional hospital group | User-defined shift times that cross midnight, cumulative triage selector, length of stay percentiles |
| [Virtual RN](Virtual-RN) | A pilot of overnight remote nursing support for aged residential care | Reporting from operational form data: calls, interventions, escalations and staff feedback |

Each folder has its own README with the pages, the model and the techniques used. Measures are also saved as individual `.dax` files in each project's `DAX` folder.

## Open a report

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download this repository (**Code > Download ZIP**) and unzip it, or clone it.
3. Open the `.pbip` file in the report's folder.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of that report's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.

## Rebuild the sample data

The data is generated with fixed random seeds, so the scripts always produce the same files.

```
cd tools/synthetic-data
pip install -r requirements.txt
python radiology.py
python virtual_rn.py
python healthy_hospitals.py
python cda.py
```

## About me

I'm Tim O'Flaherty, a senior business analyst based in Hamilton, New Zealand, with more than 30 years across government, healthcare and regulated environments. I hold the Microsoft Certified: Power BI Data Analyst Associate certification.

- Website: [timoflaherty.com](https://www.timoflaherty.com)
- LinkedIn: [linkedin.com/in/timoflaherty](https://www.linkedin.com/in/timoflaherty/)
