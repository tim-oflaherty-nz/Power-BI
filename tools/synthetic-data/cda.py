"""Synthetic sample data for the CDA (Combined Dental Agreement) report.

Writes CDA/SampleData/CDA_Sample.xlsx with one named table, CDAData, holding
claim lines for the 2023/24 financial year in the shape the model expects.

Districts, patients and claims are invented. Claim values follow the public
schedule prices held in the model's PUC and EQI Band tables, deflated by the
2.5% uplift the model applies, so the scenario pages behave as designed.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from common import REPO_ROOT, rng, write_xlsx_tables

SEED = 20230701
N_PATIENTS = 24_000
OUT = REPO_ROOT / "CDA" / "SampleData" / "CDA_Sample.xlsx"
PRIOR_YEAR_FACTOR = 1 / 1.025  # claims were paid at last year's prices

# District: (region, relative population)
DISTRICTS = {
    "Aquila": ("Ward 1", 1.6), "Borealis": ("Ward 1", 1.4), "Corvus": ("Ward 1", 0.6), "Draco": ("Ward 1", 0.9),
    "Electra": ("Ward 2", 1.1), "Fornax": ("Ward 2", 0.7), "Gemini": ("Ward 2", 0.4), "Hydra": ("Ward 2", 0.3),
    "Indus": ("Ward 3", 0.6), "Lyra": ("Ward 3", 0.4), "Mensa": ("Ward 3", 0.3), "Norma": ("Ward 3", 0.2),
    "Orion": ("Ward 4", 1.1), "Pavo": ("Ward 4", 0.6), "Sagitta": ("Ward 4", 0.3), "Vela": ("Ward 4", 0.2),
}
# Share of patients in each EQI band (COM1 highest need) by region
EQI_BY_REGION = {
    "Ward 1": [0.36, 0.21, 0.43], "Ward 2": [0.34, 0.37, 0.29],
    "Ward 3": [0.15, 0.16, 0.69], "Ward 4": [0.17, 0.30, 0.53],
}
EQI_CODES = ["COM1", "COM2", "COM3"]
CON1_PRICE = {"COM1": 239.19, "COM2": 184.27, "COM3": 150.84}

# Schedule prices from the model's PUC table. None = paid within CON1, so $0.
SCHEDULE = {
    "CON1": None, "CON2": None, "CON3": 86.23, "CON5": 78.46, "CRN1": 81.31, "CRN3": 1046.65, "CRN5": 207.09,
    "EMD1": 33.31, "EXT1": 153.77, "EXT3": 105.26, "FIL1": 79.13, "FIL2": 103.75, "FIL3": 127.69, "FIL4": 143.32,
    "FIL5": 94.04, "FIL6": 126.46, "FIS1": 27.41, "MSO1": 99.97, "MSO2": 49.96, "OPT1": None, "PBW1": None,
    "PDT1": 78.53, "RAD1": 12.38, "RAD2": 48.15, "RAD3": 32.40, "RCT1": 321.22, "RCT3": 113.02, "RCT4": 113.02,
    "RCT5": 321.22, "SCL1": None, "SPLT": 526.30, "TOP1": None, "VEN2": 139.27,
}
# Share of lines claimed at $0 because the item is bundled, by EQI band
ZERO_SHARE = {
    "FIL1": [0.45, 0.78, 0.81], "FIS1": [0.96, 0.97, 0.97], "RAD1": [0.19, 0.89, 0.93],
    "PBW1": [1, 1, 1], "CON3": [0.0, 0.30, 0.30],
}

# Items added to an annual check-up, with the chance each appears
CHECKUP_EXTRAS = {"PBW1": 0.42, "OPT1": 0.20, "SCL1": 0.18, "TOP1": 0.08, "FIS1": 0.12, "FIL1": 0.07, "FIL2": 0.14,
                  "FIL3": 0.015, "FIL4": 0.018, "FIL5": 0.025, "FIL6": 0.025, "RAD2": 0.06, "RAD1": 0.015,
                  "EXT1": 0.015, "PDT1": 0.016, "MSO2": 0.012, "RCT1": 0.003,
                  "RCT3": 0.002, "CRN5": 0.0006, "CRN3": 0.0012, "SPLT": 0.002, "VEN2": 0.0004}
EMERGENCY_EXTRAS = {"CRN1": 0.30, "RAD1": 0.20, "EXT1": 0.17, "RAD2": 0.14, "PBW1": 0.14, "FIL2": 0.13, "FIL1": 0.11,
                    "EMD1": 0.09, "FIL5": 0.03, "FIL6": 0.027, "FIL4": 0.026, "RCT3": 0.026, "MSO2": 0.023,
                    "EXT3": 0.003, "MSO1": 0.04}
HIGH_CARIES_COURSE = {"FIL1": (2, 6), "FIS1": (0, 3), "FIL2": (0, 2), "RAD1": (0, 1), "FIL5": (0, 1), "PDT1": (0, 1)}

# Endodontic work is planned separately so RCT4 and RCT5 volumes sit in the
# range the RCT scenario slicers expect (RCT4 target 800 to 2,000).
RCT4_SHARE = 0.035   # patients with a permanent-tooth pulpotomy
RCT5_SHARE = 0.065   # patients with molar root canal work
RCT5_CANALS = (2, 4)  # RCT5 is claimed per canal

# Relative claim volume by month, July to June (school-year and holiday pattern)
MONTH_WEIGHTS = [36, 41, 40, 49, 48, 31, 41, 60, 64, 62, 74, 46]


def random_weekday(g, year: int, month: int) -> dt.date:
    while True:
        d = dt.date(year, month, int(g.integers(1, 29)))
        if d.weekday() < 5 or g.random() < 0.05:
            return d


def price_for(code: str, eqi: str, g) -> float:
    if code == "CON1":
        return round(CON1_PRICE[eqi] * PRIOR_YEAR_FACTOR, 6)
    sched = SCHEDULE[code]
    if sched is None:
        return 0.0
    zero = ZERO_SHARE.get(code)
    if zero and g.random() < zero[EQI_CODES.index(eqi)]:
        return 0.0
    return round(sched * PRIOR_YEAR_FACTOR, 6)


def build() -> pd.DataFrame:
    g = rng(SEED)
    names = list(DISTRICTS)
    pop = np.array([DISTRICTS[d][1] for d in names])
    months = [(2023, m) for m in range(7, 13)] + [(2024, m) for m in range(1, 7)]
    mw = np.array(MONTH_WEIGHTS, dtype=float) / sum(MONTH_WEIGHTS)

    lines = []

    def add(district, eqi, nhi, d, code, claim_type="OHSA", sub=None):
        lines.append((district, DISTRICTS[district][0], eqi, claim_type, sub, nhi, code, d, 1, price_for(code, eqi, g), district))

    for p in range(N_PATIENTS):
        district = names[int(g.choice(len(names), p=pop / pop.sum()))]
        region = DISTRICTS[district][0]
        eqi = EQI_CODES[int(g.choice(3, p=EQI_BY_REGION[region]))]
        nhi = f"SP{p + 100000:06d}"
        high_caries = g.random() < 0.025 and eqi != "COM3"

        # annual check-up for most enrolled patients
        if g.random() < 0.88:
            y, m = months[int(g.choice(12, p=mw))]
            d = random_weekday(g, y, m)
            add(district, eqi, nhi, d, "CON1")
            for code, prob in CHECKUP_EXTRAS.items():
                if g.random() < prob:
                    add(district, eqi, nhi, d, code)
            if g.random() < 0.012:
                add(district, eqi, nhi, d, "CON2")

        # a high caries course: a CON5 visit then restorations over the following weeks
        if high_caries:
            y, m = months[int(g.choice(12, p=mw))]
            d = random_weekday(g, y, m)
            add(district, eqi, nhi, d, "CON5", sub="High Caries")
            for code, (lo, hi) in HIGH_CARIES_COURSE.items():
                for _ in range(int(g.integers(lo, hi + 1))):
                    add(district, eqi, nhi, min(d + dt.timedelta(days=int(g.integers(7, 60))), dt.date(2024, 6, 28)),
                        code, sub="High Caries")

        # endodontic treatment, in either claim type
        for code, share in (("RCT4", RCT4_SHARE), ("RCT5", RCT5_SHARE)):
            if g.random() < share:
                y, m = months[int(g.choice(12, p=mw))]
                d = random_weekday(g, y, m)
                ctype = "SDSA" if g.random() < 0.2 else "OHSA"
                reps = 1 if code == "RCT4" else int(g.integers(RCT5_CANALS[0], RCT5_CANALS[1] + 1))
                for _ in range(reps):
                    add(district, eqi, nhi, d, code, claim_type=ctype)

        # emergency (SDSA) visits
        for _ in range(int(g.poisson(0.17))):
            y, m = months[int(g.choice(12, p=mw))]
            d = random_weekday(g, y, m)
            add(district, eqi, nhi, d, "CON3", claim_type="SDSA")
            for code, prob in EMERGENCY_EXTRAS.items():
                if g.random() < prob:
                    add(district, eqi, nhi, d, code, claim_type="SDSA")

    df = pd.DataFrame(lines, columns=["District", "Region", "EQI Code", "Claim Type", "Claim Sub Type", "NHI",
                                      "Sub Benefit Code", "Date of Service", "Volume", "GST Exc.", "Funder"])

    # A handful of reversals: a negative line cancelling an earlier claim
    rev = df[df["GST Exc."] > 0].sample(n=20, random_state=SEED).copy()
    rev["Volume"] = -1
    rev["GST Exc."] = -rev["GST Exc."]
    rev["Date of Service"] = rev["Date of Service"].map(lambda d: min(d + dt.timedelta(days=14), dt.date(2024, 6, 30)))
    df = pd.concat([df, rev], ignore_index=True)

    df["Date of Service"] = pd.to_datetime(df["Date of Service"])
    return df.sort_values(["Date of Service", "District", "NHI"]).reset_index(drop=True)


def main() -> None:
    df = build()
    write_xlsx_tables(OUT, [("CDA Data", "CDAData", df)])
    print(f"CDAData: {len(df):,} rows, {df['NHI'].nunique():,} patients")
    print(df["Sub Benefit Code"].value_counts().head(12).to_dict())
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
