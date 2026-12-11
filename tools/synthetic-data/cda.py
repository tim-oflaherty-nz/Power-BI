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
SPU_DEN_003_PRICE = {"COM1": 239.19, "COM2": 184.27, "COM3": 150.84}

# Schedule prices from the model's PUC table. None = paid within SPU-DEN-003, so $0.
SCHEDULE = {
    "SPU-DEN-003": None, "SPU-DEN-004": None, "SPU-DEN-005": 86.23, "SPU-DEN-007": 78.46, "SPU-DEN-008": 81.31, "SPU-DEN-010": 1046.65, "SPU-DEN-012": 207.09,
    "SPU-DEN-025": 33.31, "SPU-DEN-026": 153.77, "SPU-DEN-027": 105.26, "SPU-DEN-028": 79.13, "SPU-DEN-029": 103.75, "SPU-DEN-030": 127.69, "SPU-DEN-031": 143.32,
    "SPU-DEN-032": 94.04, "SPU-DEN-033": 126.46, "SPU-DEN-034": 27.41, "SPU-DEN-035": 99.97, "SPU-DEN-036": 49.96, "SPU-DEN-037": None, "SPU-DEN-039": None,
    "SPU-DEN-040": 78.53, "SPU-DEN-043": 12.38, "SPU-DEN-044": 48.15, "SPU-DEN-045": 32.40, "SPU-DEN-047": 321.22, "SPU-DEN-049": 113.02, "SPU-DEN-050": 113.02,
    "SPU-DEN-051": 321.22, "SPU-DEN-052": None, "SPU-DEN-053": 526.30, "SPU-DEN-054": None, "SPU-DEN-056": 139.27,
}
# Share of lines claimed at $0 because the item is bundled, by EQI band
ZERO_SHARE = {
    "SPU-DEN-028": [0.45, 0.78, 0.81], "SPU-DEN-034": [0.96, 0.97, 0.97], "SPU-DEN-043": [0.19, 0.89, 0.93],
    "SPU-DEN-039": [1, 1, 1], "SPU-DEN-005": [0.0, 0.30, 0.30],
}

# Items added to an annual check-up, with the chance each appears
CHECKUP_EXTRAS = {"SPU-DEN-039": 0.42, "SPU-DEN-037": 0.20, "SPU-DEN-052": 0.18, "SPU-DEN-054": 0.08, "SPU-DEN-034": 0.12, "SPU-DEN-028": 0.07, "SPU-DEN-029": 0.14,
                  "SPU-DEN-030": 0.015, "SPU-DEN-031": 0.018, "SPU-DEN-032": 0.025, "SPU-DEN-033": 0.025, "SPU-DEN-044": 0.06, "SPU-DEN-043": 0.015,
                  "SPU-DEN-026": 0.015, "SPU-DEN-040": 0.016, "SPU-DEN-036": 0.012, "SPU-DEN-047": 0.003,
                  "SPU-DEN-049": 0.002, "SPU-DEN-012": 0.0006, "SPU-DEN-010": 0.0012, "SPU-DEN-053": 0.002, "SPU-DEN-056": 0.0004}
EMERGENCY_EXTRAS = {"SPU-DEN-008": 0.30, "SPU-DEN-043": 0.20, "SPU-DEN-026": 0.17, "SPU-DEN-044": 0.14, "SPU-DEN-039": 0.14, "SPU-DEN-029": 0.13, "SPU-DEN-028": 0.11,
                    "SPU-DEN-025": 0.09, "SPU-DEN-032": 0.03, "SPU-DEN-033": 0.027, "SPU-DEN-031": 0.026, "SPU-DEN-049": 0.026, "SPU-DEN-036": 0.023,
                    "SPU-DEN-027": 0.003, "SPU-DEN-035": 0.04}
HIGH_CARIES_COURSE = {"SPU-DEN-028": (2, 6), "SPU-DEN-034": (0, 3), "SPU-DEN-029": (0, 2), "SPU-DEN-043": (0, 1), "SPU-DEN-032": (0, 1), "SPU-DEN-040": (0, 1)}

# Endodontic work is planned separately so SPU-DEN-050 and SPU-DEN-051 volumes sit in the
# range the RCT scenario slicers expect (SPU-DEN-050 target 800 to 2,000).
SPU_DEN_050_SHARE = 0.035   # patients with a permanent-tooth pulpotomy
SPU_DEN_051_SHARE = 0.065   # patients with molar root canal work
SPU_DEN_051_CANALS = (2, 4)  # SPU-DEN-051 is claimed per canal

# Relative claim volume by month, July to June (school-year and holiday pattern)
MONTH_WEIGHTS = [36, 41, 40, 49, 48, 31, 41, 60, 64, 62, 74, 46]


def random_weekday(g, year: int, month: int) -> dt.date:
    while True:
        d = dt.date(year, month, int(g.integers(1, 29)))
        if d.weekday() < 5 or g.random() < 0.05:
            return d


def price_for(code: str, eqi: str, g) -> float:
    if code == "SPU-DEN-003":
        return round(SPU_DEN_003_PRICE[eqi] * PRIOR_YEAR_FACTOR, 6)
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
            add(district, eqi, nhi, d, "SPU-DEN-003")
            for code, prob in CHECKUP_EXTRAS.items():
                if g.random() < prob:
                    add(district, eqi, nhi, d, code)
            if g.random() < 0.012:
                add(district, eqi, nhi, d, "SPU-DEN-004")

        # a high caries course: a SPU-DEN-007 visit then restorations over the following weeks
        if high_caries:
            y, m = months[int(g.choice(12, p=mw))]
            d = random_weekday(g, y, m)
            add(district, eqi, nhi, d, "SPU-DEN-007", sub="High Caries")
            for code, (lo, hi) in HIGH_CARIES_COURSE.items():
                for _ in range(int(g.integers(lo, hi + 1))):
                    add(district, eqi, nhi, min(d + dt.timedelta(days=int(g.integers(7, 60))), dt.date(2024, 6, 28)),
                        code, sub="High Caries")

        # endodontic treatment, in either claim type
        for code, share in (("SPU-DEN-050", SPU_DEN_050_SHARE), ("SPU-DEN-051", SPU_DEN_051_SHARE)):
            if g.random() < share:
                y, m = months[int(g.choice(12, p=mw))]
                d = random_weekday(g, y, m)
                ctype = "SDSA" if g.random() < 0.2 else "OHSA"
                reps = 1 if code == "SPU-DEN-050" else int(g.integers(SPU_DEN_051_CANALS[0], SPU_DEN_051_CANALS[1] + 1))
                for _ in range(reps):
                    add(district, eqi, nhi, d, code, claim_type=ctype)

        # emergency (SDSA) visits
        for _ in range(int(g.poisson(0.17))):
            y, m = months[int(g.choice(12, p=mw))]
            d = random_weekday(g, y, m)
            add(district, eqi, nhi, d, "SPU-DEN-005", claim_type="SDSA")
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
