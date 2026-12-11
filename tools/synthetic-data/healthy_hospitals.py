"""Synthetic sample data for the Healthy Hospitals International report.

Writes "Healthy Hospitals International/SampleData/Healthy_Hospitals_International_Sample.csv"
with the 16 columns the EDInformation query expects. Each row is one
Emergency Department presentation between 1 July 2024 and 30 June 2025.

Facility names and PUC codes match the lookup tables held inside the model
(Facility Sorter and PUC Classifications), so relationships and the saved
facility filter keep working. Everything else is invented.
"""

from __future__ import annotations

import csv
import datetime as dt

import numpy as np

from common import REPO_ROOT, rng

SEED = 20240701
N_ROWS = 45_000
OUT = REPO_ROOT / "Healthy Hospitals International" / "SampleData" / "Healthy_Hospitals_International_Sample.csv"

FACILITIES = {  # must match the Facility Sorter table in the model
    "Alpha Facility": 1.6, "Beta Facility": 1.1, "Gamma Facility": 0.9, "Delta Facility": 0.7,
    "Eta Facility": 1.2, "Theta Facility": 0.8, "Iota Facility": 0.6,
    "Kappa Facility": 1.3, "Lambda Facility": 0.9, "Epsilon Facility": 0.7,
    "Nu Facility": 1.0, "Zeta Facility": 0.6, "Mu Facility": 0.4,
}
PRIMARY_PUC = ["SPU-EMD-001", "SPU-EMD-002", "SPU-EMD-003", "SPU-EMD-004", "SPU-EMD-005", "SPU-EMD-006",
               "SPU-EMD-007", "SPU-EMD-008", "SPU-EMD-009", "SPU-EMD-010", "SPU-EMD-011", "SPU-EMD-012"]
SECONDARY_PUC = ["SPU-EMD-013", "SPU-COM-001", "SPU-MED-001"]

# Triage level share and target time to triage in minutes (0 = did not wait)
TRIAGE = {0: 0.03, 1: 0.01, 2: 0.10, 3: 0.36, 4: 0.38, 5: 0.12}
TRIAGE_DELAY = {0: 15, 1: 1, 2: 6, 3: 18, 4: 35, 5: 55}

AGE_RANGES = [(0, 5, "00 to 05 Years old"), (6, 13, "06 to 13 Years old"), (14, 17, "14 to 17 Years old"),
              (18, 64, "18 to 64 Years old"), (65, 120, "65 Years and Older")]

END_TYPE = {
    "Admit": [("Discharge to other service within same facility", 0.85), ("Observation Unit", 0.15)],
    "Discharge": [("Routine discharge from an Emergency department acute facility", 1.0)],
    "Transfer": [("Discharge from ED acute facility to another acute healthcare facility", 0.3),
                 ("Discharge from ED acute facility to another healthcare facility", 0.7)],
    "Died": [("Died while still in Emergency department acute facility", 1.0)],
    "Self-Discharge with Indemnity": [("Self discharge from an ED acute facility with indemnity signed", 1.0)],
    "Self-Discharge without Indemnity": [("Self discharge from an ED acute facility without indemnity signed", 1.0)],
    "Did Not Wait": [("Self discharge from an ED acute facility without indemnity signed", 1.0)],
    "Not Applicable": [("Change of funder", 1.0)],
}

# Disposition mix by triage level (higher acuity, more admissions)
DISPOSITION = {
    1: {"Admit": 0.70, "Transfer": 0.15, "Died": 0.08, "Discharge": 0.07},
    2: {"Admit": 0.55, "Discharge": 0.35, "Transfer": 0.06, "Self-Discharge with Indemnity": 0.02, "Not Applicable": 0.01, "Died": 0.01},
    3: {"Admit": 0.35, "Discharge": 0.55, "Transfer": 0.05, "Self-Discharge with Indemnity": 0.03, "Self-Discharge without Indemnity": 0.01, "Not Applicable": 0.01},
    4: {"Discharge": 0.62, "Admit": 0.12, "Transfer": 0.18, "Self-Discharge with Indemnity": 0.04, "Self-Discharge without Indemnity": 0.03, "Not Applicable": 0.01},
    5: {"Discharge": 0.62, "Transfer": 0.25, "Admit": 0.04, "Self-Discharge with Indemnity": 0.04, "Self-Discharge without Indemnity": 0.04, "Not Applicable": 0.01},
}


def pick(g, d: dict):
    keys = list(d)
    w = np.array(list(d.values()), dtype=float)
    return keys[int(g.choice(len(keys), p=w / w.sum()))]


def hhmmss(minutes: int) -> str:
    minutes %= 24 * 60
    return f"{minutes // 60:02d}:{minutes % 60:02d}:00"


def presentation_minute(g) -> int:
    """Arrivals peak late morning to early evening and dip overnight."""
    hourly = np.array([2, 1.5, 1.2, 1, 1, 1.2, 2, 3.5, 5, 6, 6.5, 6.5, 6.2, 6, 6, 6, 6, 6, 5.8, 5.5, 5, 4.2, 3.4, 2.6])
    hour = int(g.choice(24, p=hourly / hourly.sum()))
    return hour * 60 + int(g.integers(0, 60))


def build() -> list[dict]:
    g = rng(SEED)
    rows = []
    for _ in range(N_ROWS):
        tl = pick(g, TRIAGE)
        age = int(np.clip(g.gamma(2.0, 20.0), 0, 99))
        age_range = next(label for lo, hi, label in AGE_RANGES if lo <= age <= hi)
        band_lo = min(age // 5 * 5, 85)
        age_band = "85 Years and Older" if band_lo == 85 else f"{band_lo:02d} to {band_lo + 4:02d} Years old"
        present = presentation_minute(g)
        delay = int(min(g.exponential(TRIAGE_DELAY[tl]), 240))
        if tl == 0:
            disp = "Did Not Wait"
            los = delay + int(g.integers(10, 120))
        else:
            disp = pick(g, DISPOSITION[tl])
            mean_hours = {"Admit": 6.0, "Transfer": 4.5, "Died": 3.0}.get(disp, 3.2)
            los = int(min(g.lognormal(np.log(mean_hours * 60), 0.5), 23 * 60 + 59))
            los = max(los, delay + 15)
        end_type = pick(g, dict(END_TYPE[disp]))
        followup = tl in (4, 5) and g.random() < 0.08
        rows.append({
            "Age Range": age_range,
            "Age Band": age_band,
            "PUC": g.choice(SECONDARY_PUC) if followup else g.choice(PRIMARY_PUC),
            "Triage Level": tl,
            "Triage Hour": hhmmss(present + delay),
            "Presentation Hour": hhmmss(present),
            "Length of Stay": hhmmss(los),
            "LoS>6hr": int(los > 360),
            "Attendance Description": "Did Not Wait" if tl == 0 else "Attended",
            "Service Type Code": "Followup" if followup else "First",
            "Accident": int(g.random() < (0.12 if age >= 65 else 0.3)),
            "Volume": 0 if followup else 1,
            "Event Counts": 1,
            "Facility": pick(g, FACILITIES),
            "Clinical Disposition": disp,
            "Event End Type Description": end_type,
        })
    return rows


def main() -> None:
    rows = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    # The query reads Windows-1252 with QuoteStyle.None, so no field may contain a comma
    with OUT.open("w", newline="", encoding="cp1252") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), quoting=csv.QUOTE_NONE)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows):,} rows to {OUT}")


if __name__ == "__main__":
    main()
