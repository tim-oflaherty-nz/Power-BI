# Virtual RN pilot: overnight support for aged residential care

A report on a pilot in which registered nurses supported aged residential care facilities overnight by video, chat and phone. It tracks call activity, the reasons for calls, what the nurse did, escalations, and how facility staff rated the service each morning.

I built the original at Waikato DHB with no prior specification, working from the nurses' informal notes: a daily capture system using Teams Forms and Excel with data validation, and this Power BI report, available to staff in Teams. It was used by 17 partner organisations during the pilot.

All data in this repository is synthetic. Staff, calls and feedback are invented, and facility names are fictional.

## Pages

| Page | What it shows |
|---|---|
| About | Background to the pilot |
| Call Log Summary | Calls by facility, mode, reason and planned or unplanned |
| Provider Details | What each call led to: progress notes, issues resolved, facility RN, family, GP or ambulance contacted, transfers to hospital, type of intervention, planned and unplanned calls |
| Monthly Stats | Month by month counts for a chosen facility |
| Interventions | Type of intervention by call mode and reason for the call |
| Shift Feedback - Overview | Facility ratings of clinical service, systems, communication and safety |

## The model

Two fact tables, one for each online form (the call log and shift feedback), a DAX date table, and a dedicated measures table holding count measures for each intervention and outcome.

Every measure is also saved as a `.dax` file under [DAX](DAX).

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-bi/desktop) (January 2025 or later).
2. Download or clone this repository.
3. Open `VRNLog.pbip`.
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this project's `SampleData` folder, ending with a backslash.
5. Select **Refresh**.

## Sample data

`SampleData/Activity_Log_Sample.xlsx` holds about 17,600 calls and 1,200 feedback forms for August 2022 to June 2024. The script that builds it is [tools/synthetic-data/virtual_rn.py](../tools/synthetic-data/virtual_rn.py).

## Background

The overview for Virtual RN Pilot states:

Growing concern around availability of Registered Nurses (RN) within Aged Residential Care (ARC) has been exacerbated by border closures due to the ongoing Covid-19 pandemic, movement of nurses to other employers, poor ability to recruit RNs within New Zealand and the pressure nurse sick leave creates on filling a safe roster. Some facilities are now closed to new admissions, while others are unable to consider the admission of residents requiring high levels of nurse resource. This has, and will continue to create significant access barriers for palliative and hospital level care residents.

A survey aimed at independent or trust-owned facilities was carried out in May 2022. Most of these facilities are located in rural locations. The results of the survey indicated an average 45% RN vacancy level.

In partnership with a group of ARC facilities and the Waikato DHB an initiative to support care delivery overnight to residents, is in the process of being developed.

An initial pilot will be used to test the hypothesis that a telehealth overnight service can support care delivery in ARC, with a commitment to extend this for up to 12 months should all go well. Constant evaluation will be undertaken with key safety measures being used to ensure safety of the residents and safety of the facilities’ non-regulated carers (Health Care Assistants).

The service will consist of a team of registered nurses working on site at the Waiora Waikato Campus. The team will be rostered overnight, working a 10-hour shift cycle. Each RN will provide overnight virtual support to a cluster of facilities. These clusters will initially consist of 4-5 facilities. Expectations will include:

•	Verbal RN to virtual RN handover from each facility
•	Proactive communication with the lead Health Care Assistant (HCA) during the night shift
•	Be available for ad hoc communication initiated by the HCA
•	Virtual RN to facility RN verbal handover at the end of the nightshift

The Virtual RN will provide: 

•	Clinical Assessment using telehealth technologies
•	Virtual supervision / direction to the HCA
•	Immediate advice and support

As part of this pilot, two solutions have been developed to capture and report on interactions between both the Virtual RNs and the HCAs at the facility. They are online forms based around Microsoft Teams that will capture data on any interaction between the virtual RN teams operating and the HCA staff at various facilities. The forms are designed to be as user friendly as possible, so the Virtual RN team can enter data with a minimum of hassle and get back to supporting the facilities.

Disclaimer
As part of the preparation for moving this document into a publicly accessible area, names of staff and facilities have been changed to ensure privacy and confidentiality. Any resemblance to actual persons, living or dead, or actual facilities is purely coincidental.
