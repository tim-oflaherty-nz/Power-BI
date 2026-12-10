"""Synthetic sample data for the Radiology report.

Writes Radiology/SampleData/Radiology_Sample.xlsx with the seven named tables
the semantic model expects: Dim_Provider, Dim_Contract, Dim_Region,
Dim_Pricing, Dim_Date, Fact_Invoices and Fact_Procedures.

Providers, contracts, invoices, patients and dollar values are all invented.
The procedure codes and descriptions follow the generic radiology schedule
layout the report was built around; prices use an invented conversion rate.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from common import REPO_ROOT, fake_nhi, month_end, nz_financial_year, rng, write_xlsx_tables

SEED = 20240701
N_PROCEDURES = 30_000
RATE_PER_RVU = 68.40  # invented conversion factor, dollars per RVU
OUT = REPO_ROOT / "Radiology" / "SampleData" / "Radiology_Sample.xlsx"

PROVIDERS = {
    # name: (share of volume, invoice number style)
    "Matai Imaging": (0.40, "INV {n}"),
    "Pohutukawa Radiology": (0.18, "{n}"),
    "Rangiora Diagnostic Imaging": (0.11, "RD-{n}"),
    "Kauri Coast Radiology": (0.08, "INV {n}"),
    "Harakeke Imaging Centre": (0.06, "IV{n:010d}"),
    "Tui Valley Radiology": (0.05, "{n}"),
    "Ponga Medical Imaging": (0.04, "PMI{n}"),
    "Raupo Diagnostic Services": (0.04, "INV-{n}"),
    "Kawakawa X-Ray": (0.03, "{n}"),
    "Manuka Health Imaging": (0.01, "MHI {n}"),
}

# Contract periods. Late joiners only hold the later contracts.
PERIODS = [
    (dt.date(2021, 7, 1), dt.date(2022, 6, 30)),
    (dt.date(2022, 7, 1), dt.date(2023, 9, 30)),
    (dt.date(2023, 10, 1), dt.date(2024, 9, 30)),
]
LATE_JOINERS = {"Ponga Medical Imaging": 1, "Kawakawa X-Ray": 1, "Manuka Health Imaging": 2}

# Code, Xray Type, Procedure, Description, RVU, Anatomical Body Site, relative demand
PRICING = [
    ("A01", "Plain Film", "X-Ray", "Sternum X-Ray", 1.4, "Thoracic Region", 1),
    ("A02", "Plain Film", "X-Ray", "Sternoclavicular Joints X-Ray", 1.6, "Shoulder Region", 1),
    ("A03", "Plain Film", "X-Ray", "Clavicle X-Ray", 1.2, "Shoulder Region", 3),
    ("A04", "Plain Film", "X-Ray", "Acromioclavicular Joints X-Ray", 1.2, "Shoulder Region", 2),
    ("A05", "Plain Film", "X-Ray", "Scapula X-Ray", 1.2, "Shoulder Region", 1),
    ("A06", "Plain Film", "X-Ray", "Shoulder X-Ray", 1.3, "Shoulder Region", 20),
    ("A07", "Plain Film", "X-Ray", "Humerus X-Ray", 1.3, "Humeral Region", 4),
    ("A08", "Plain Film", "X-Ray", "Elbow Joint X-Ray", 1.1, "Elbow Region", 8),
    ("A09", "Plain Film", "X-Ray", "Forearm X-Ray", 1.1, "Forearm Region", 6),
    ("A10", "Plain Film", "X-Ray", "Hand/Wrist Joint X-Ray", 1.1, "Hand Region", 30),
    ("A11", "Plain Film", "X-Ray", "Hand/Wrist for Bone Age X-Ray", 1.1, "Hand Region", 1),
    ("A15", "Plain Film", "X-Ray", "Upper Limb (Infant) X-Ray", 1.3, "Arms", 1),
    ("A21", "Plain Film", "X-Ray", "Sacro-Iliac Joints X-Ray", 1.3, "Pelvic Region", 2),
    ("A22", "Plain Film", "X-Ray", "Pelvis or Both Hips [1 Projection] X-Ray", 1.3, "Pelvic Region", 40),
    ("A25", "Plain Film", "X-Ray", "Hip Joint [> 1 Projection] X-Ray", 1.4, "Pelvic Region", 12),
    ("A26", "Plain Film", "X-Ray", "Femur X-Ray", 1.3, "Femoral Region", 3),
    ("A27", "Plain Film", "X-Ray", "Knee Joint X-Ray", 1.2, "Knee Region", 30),
    ("A28", "Plain Film", "X-Ray", "Knee Joint [+ Intercondylar/Axial] X-Ray", 1.4, "Knee Region", 10),
    ("A29", "Plain Film", "X-Ray", "Tibia & Fibula X-Ray", 1.2, "Tibial Region", 5),
    ("A30", "Plain Film", "X-Ray", "Ankle Joint X-Ray", 1.3, "Ankle Region", 18),
    ("A32", "Plain Film", "X-Ray", "Foot X-Ray", 1.2, "Foot Region", 20),
    ("A40", "Plain Film", "X-Ray", "Lower Limb (Infant) X-Ray", 1.4, "Legs", 1),
    ("B01", "Head, neck and spine", "X-Ray", "Cervical Spine X-Ray", 1.5, "Spine", 12),
    ("B02", "Head, neck and spine", "X-Ray", "Thoracic Spine X-Ray", 1.4, "Spine", 8),
    ("B03", "Head, neck and spine", "X-Ray", "Lumbar Spine including Lumbosacral Joint X-Ray", 1.4, "Spine", 45),
    ("B04", "Head, neck and spine", "X-Ray", "Sacro-Coccygeal Spine X-Ray", 1.3, "Spine", 2),
    ("B08", "Head, neck and spine", "X-Ray", "Spine - Scoliosis views X-Ray", 1.5, "Spine", 2),
    ("B10", "Head, neck and spine", "X-Ray", "Skull X-Ray", 1.4, "Head", 1),
    ("B12", "Head, neck and spine", "X-Ray", "Nasal Bones X-Ray", 1.2, "Head", 1),
    ("B13", "Head, neck and spine", "X-Ray", "Facial Bones X-Ray", 1.3, "Head", 2),
    ("B21", "Head, neck and spine", "X-Ray", "Nasal Sinuses X-Ray", 1.1, "Head", 2),
    ("B33", "Head, neck and spine", "X-Ray", "Mandible, OPG or Lateral Cephalogram X-Ray", 1.5, "Mandible", 4),
    ("B34", "Head, neck and spine", "X-Ray", "Temporomandibular Joints X-Ray", 1.5, "Mandible", 1),
    ("B37", "Head, neck and spine", "X-Ray", "Pharynx X-Ray", 1.3, "Neck", 1),
    ("C06", "Chest, including breast", "X-Ray", "Chest (Single View) X-Ray", 1.3, "Thoracic Region", 15),
    ("C07", "Chest, including breast", "X-Ray", "Chest (> 1 View) X-Ray", 1.3, "Thoracic Region", 110),
    ("C08", "Chest, including breast", "X-Ray", "Chest & Thoracic Cage X-Ray", 1.6, "Thoracic Region", 6),
    ("D01", "GI, GU and obstetrics", "X-Ray", "Abdomen (Single Projection) X-Ray or KUB X-Ray", 1.3, "Abdominal Region", 10),
    ("D02", "GI, GU and obstetrics", "X-Ray", "Abdomen (> 1 Projection) X-Ray", 1.3, "Abdominal Region", 4),
    ("M01", "Whole Body", "X-Ray", "Additional X-Ray", 1.3, "Unspecified", 3),
    ("M02", "Throat", "X-Ray", "Barium Swallow/Meal X-Ray", 3.9, "Digestive System", 1),
    ("U01", "Ultrasound abdo and pelvis", "Ultrasound", "Abdomen Ultrasound", 3.1, "Abdominal Region", 60),
    ("U02", "Ultrasound abdo and pelvis", "Ultrasound", "Abdomen & Pelvis Ultrasound", 3.9, "Abdominal Region", 25),
    ("U03", "Ultrasound abdo and pelvis", "Ultrasound", "Renal Tracts Ultrasound", 2.9, "Abdominal Region", 15),
    ("U06", "Ultrasound abdo and pelvis", "Ultrasound", "Pelvis with Transabdominal Ultrasound", 2.9, "Pelvic Region", 8),
    ("U19", "Ultrasound infants", "Ultrasound", "Infant Miscellaneous Ultrasound", 2.9, "Miscellaneous", 1),
    ("U20", "Ultrasound various", "Ultrasound", "Thyroid/Neck Ultrasound", 2.9, "Neck", 12),
    ("U21", "Ultrasound various", "Ultrasound", "Scrotum & Testis Ultrasound", 2.9, "Pelvic Region", 6),
    ("U22", "Ultrasound various", "Ultrasound", "Groin Ultrasound", 2.9, "Pelvic Region", 4),
    ("U23", "Ultrasound various", "Ultrasound", "DVT Ultrasound", 2.9, "Cardiovascular", 20),
    ("U25", "Ultrasound various", "Ultrasound", "Chest Ultrasound", 2.9, "Thoracic Region", 2),
    ("U28", "Ultrasound various", "Ultrasound", "Additional Region Ultrasound", 2.1, "Miscellaneous", 5),
    ("U29", "Ultrasound various", "Ultrasound", "Miscellaneous Ultrasound", 2.9, "Miscellaneous", 8),
    ("U39", "Ultrasound skeletal", "Ultrasound", "Skeletal Miscellaneous Ultrasound", 3.1, "Musculoskeletal", 10),
    ("U42", "Ultrasound abdo and pelvis", "Ultrasound", "Pelvis (TA/TV) or Pelvis with Transvaginal Ultrasound", 2.9, "Pelvic Region", 55),
    ("U51", "Ultrasound various", "Ultrasound", "Parotid Ultrasound", 2.9, "Mandible", 1),
    ("U53", "Ultrasound various", "Ultrasound", "Salivary Gland Ultrasound", 2.9, "Head", 1),
    ("U55", "Ultrasound various", "Ultrasound", "Pregnancy Ultrasound Scans in Post Covid Patients", 3.1, "Obstetrical", 2),
]


def invoice_category(code: str, g: np.random.Generator) -> str:
    """Map a procedure to the invoice line it would be billed under."""
    if code.startswith("C0"):
        return "BPAC - Chest X-Rays"
    if code.startswith("U"):
        return g.choice(["BPAC - Non Urgent Ultrasounds", "BPAC - Ultrasounds", "BPAC - Referred Radiology"], p=[0.6, 0.25, 0.15])
    return g.choice(["POAC - Activity", "BPAC - Interim Radiology Services", "BPAC - Referred Radiology"], p=[0.6, 0.25, 0.15])


def build() -> dict[str, pd.DataFrame]:
    g = rng(SEED)

    # Pricing and region lookups
    pricing = pd.DataFrame(PRICING, columns=["Code", "Xray Type", "Procedure", "Description", "RVU", "Site", "Demand"])
    pricing["Max Pricing"] = (pricing["RVU"] * RATE_PER_RVU).round(2)
    dim_pricing = pricing[["Code", "Xray Type", "Procedure", "Description", "RVU", "Max Pricing"]]
    dim_region = pricing[["Description", "Site"]].rename(columns={"Description": "Procedure Description", "Site": "Anatomical Body Site"})

    # Date table, Jan 2020 to Dec 2026
    dates = pd.date_range("2020-01-01", "2026-12-31", freq="D")
    dim_date = pd.DataFrame({
        "Date": dates,
        "Year": dates.year,
        "Quarter": "Q" + dates.quarter.astype(str),
        "Month Number": dates.month,
        "Month Name": dates.strftime("%b"),
        "Month Year": dates.to_period("M").to_timestamp(),
        "Financial Year": [nz_financial_year(d.date()) for d in dates],
    })

    # Providers and contracts
    names = list(PROVIDERS)
    dim_provider = pd.DataFrame({"Provider Name": names})
    contracts = []
    for i, name in enumerate(names):
        base = 100 + i * 7
        for p_idx, (start, end) in enumerate(PERIODS):
            if p_idx < LATE_JOINERS.get(name, 0):
                continue
            contracts.append({"Contract Number": f"{base:06d}-{p_idx + 1:02d}", "Provider Name": name,
                              "Active From": pd.Timestamp(start), "Active To": pd.Timestamp(end)})
    dim_contract = pd.DataFrame(contracts)

    # Procedures: each provider's volume spread over its contracted months
    shares = np.array([PROVIDERS[n][0] for n in names])
    prov_idx = g.choice(len(names), size=N_PROCEDURES, p=shares / shares.sum())
    demand = pricing["Demand"].to_numpy(dtype=float)
    code_idx = g.choice(len(pricing), size=N_PROCEDURES, p=demand / demand.sum())

    rows = []
    last_day = dt.date(2024, 6, 30)
    for k in range(N_PROCEDURES):
        prov = names[prov_idx[k]]
        own = dim_contract[dim_contract["Provider Name"] == prov]
        start = own["Active From"].min().date()
        span = (min(own["Active To"].max().date(), last_day) - start).days
        # gentle growth over time: later dates slightly more likely
        offset = int(span * np.sqrt(g.random()))
        proc_date = start + dt.timedelta(days=offset)
        code = pricing.at[code_idx[k], "Code"]
        is_us = code.startswith("U")
        received = proc_date - dt.timedelta(days=int(g.gamma(2.0, 9.0 if is_us else 3.0)))
        referred = received - dt.timedelta(days=int(g.gamma(1.2, 2.0)))
        reported = proc_date + dt.timedelta(days=int(g.gamma(1.0, 1.5)))
        max_price = pricing.at[code_idx[k], "Max Pricing"]
        r = g.random()
        price = 0.0 if r < 0.03 else round(max_price * g.uniform(0.85, 0.99), 2) if r < 0.08 else max_price
        rows.append((prov, referred, received, proc_date, reported, price, code, invoice_category(code, g)))

    proc = pd.DataFrame(rows, columns=["Provider Name", "Referred On", "Received On", "Procedure Date", "Reported On",
                                       "Total Ex GST", "RANZCR X-Ray Code", "Category"])

    # Deliberate data quality issues so the report's cleaning logic has work to do
    bad = g.choice(len(proc), size=int(len(proc) * 0.004), replace=False)
    proc.loc[bad, "Referred On"] = proc.loc[bad, "Reported On"].map(lambda d: d.replace(year=d.year + 1) if not (d.month == 2 and d.day == 29) else d + dt.timedelta(days=365))
    nhi = fake_nhi(g, int(len(proc) * 0.7))
    proc["NHI"] = g.choice(nhi, size=len(proc))  # some patients have several procedures
    proc.loc[g.choice(len(proc), size=12, replace=False), "NHI"] = None

    # Invoices: one per provider, month and category, issued at month end
    proc["Invoice Date"] = proc["Procedure Date"].map(month_end)
    inv = (proc.groupby(["Provider Name", "Invoice Date", "Category"], as_index=False)["Total Ex GST"].sum()
           .sort_values(["Invoice Date", "Provider Name"]).reset_index(drop=True))
    counters = {n: 1000 + 37 * i for i, n in enumerate(names)}
    numbers = []
    for prov in inv["Provider Name"]:
        counters[prov] += int(g.integers(1, 4))
        numbers.append(PROVIDERS[prov][1].format(n=counters[prov]))
    inv["Invoice"] = numbers

    # A few lump-sum invoices with no procedure detail behind them
    extras = []
    for _ in range(40):
        prov = names[int(g.choice(len(names), p=shares / shares.sum()))]
        own = dim_contract[dim_contract["Provider Name"] == prov]
        d = month_end(own["Active From"].min().date() + dt.timedelta(days=int(g.integers(0, 700))))
        if d > last_day:
            continue
        counters[prov] += 1
        extras.append({"Provider Name": prov, "Invoice Date": d,
                       "Category": g.choice(["POAC - 24Hr Care", "POAC - ER Redirects"]),
                       "Total Ex GST": round(float(g.uniform(800, 9000)), 2),
                       "Invoice": PROVIDERS[prov][1].format(n=counters[prov])})
    inv = pd.concat([inv, pd.DataFrame(extras)], ignore_index=True)

    inv["Invoice Key"] = inv["Provider Name"] + " | " + inv["Invoice"]
    inv["Filed"] = inv["Invoice Date"].map(lambda d: (d + dt.timedelta(days=1)))
    # contract in force when the invoice was issued
    def contract_for(row):
        own = dim_contract[(dim_contract["Provider Name"] == row["Provider Name"])
                           & (dim_contract["Active From"] <= pd.Timestamp(row["Invoice Date"]))
                           & (dim_contract["Active To"] >= pd.Timestamp(row["Invoice Date"]))]
        return own["Contract Number"].iloc[0]
    inv["Provider Code"] = inv.apply(contract_for, axis=1)

    fact_invoices = pd.DataFrame({
        "Invoice Key": inv["Invoice Key"],
        "Provider": inv["Provider Name"],
        "Invoice": inv["Invoice"],
        "Invoice Details": inv["Category"],
        "Invoice Date": pd.to_datetime(inv["Invoice Date"]),
        "Filed": pd.to_datetime(inv["Filed"]),
        "Invoice GST Excl Total": inv["Total Ex GST"].round(2),
        "Provider Code": inv["Provider Code"],
    }).sort_values(["Invoice Date", "Provider"]).reset_index(drop=True)

    proc = proc.merge(inv[["Provider Name", "Invoice Date", "Category", "Invoice", "Invoice Key", "Filed"]],
                      on=["Provider Name", "Invoice Date", "Category"], how="left")
    fact_procedures = pd.DataFrame({
        "Filed": pd.to_datetime(proc["Filed"]),
        "Invoice Number": proc["Invoice"],
        "Invoice Key": proc["Invoice Key"],
        "Provider Name": proc["Provider Name"],
        "Referred On": pd.to_datetime(proc["Referred On"]),
        "Received On": pd.to_datetime(proc["Received On"]),
        "Procedure Date": pd.to_datetime(proc["Procedure Date"]),
        "Reported On": pd.to_datetime(proc["Reported On"]),
        "NHI": proc["NHI"],
        "Total Ex GST": proc["Total Ex GST"],
        "RANZCR X-Ray Code": proc["RANZCR X-Ray Code"],
    }).sort_values(["Procedure Date", "Provider Name"]).reset_index(drop=True)

    # Budgets set near each contract's actual spend so budget vs actual is meaningful
    spend = fact_invoices.groupby("Provider Code")["Invoice GST Excl Total"].sum()
    dim_contract["Total Agreement Budget"] = [
        float(round(max(spend.get(c, 50_000), 50_000) * g.uniform(0.92, 1.15), -3)) for c in dim_contract["Contract Number"]
    ]

    return {
        "Dim_Provider": dim_provider,
        "Dim_Contract": dim_contract,
        "Dim_Region": dim_region,
        "Dim_Pricing": dim_pricing,
        "Dim_Date": dim_date,
        "Fact_Invoices": fact_invoices,
        "Fact_Procedures": fact_procedures,
    }


def main() -> None:
    t = build()
    write_xlsx_tables(OUT, [
        ("Provider", "Dim_Provider", t["Dim_Provider"]),
        ("Contract", "Dim_Contract", t["Dim_Contract"]),
        ("Region", "Dim_Region", t["Dim_Region"]),
        ("Pricing", "Dim_Pricing", t["Dim_Pricing"]),
        ("Date", "Dim_Date", t["Dim_Date"]),
        ("Invoices", "Fact_Invoices", t["Fact_Invoices"]),
        ("Procedures", "Fact_Procedures", t["Fact_Procedures"]),
    ])
    for k, v in t.items():
        print(f"{k}: {len(v):,} rows")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
