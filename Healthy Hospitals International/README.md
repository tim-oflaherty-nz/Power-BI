# Healthy Hospitals International: Emergency Department activity

A report on Emergency Department presentations across a fictional hospital group with facilities in four regions. It covers triage, length of stay, dispositions, and referrals of lower-acuity patients to partner urgent care centres.

All data in this repository is synthetic. Facilities, patients and events are invented.

## Pages

| Page | What it shows |
|---|---|
| Notes and Caveats | Definitions and how the slicers work |
| All Healthy Hospitals International Summary | Headline counts, triage mix, median length of stay, the six hour breach rate and accident share |
| All Hospitals Full Details | Attendance, appointment type, PUC, disposition and end event breakdowns |
| Regional Breakdown | The same measures by region |
| Specific Partner Facility | One facility at a time |

## The model

One fact table of presentations, with small lookup tables for facility, region and PUC classification, and disconnected tables that drive the slicers.

Things worth a look:

- **User-defined shifts.** `StartTimeTable` and `EndTimeTable` let the user set when the overnight shift starts and ends. The `Shift Filter` measure classifies each presentation as overnight or daytime, including shifts that cross midnight, and every other measure respects it.
- **Cumulative acuity selector.** Choosing triage level 3 shows levels 3, 4 and 5 together, which suits the question "how many patients at this acuity or lower could go elsewhere?"
- **Events or volume.** A slicer switches the disposition, end event and breach measures between event counts and patient volume.
- **Length of stay percentiles.** Median, 70th, 80th and 90th percentile length of stay, plus the share of stays over six hours.

Every measure is also saved as a `.dax` file under [DAX](DAX), grouped by subject.

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download or clone this repository.
3. Open `Healthy Hospitals International.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this project's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.

## Sample data

`SampleData/Healthy_Hospitals_International_Sample.csv` holds 45,000 presentations for 1 July 2024 to 30 June 2025. The script that builds it is [tools/synthetic-data/healthy_hospitals.py](../tools/synthetic-data/healthy_hospitals.py).

## Report guide

Healthy Hospitals International runs hospitals around the world, and partners with external 24 hour Urgent Care Centres where there is a Healthy Hospitals International 24 hour Emergency Department operating, to handle overflow patients who are triaged as Triage Levels 4 and 5.

This dashboard analyses Healthy Hospitals International Emergency Department data for the period 1 July 2024 to 1 July 2025 inclusive, and the number of referrals to partner facilities, as well as discharges from the Emergency Department to other departments within a HHI Hospital

Parameter/Slicer Inputs
The following parameters are in effect:

Overnight Shift Start and Overnight Shift End allows the user to specify which hours constitute Overnight shifts. Other hours are, by default, allocated as being Daytime shifts.
Time Period Selected allows the user to select if they wish to see the results from Daytime, overnight, or both (All) shifts.
Age Range allows for a filter based on the age ranges in the dropdown. These are:
00 to 05 Years old.
06 to 13 Years old.
14 to 17 Years old.
18 to 64 Years old.
65 Years and Older.
Age Bands allow for a more narrowed focus on the age range, the dropdown options are 00 to 04 Years old, 05 to 09 Years old and so forth.

Triage Level. The Triage Levels are 
Triage Level 1 (immediate, life-threatening).
Triage Level 2 (imminently life-threatening, 10-minute wait time), 
Triage Level 3 (potentially life-threatening, 30-minute wait time), 
Triage Level 4 (potentially serious, 60-minute wait time), and 
Triage Level 5 (non-urgent, can wait up to two hours).

All Healthy Hospitals International Summary

Information in the All Healthy Hospitals International Summary gives an overview of some of the key details stored in the Hospital Summary.

Total Counts.
Did Not Wait.
Did Not Wait % (Did Not Wait Counts/Number of Total Occurences).
Triage Level counts.
Median Length of Stay (LoS).
Average Volume/Hour.
Percentage of LoS > 6 hours breach rate.
Number of Accident and Non Accident Counts.
Accident vs Non-Accident Share.

For the counts of Admit and Not Admitted, we calculate the number of records that have a clinical disposition of Admit, and the total clinical disposition of categories Not Applicable, Died, Discharge, DNW, Self-Discharge with Indemnity, Self-Discharge without Indemnity or Transfer respectively.

All Hospitals Full Details

Information in the All Hospitals Full Details expands on the summary data to cover:

Total Counts
Attended or did not attend an appointment.
Was this interaction the first appointment or a follow-up appointment.
Total PUCs classified as of Primary or Secondary importance.
Whether the patient was admitted, or not. - For this we calculate the number of records that have a clinical disposition of Admit, and the total clinical disposition of categories Not Applicable, Died, Discharge, DNW, Self-Discharge with Indemnity, Self-Discharge without Indemnity or Transfer respectively.
If the patient decided that they did not want to wait to be seen. This will be, by default, blank unless Triage Level 0 has been selected.
Volume per hour.
Median LoS.
Percentage of LoS > 6 hours breach rate.
Total Triage Level counts
Combined Triage Level Counts. The following logic applies:
Triage level 0 is the total of Triage Level 0 only
 Triage level 1 is the total of Triage level 1 plus Triage level 2, Triage level 3, Triage level 4 Triage level 5
 Triage level 2 is the total of Triage level 2, Triage level 3, Triage level 4 and Triage level 5
 Triage level 3 is the total of Triage level 3, Triage level 4 and Triage level 5
 Triage level 4 is the total of Triage level 4 and Triage level 5
 Triage level 5 is the total of Triage level 5 only
Number of records per Triage Level.
Clinical Disposition
Admit.
Died.
Discharge.
DNW.
Not Applicable.
Self-Discharge with Indemnity.
Self-Discharge without Indemnity.
Transfer
Event End Type Description
Change of funder.
Died while still in Emergency department acute facility.
Discharge from ED acute facility to another acute healthcare facility.
Discharge from ED acute facility to another healthcare facility.
Discharge to other service within same facility.
Observation Unit.
Routine discharge from an Emergency department acute facility.
Self discharge from an ED acute facility with indemnity signed.
Self discharge from an ED acute facility without indemnity signed.

Please note that for the Clinical Disposition and Event End Type Description, the sum displayed is dependent on the value shown in the Measure slicer.
