"""Synthetic sample data for the Virtual RN report.

Writes Virtual-RN/SampleData/Activity_Log_Sample.xlsx with the two named
tables the model expects: CallLog (sheet "Call Log") and FeedbackLog
(sheet "Shift Feedback").

Staff, calls and feedback are invented. Facility names are the fictional
names already used in the published report, kept so its saved slicer
selection still matches.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from common import REPO_ROOT, rng, write_xlsx_tables

SEED = 20220809
START = dt.date(2022, 8, 9)
END = dt.date(2024, 6, 30)
FEEDBACK_START = dt.date(2022, 11, 1)
OUT = REPO_ROOT / "Virtual-RN" / "SampleData" / "Activity_Log_Sample.xlsx"
DOMAIN = "vrn-pilot.example.nz"

FACILITIES = {
    # name: relative size (residents drive call volume)
    "Rimu Valley Retirement Village": 1.8,
    "Greenstone Meadows": 1.7,
    "Kauri Heights Retirement Village": 1.3,
    "Rangitoto Vista Village": 1.0,
    "Tui Park Living": 1.0,
    "Kowhai Grove Retirement Village": 0.9,
    "Silver Fern Shores": 0.8,
    "Harbourview Gardens": 0.7,
    "Pōhutukawa Cove Living": 0.7,
    "Southern Cross Residences": 0.5,
}

STAFF = {
    # name: relative share of shifts
    "Aroha Ngata": 1.6, "Ben Fletcher": 1.5, "Priya Raman": 1.3, "Liam O'Connor": 1.2,
    "Mere Tipene": 1.0, "Sam Hughes": 0.9, "Jess Lim": 0.9, "Tom Reid": 0.7,
    "Ana Faleolo": 0.4, "Kate Brennan": 0.3, "Nikhil Shah": 0.1,
}

CALL_MODES = (["Teams Chat", "Teams Video", "Phone", "Mobile Text", "Teams Audio"], [0.50, 0.44, 0.03, 0.02, 0.01])
DURATIONS = (["Less than 5 minutes", "Between 5 and 10 minutes", "Between 10 and 15 minutes", "Over 15 minutes"],
             [0.83, 0.13, 0.03, 0.01])

# Reason for call -> (share, planned?, likely interventions with weights)
REASONS = {
    "Handover": (0.32, True, {"Resident Handover": 0.8, "Nil Concerns": 0.2}),
    "RN check-in": (0.33, True, {"Nil Concerns": 0.7, "No Answer": 0.12, "Pain / Analgesia / Pain Review": 0.08,
                                  "Other Medication": 0.05, "Unsettled Resident": 0.05}),
    "HCA ad-hoc": (0.24, False, {"Pain / Analgesia / Pain Review": 0.28, "Other Medication": 0.15, "Unsettled Resident": 0.12,
                                  "Assessment": 0.1, "Fall": 0.1, "Monitoring": 0.08, "Challenging Behaviour": 0.05,
                                  "Wound": 0.04, "VRN Not Required": 0.04, "Nil Concerns": 0.04}),
    "HCA check-in": (0.07, True, {"Nil Concerns": 0.75, "No Answer": 0.15, "Monitoring": 0.1}),
    "RN follow-up": (0.035, False, {"Assessment": 0.3, "Monitoring": 0.3, "Pain / Analgesia / Pain Review": 0.2, "Fall": 0.1,
                                    "Wound": 0.1}),
    "HCA planned check-in": (0.01, True, {"Nil Concerns": 0.9, "Monitoring": 0.1}),
    "NOK contact": (0.005, False, {"Assessment": 1.0}),
}

# Chance that a call leads to each escalation, by intervention type
ESCALATION = {
    "Fall": dict(rn=0.12, family=0.25, gp=0.04, ambulance=0.18, transfer=0.14),
    "Assessment": dict(rn=0.08, family=0.12, gp=0.05, ambulance=0.08, transfer=0.06),
    "Challenging Behaviour": dict(rn=0.10, family=0.06, gp=0.02, ambulance=0.01, transfer=0.0),
    "Pain / Analgesia / Pain Review": dict(rn=0.02, family=0.01, gp=0.01, ambulance=0.004, transfer=0.003),
}

COMMENTS = {
    "good": ["Working well", "Feels safe", "Excellent support overnight", "Settled night, nil issues", "Very helpful",
             "Quick response from the VRN", "Good advice given", "Nil issues overnight", "Great communication"],
    "mid": ["Some delay getting through on Teams", "Connection dropped a couple of times", "Would like a call earlier in the shift",
            "Took a while to answer"],
    "bad": ["Could not reach the VRN for 20 minutes", "Video kept freezing", "Unsure who to escalate to"],
}


def pick(g, options, weights):
    w = np.array(weights, dtype=float)
    return options[int(g.choice(len(options), p=w / w.sum()))]


def night_time(g, reason: str) -> dt.time:
    """Calls fall on the overnight shift. Handovers cluster at the shift ends."""
    if reason == "Handover":
        base = g.choice([21 * 60, 6 * 60 + 30], p=[0.5, 0.5]) + int(g.integers(0, 60))
    elif reason in ("RN check-in", "HCA check-in", "HCA planned check-in"):
        base = g.choice([23 * 60, 1 * 60, 3 * 60, 5 * 60]) + int(g.integers(-10, 20))
    else:
        base = 21 * 60 + int(g.integers(0, 10 * 60))
    base %= 24 * 60
    return dt.time(base // 60, base % 60)


def email(name: str) -> str:
    return name.lower().replace("'", "").replace(" ", ".") + "@" + DOMAIN


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    g = rng(SEED)
    fac_names, fac_w = list(FACILITIES), list(FACILITIES.values())
    staff_names, staff_w = list(STAFF), list(STAFF.values())
    reasons = list(REASONS)
    reason_w = [REASONS[r][0] for r in reasons]

    calls = []
    day = START
    while day <= END:
        # one or two RNs on shift; facilities on board grow over the first months
        months_in = (day.year - START.year) * 12 + day.month - START.month
        active = fac_names[: min(len(fac_names), 4 + months_in)]
        active_w = fac_w[: len(active)]
        on_shift = list(g.choice(staff_names, size=2, replace=False, p=np.array(staff_w) / sum(staff_w)))
        n_calls = int(g.poisson(2.6 * sum(active_w)))
        for _ in range(n_calls):
            reason = pick(g, reasons, reason_w)
            share, planned, interventions = REASONS[reason]
            intervention = pick(g, list(interventions), list(interventions.values()))
            esc = ESCALATION.get(intervention, dict(rn=0.002, family=0.002, gp=0.001, ambulance=0.001, transfer=0.0005))
            rn = on_shift[int(g.integers(0, len(on_shift)))]
            if g.random() < 0.04:
                rn = "VRN Admin"
            t = night_time(g, reason)
            call_day = day + dt.timedelta(days=1) if t.hour < 12 else day
            if call_day > END:
                continue
            ambulance = g.random() < esc["ambulance"]
            calls.append({
                "Email": "rn_admin@" + DOMAIN if rn == "VRN Admin" else email(rn),
                "Name": rn,
                "Date": pd.Timestamp(call_day),
                "Time called": t,
                "Duration of call (rounded to the nearest 5 minutes)": pick(g, *DURATIONS) if intervention in ("Nil Concerns", "No Answer")
                    else pick(g, DURATIONS[0], [0.5, 0.3, 0.13, 0.07]),
                "Facility Code": pick(g, active, active_w),
                "Call Mode": pick(g, *CALL_MODES),
                "Reason for call": reason,
                "Type of Intervention": intervention,
                "Planned or Unplanned": "Planned" if planned else "Unplanned",
                "Progress Note": "Yes" if g.random() < (0.15 if planned else 0.55) else "No",
                "Issue Resolved": "Yes" if g.random() < (0.12 if planned else 0.6) else "No",
                "Facility RN Activated": "Yes" if g.random() < esc["rn"] else "No",
                "Family Called": "Yes" if g.random() < esc["family"] else "No",
                "GP Called": "Yes" if g.random() < esc["gp"] else "No",
                "Ambulance Called": "Yes" if ambulance else "No",
                "Transferred to Hospital": "Yes" if ambulance and g.random() < max(esc["transfer"] / max(esc["ambulance"], 1e-9), 0) else "No",
            })
        day += dt.timedelta(days=1)

    call_log = pd.DataFrame(calls).sort_values(["Date", "Time called"]).reset_index(drop=True)
    call_log.insert(0, "ID", np.arange(1, len(call_log) + 1))

    # Light data-entry noise, as a real Forms export would have
    noisy = g.choice(len(call_log), size=12, replace=False)
    call_log.loc[noisy[:6], "Progress Note"] = call_log.loc[noisy[:6], "Progress Note"].str.lower()
    call_log.loc[noisy[6:], "Issue Resolved"] = call_log.loc[noisy[6:], "Issue Resolved"].str.lower()

    # Shift feedback: facility staff rate the overnight service the next morning
    fb = []
    day = FEEDBACK_START
    while day <= END:
        for fac, w in FACILITIES.items():
            if g.random() < 0.18 * w:
                rn = pick(g, staff_names, staff_w)
                start = dt.datetime.combine(day, dt.time(6, 30)) + dt.timedelta(minutes=int(g.integers(0, 150)), seconds=int(g.integers(0, 60)))
                mood = pick(g, ["good", "mid", "bad"], [0.86, 0.11, 0.03])
                base = {"good": 5, "mid": 4, "bad": 2}[mood]

                def rating():
                    return int(np.clip(base - (g.random() < 0.15) + (g.random() < 0.05 and base < 5), 1, 5))

                def comment():
                    return pick(g, COMMENTS[mood], [1] * len(COMMENTS[mood])) if g.random() < (0.08 if mood == "good" else 0.7) else None

                fb.append({
                    "Start time": start,
                    "Completion time": start + dt.timedelta(seconds=int(g.integers(10, 240))),
                    "Email": email(rn), "Name": rn,
                    "Date": pd.Timestamp(day - dt.timedelta(days=1)),
                    "Facility Code": fac,
                    "Clinical Service Delivery Rating": rating(), "Clinical Service Delivery Comment": comment(),
                    "System & Processes Rating": rating(), "System & Processes Comment": comment(),
                    "Overall Communication Rating": rating(), "Overall Communication Comment": comment(),
                    "Clinical Safety Rating": rating(), "Clinical Safety Comment": comment(),
                })
        day += dt.timedelta(days=1)
    feedback = pd.DataFrame(fb).sort_values("Start time").reset_index(drop=True)
    feedback.insert(0, "ID", np.arange(1, len(feedback) + 1))
    return call_log, feedback


def main() -> None:
    call_log, feedback = build()
    write_xlsx_tables(OUT, [("Call Log", "CallLog", call_log), ("Shift Feedback", "FeedbackLog", feedback)])
    print(f"CallLog: {len(call_log):,} rows, FeedbackLog: {len(feedback):,} rows")
    print(call_log["Type of Intervention"].value_counts().to_dict())
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
