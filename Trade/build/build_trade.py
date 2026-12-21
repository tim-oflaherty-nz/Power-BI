"""Build the combined Trade projects (imports and exports in one model).

Usage:  python3 build_trade.py <Trade folder> [--win-root C:\\path\\to\\Trade]

Writes two Power BI projects beside the existing Imports and Exports folders:
  Trade-AllCountries\\trade-allcountries.pbip   reads the full all-country files
  Trade-4Markets\\trade-4markets.pbip           reads the four-market SampleData files
Both come from the same model and measures. The four-market project leaves out the
pages and visuals that only make sense with all countries.
Existing Imports and Exports folders are not changed.
"""
import json, os, re, shutil, sys, textwrap, uuid

TRADE = sys.argv[1]
WIN_ROOT = r"C:\Users\Tim\source\repos\Power-BI\Trade"
if "--win-root" in sys.argv:
    WIN_ROOT = sys.argv[sys.argv.index("--win-root") + 1]
NS = uuid.UUID("5d1f0f0e-7b0a-4b9e-9a55-3f0a6c1d2e77")


def lt(name):
    return str(uuid.uuid5(NS, name))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def jwrite(path, obj):
    write(path, json.dumps(obj, indent=2) + "\n")


def qn(name):
    return name if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name) else "'%s'" % name


# =====================================================================
# MEASURES
# =====================================================================
MEASURES = []  # (name, expr, fmt, folder, desc)

MONEY = r"\$#,0;-\$#,0;\$0"
PCT = "0.0%"
CHG = "+0.0%;-0.0%;0.0%"
INT = "#,0"


def M(name, expr, fmt=None, folder="Value", desc=None):
    assert name not in [m[0] for m in MEASURES], name
    MEASURES.append((name, textwrap.dedent(expr).strip("\n"), fmt, folder, desc))


WIN = "FILTER ( ALL ( 'Date'[Date] ), 'Date'[Date] >= [Window Start] && 'Date'[Date] <= [Window End] )"
L12 = "FILTER ( ALL ( 'Date'[Date] ), 'Date'[Date] > EOMONTH ( [Window End], -12 ) && 'Date'[Date] <= [Window End] )"
C12 = "FILTER ( ALL ( 'Date'[Date] ), 'Date'[Date] > EOMONTH ( [Compare End], -12 ) && 'Date'[Date] <= [Compare End] )"

# ---- selections (disconnected slicer tables) ----
M("Sel Years", "SELECTEDVALUE ( Period[Years], 1 )", "0", "Selection", "Years chosen in the Period slicer. Defaults to 1.")
M("Sel Window", 'SELECTEDVALUE ( \'Window Basis\'[Basis], "Rolling 12 months" )', None, "Selection",
  "Window basis chosen in the slicer. Defaults to rolling 12 months.")
M("Sel Import Basis", 'SELECTEDVALUE ( \'Import Basis\'[Basis], "CIF" )', None, "Selection",
  "Import valuation chosen in the slicer. Defaults to CIF.")
M("Min Base Value", "SELECTEDVALUE ( 'Min Base'[Value], 0 )", MONEY, "Selection",
  "Smallest comparison-period value for which a percentage change is shown. Defaults to none.")

# ---- info ----
M("Latest Data Month", """
    MAX (
        CALCULATE ( MAX ( Imports[MonthDate] ), REMOVEFILTERS () ),
        CALCULATE ( MAX ( Exports[MonthDate] ), REMOVEFILTERS () )
    )""", "mmmm yyyy", "Info")
M("Last Full Year", """
    VAR L = [Latest Data Month]
    RETURN IF ( MONTH ( L ) = 12, YEAR ( L ), YEAR ( L ) - 1 )""", "0", "Info",
  "Latest calendar year with all 12 months loaded")
M("Window End", """
    VAR L = [Latest Data Month]
    RETURN
        IF (
            [Sel Window] = "Calendar years",
            DATE ( [Last Full Year], 12, 31 ),
            EOMONTH ( L, 0 )
        )""", "d mmm yyyy", "Window",
  "Last day of the window. Rolling: end of the latest month with data. Calendar years: 31 December of the last full year.")
M("Window Start", "EOMONTH ( [Window End], -12 * [Sel Years] ) + 1", "d mmm yyyy", "Window",
  "First day of the selected number of years ending at the window end")
M("Compare End", "EOMONTH ( [Window End], -12 * [Sel Years] )", "d mmm yyyy", "Window",
  "End of the 12 months used as the comparison for change measures: the selected number of years before the window end")
M("Provisional Exports FOB", 'CALCULATE ( [Total Exports FOB], Exports[Status] = "Provisional" )', MONEY, "Info")
M("Provisional Imports Value", 'CALCULATE ( [Imports Value], Imports[Status] = "Provisional" )', MONEY, "Info")
M("Data Note", """
    VAR Latest = [Latest Data Month]
    VAR Prov =
        COALESCE (
            CALCULATE ( MIN ( Imports[MonthDate] ), Imports[Status] = "Provisional", REMOVEFILTERS () ),
            CALCULATE ( MIN ( Exports[MonthDate] ), Exports[Status] = "Provisional", REMOVEFILTERS () )
        )
    RETURN
        "Data to " & FORMAT ( Latest, "mmmm yyyy" )
            & IF ( NOT ISBLANK ( Prov ), ". " & FORMAT ( Prov, "mmmm yyyy" ) & " onward is provisional.", "." )
            & " Values NZD. Exports FOB, imports " & [Sel Import Basis] & ". @@SCOPE@@"
    """, None, "Info")
M("Countries Count", "DISTINCTCOUNT ( Country[Country] )", INT, "Info")

# ---- base values ----
M("Total Exports FOB", "SUM ( Exports[TotalFOB] )", MONEY, "Value", "Domestic exports plus re-exports, NZD FOB")
M("Domestic Exports FOB", "SUM ( Exports[DomesticFOB] )", MONEY, "Value", "Exports of New Zealand-produced goods, NZD FOB")
M("Re-exports FOB", "SUM ( Exports[ReexportFOB] )", MONEY, "Value", "Goods imported and then exported without substantial change, NZD FOB")
M("Re-export Share %", "DIVIDE ( [Re-exports FOB], [Total Exports FOB] )", PCT, "Value")
M("Imports CIF", "SUM ( Imports[CIF] )", MONEY, "Value", "Cost, insurance and freight value, NZD")
M("Imports VFD", "SUM ( Imports[VFD] )", MONEY, "Value", "Value for duty, NZD")
M("Imports Value", 'IF ( [Sel Import Basis] = "VFD", [Imports VFD], [Imports CIF] )', MONEY, "Value",
  "Imports on the basis chosen in the Import basis slicer (CIF or VFD)")
M("Freight and Insurance", "[Imports CIF] - [Imports VFD]", MONEY, "Value")
M("Freight Gap %", "DIVIDE ( [Freight and Insurance], [Imports VFD] )", PCT, "Value",
  "Approximate freight and insurance as a share of value for duty")
M("Trade Balance", """
    VAR E = [Total Exports FOB]
    VAR I = [Imports Value]
    RETURN IF ( ISBLANK ( E ) && ISBLANK ( I ), BLANK (), COALESCE ( E, 0 ) - COALESCE ( I, 0 ) )""", MONEY, "Value",
  "Exports FOB less imports on the chosen basis (CIF or VFD). Positive is a surplus.")
M("Total Trade", """
    VAR E = [Total Exports FOB]
    VAR I = [Imports Value]
    RETURN IF ( ISBLANK ( E ) && ISBLANK ( I ), BLANK (), COALESCE ( E, 0 ) + COALESCE ( I, 0 ) )""", MONEY, "Value",
  "Exports FOB plus imports on the chosen basis")
M("Export Quantity", "IF ( HASONEVALUE ( Exports[UOM] ), SUM ( Exports[TotalQty] ) )", INT, "Value",
  "Total exports quantity. Only returns a value when a single unit of measure is in context")
M("Import Quantity", "IF ( HASONEVALUE ( Imports[UOM] ), SUM ( Imports[Qty] ) )", INT, "Value",
  "Imports quantity. Only returns a value when a single unit of measure is in context")
M("FOB Share %", "DIVIDE ( [Total Exports FOB], CALCULATE ( [Total Exports FOB], ALLSELECTED ( HS ), ALLSELECTED ( Country ) ) )", PCT)
M("Imports Share %", "DIVIDE ( [Imports Value], CALCULATE ( [Imports Value], ALLSELECTED ( HS ), ALLSELECTED ( Country ) ) )", PCT)

# ---- time (same patterns as the original reports) ----
TIME = [
    # key, base, PY name, YoY name, YTD name, PY YTD name, YTD YoY name, Rolling name
    ("Exports", "[Total Exports FOB]", "Total Exports FOB PY", "FOB YoY %", "Total Exports FOB YTD", "Total Exports FOB PY YTD",
     "FOB YTD YoY %", "Total Exports FOB Rolling 12m"),
    ("Imports", "[Imports Value]", "Imports Value PY", "Imports YoY %", "Imports Value YTD", "Imports Value PY YTD",
     "Imports YTD YoY %", "Imports Value Rolling 12m"),
    ("Balance", "[Trade Balance]", "Trade Balance PY", "Trade Balance YoY %", "Trade Balance YTD", "Trade Balance PY YTD",
     "Trade Balance YTD YoY %", "Trade Balance Rolling 12m"),
]
for key, base, py, yoy, ytd, pyytd, ytdyoy, roll in TIME:
    M(py, "CALCULATE ( %s, SAMEPERIODLASTYEAR ( 'Date'[Date] ) )" % base, MONEY, "Time")
    M(yoy, "DIVIDE ( %s - [%s], ABS ( [%s] ) )" % (base, py, py), CHG, "Time")
    M(ytd, "CALCULATE ( %s, DATESYTD ( 'Date'[Date] ) )" % base, MONEY, "Time")
    M(pyytd, """
        VAR Latest = [Latest Data Month]
        VAR Cap = IF ( MAX ( 'Date'[Year] ) = YEAR ( Latest ), MONTH ( Latest ), 12 )
        RETURN
            CALCULATE ( %s, DATESYTD ( SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), 'Date'[Month Number] <= Cap )""" % base,
      MONEY, "Time", "Prior-year YTD, capped at the latest month with data so a part year compares like for like")
    M(ytdyoy, "DIVIDE ( [%s] - [%s], ABS ( [%s] ) )" % (ytd, pyytd, pyytd), CHG, "Time")
    M(roll, "CALCULATE ( %s, DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -12, MONTH ) )" % base, MONEY, "Time")

# ---- window measures: value over N years, latest 12 months, comparison 12 months, change ----
METRICS = [  # key, base, positive-only for bottom ranks
    ("Exports", "[Total Exports FOB]", True),
    ("Imports", "[Imports Value]", True),
    ("Balance", "[Trade Balance]", False),
    ("Total Trade", "[Total Trade]", True),
    ("Re-exports", "[Re-exports FOB]", True),
]
for key, base, pos in METRICS:
    M(f"{key} Window Value", f"CALCULATE ( {base}, REMOVEFILTERS ( 'Date' ), {WIN} )", MONEY, "Window",
      "Value over the selected number of years ending at the window end")
    M(f"{key} Latest 12m", f"CALCULATE ( {base}, REMOVEFILTERS ( 'Date' ), {L12} )", MONEY, "Window",
      "Value for the 12 months ending at the window end")
    M(f"{key} Compare 12m", f"CALCULATE ( {base}, REMOVEFILTERS ( 'Date' ), {C12} )", MONEY, "Window",
      "Value for the 12 months ending the selected number of years before the window end")
    M(f"{key} Change", f"[{key} Latest 12m] - [{key} Compare 12m]", MONEY, "Window")
    M(f"{key} Change %", f"""
        VAR C = [{key} Compare 12m]
        RETURN IF ( ABS ( C ) >= [Min Base Value], DIVIDE ( [{key} Change], ABS ( C ) ) )""", CHG, "Window",
      "Change over the selected years, hidden where the comparison value is below the Min base slicer")


# ---- import use (BEC) ----
CAP, INTER, CONS, OTH = "Capital goods", "Intermediate goods", "Consumption goods", "Other and unclassified"
_ALLB = "CALCULATE ( [Imports Window Value], REMOVEFILTERS ( BEC ) )"
M("Imports Share of Window", f"DIVIDE ( [Imports Window Value], {_ALLB} )", PCT, "Import use",
  "Share of imports in the window, within all categories shown")
for nm, cat in (("Capital Goods", CAP), ("Intermediate Goods", INTER), ("Consumption Goods", CONS), ("Unclassified", OTH)):
    crit = 'BEC[Broad Category] = "%s"' % cat
    M(f"{nm} Share of Imports", f"DIVIDE ( CALCULATE ( [Imports Window Value], REMOVEFILTERS ( BEC ), {crit} ), {_ALLB} )", PCT, "Import use",
      f"{cat} as a share of imports in the window")
M("Imports Share Latest 12m", "DIVIDE ( [Imports Latest 12m], CALCULATE ( [Imports Latest 12m], REMOVEFILTERS ( BEC ) ) )", PCT, "Import use")
M("Imports Share Compare 12m", "DIVIDE ( [Imports Compare 12m], CALCULATE ( [Imports Compare 12m], REMOVEFILTERS ( BEC ) ) )", PCT, "Import use")
M("Imports Share Change (pts)", "VAR L = [Imports Share Latest 12m] VAR C = [Imports Share Compare 12m] RETURN IF ( NOT ISBLANK ( L ) && NOT ISBLANK ( C ), ( L - C ) * 100 )",
  "+0.0;-0.0;0.0", "Import use", "Change in share of imports, in percentage points, over the selected years")

# ---- ranks, top and bottom, movers ----
DIMS = [("chapter", "HS[Chapter]"), ("country", "Country[Country]")]
RANKED = ["Exports", "Imports", "Balance", "Total Trade", "Re-exports"]
POS = {k: p for k, b, p in METRICS}
for dname, dcol in DIMS:
    for key in RANKED:
        W = f"[{key} Window Value]"
        M(f"{key} Rank ({dname})", f"""
            VAR V = {W}
            RETURN
                IF (
                    NOT ISBLANK ( V ),
                    RANKX ( FILTER ( ALLSELECTED ( {dcol} ), NOT ISBLANK ( {W} ) ), {W}, V, DESC, DENSE )
                )""", "0", "Rank")
        cond = f"{W} > 0" if POS[key] else f"NOT ISBLANK ( {W} )"
        M(f"{key} Rank Low ({dname})", f"""
            VAR V = {W}
            RETURN
                IF (
                    NOT ISBLANK ( V ) && {cond.replace(W, 'V')},
                    RANKX ( FILTER ( ALLSELECTED ( {dcol} ), {cond} ), {W}, V, ASC, DENSE )
                )""", "0", "Rank")
        R = f"[{key} Rank ({dname})]"
        RL = f"[{key} Rank Low ({dname})]"
        M(f"{key} Top 5 ({dname})", f"VAR R = {R} RETURN IF ( NOT ISBLANK ( R ) && R <= 5, {W} )", MONEY, "Rank")
        M(f"{key} Top 10 ({dname})", f"VAR R = {R} RETURN IF ( NOT ISBLANK ( R ) && R <= 10, {W} )", MONEY, "Rank")
        M(f"{key} Bottom 5 ({dname})", f"VAR R = {RL} RETURN IF ( NOT ISBLANK ( R ) && R <= 5, {W} )", MONEY, "Rank")
        M(f"{key} Top and Bottom 5 ({dname})", f"""
            VAR R = {R}
            VAR RL = {RL}
            RETURN IF ( ( NOT ISBLANK ( R ) && R <= 5 ) || ( NOT ISBLANK ( RL ) && RL <= 5 ), {W} )""", MONEY, "Rank")
        CH = f"[{key} Change]"
        M(f"{key} Mover Rank ({dname})", f"""
            VAR C = {CH}
            RETURN
                IF (
                    NOT ISBLANK ( C ),
                    RANKX ( FILTER ( ALLSELECTED ( {dcol} ), NOT ISBLANK ( {CH} ) ), ABS ( {CH} ), ABS ( C ), DESC, DENSE )
                )""", "0", "Rank")
        M(f"{key} Top Movers ({dname})", f"""
            VAR R = [{key} Mover Rank ({dname})]
            RETURN IF ( NOT ISBLANK ( R ) && R <= 10, {CH} )""", MONEY, "Rank",
          "Change for the ten biggest movers by absolute dollar change")

# partner ranks over the latest and comparison 12 months
for lab, meas in (("Latest 12m", "[Total Trade Latest 12m]"), ("Compare 12m", "[Total Trade Compare 12m]")):
    M(f"Partner Rank {lab}", f"""
        VAR V = {meas}
        RETURN
            IF (
                NOT ISBLANK ( V ),
                RANKX ( FILTER ( ALLSELECTED ( Country[Country] ), NOT ISBLANK ( {meas} ) ), {meas}, V, DESC, DENSE )
            )""", "0", "Rank")
M("Partner Rank Change", """
    VAR A = [Partner Rank Compare 12m]
    VAR B = [Partner Rank Latest 12m]
    RETURN IF ( NOT ISBLANK ( A ) && NOT ISBLANK ( B ), A - B )""", "+0;-0;0", "Rank",
  "Places gained (positive) or lost (negative) between the comparison 12 months and the latest 12 months")
for lab, expr in (
    ("Partner Exports (Top 10)", "[Exports Window Value]"),
    ("Partner Imports (Top 10)", "[Imports Window Value]"),
    ("Partner Total Trade (Top 10)", "[Total Trade Window Value]"),
    ("Partner Balance (Top 10)", "[Balance Window Value]"),
    ("Partner Rank Change (Top 10)", "[Partner Rank Change]"),
):
    M(lab, f"""
        VAR R = [Total Trade Rank (country)]
        RETURN IF ( NOT ISBLANK ( R ) && R <= 10, {expr} )""", MONEY if "Rank" not in lab else "+0;-0;0", "Rank")
M("Partner Rank Latest 12m (Top 10)", """
    VAR R = [Total Trade Rank (country)]
    RETURN IF ( HASONEVALUE ( Country[Country] ) && NOT ISBLANK ( R ) && R <= 10, [Partner Rank Latest 12m] )""", "0", "Rank",
  "Rank on the latest 12 months, shown only for the ten largest partners over the selected years")
M("Emerging Threshold", "10000000", MONEY, "Window", "Annual trade value at which a country counts as a significant partner")
M("Partner First Year Above Threshold", """
    MINX (
        FILTER (
            ALL ( 'Date'[Year] ),
            VAR Y = 'Date'[Year]
            RETURN CALCULATE ( [Total Trade], REMOVEFILTERS ( 'Date' ), 'Date'[Year] = Y ) >= [Emerging Threshold]
        ),
        'Date'[Year]
    )""", "0", "Rank", "First calendar year in which total trade with the country reached the threshold")
M("Exports Items Traded", f"CALCULATE ( DISTINCTCOUNT ( Exports[HS10] ), REMOVEFILTERS ( 'Date' ), {WIN} )", INT, "Concentration",
  "HS10 items with an export line in the window")
M("Imports Items Traded", f"CALCULATE ( DISTINCTCOUNT ( Imports[HS10] ), REMOVEFILTERS ( 'Date' ), {WIN} )", INT, "Concentration",
  "HS10 items with an import line in the window")

# ---- growth streaks and rank by year (chapter) ----
for key, base in (("Exports", "[Total Exports FOB]"), ("Imports", "[Imports Value]")):
    M(f"{key} Growth Streak", f"""
        VAR LastY = [Last Full Year]
        VAR T =
            ADDCOLUMNS (
                FILTER ( ALL ( 'Date'[Year] ), 'Date'[Year] > 2015 && 'Date'[Year] <= LastY ),
                "UpFlag",
                    VAR Y = 'Date'[Year]
                    RETURN
                        IF (
                            CALCULATE ( {base}, REMOVEFILTERS ( 'Date' ), 'Date'[Year] = Y )
                                > CALCULATE ( {base}, REMOVEFILTERS ( 'Date' ), 'Date'[Year] = Y - 1 ),
                            1,
                            0
                        )
            )
        VAR LastDown = MAXX ( FILTER ( T, [UpFlag] = 0 ), 'Date'[Year] )
        RETURN IF ( ISBLANK ( {base} ), BLANK (), IF ( ISBLANK ( LastDown ), COUNTROWS ( T ), LastY - LastDown ) )""",
      "0", "Rank", "Consecutive full years of growth up to the last full year")
    M(f"{key} Rank in Year", f"""
        VAR V = {base}
        RETURN
            IF (
                NOT ISBLANK ( V ),
                RANKX ( FILTER ( ALLSELECTED ( HS[Chapter] ), NOT ISBLANK ( {base} ) ), {base}, V, DESC, DENSE )
            )""", "0", "Rank", "Chapter rank by value in the year shown")
    M(f"{key} Top 10 Rank in Year", f"""
        VAR R = [{key} Rank in Year]
        RETURN IF ( NOT ISBLANK ( R ) && R <= 10, R )""", "0", "Rank")

# ---- concentration ----
for key, base in (("Exports", "[Total Exports FOB]"), ("Imports", "[Imports Value]")):
    for n in (3, 5):
        M(f"{key} Top {n} Share", f"""
            VAR Tot = CALCULATE ( {base}, REMOVEFILTERS ( Country ) )
            VAR Best = SUMX ( TOPN ( {n}, ALL ( Country[Country] ), {base} ), {base} )
            RETURN DIVIDE ( Best, Tot )""", PCT, "Concentration",
          f"Share of {key.lower()} going to or coming from the top {n} countries in the period shown")
    M(f"{key} HHI", f"""
        VAR Tot = CALCULATE ( {base}, REMOVEFILTERS ( Country ) )
        RETURN SUMX ( ALL ( Country[Country] ), VAR S = DIVIDE ( {base}, Tot ) RETURN S * S ) * 10000""",
      INT, "Concentration", "Herfindahl-Hirschman index of country shares, 0 to 10,000")
    M(f"{key} Window Share of Selection", f"""
        DIVIDE ( [{key} Window Value], CALCULATE ( [{key} Window Value], ALLSELECTED ( Country ) ) )""", PCT, "Concentration")
    M(f"{key} Share Top 10 (country)", f"""
        VAR R = [{key} Rank (country)]
        RETURN IF ( NOT ISBLANK ( R ) && R <= 10, [{key} Window Share of Selection] )""", PCT, "Concentration")
    tbl = "Exports" if key == "Exports" else "Imports"
    M(f"{key} Partner Count", f"CALCULATE ( DISTINCTCOUNT ( {tbl}[Country] ), REMOVEFILTERS ( 'Date' ), {WIN} )", INT, "Concentration",
      "Countries with a trade line in the window")
    M(f"{key} Top Partner", f"""
        IF (
            [{key} Window Value] > 0,
            CONCATENATEX ( TOPN ( 1, VALUES ( {tbl}[Country] ), [{key} Window Value] ), {tbl}[Country], ", " )
        )""", None, "Concentration", "Country with the largest value in the window")
    M(f"{key} Top Partner Share", f"""
        DIVIDE ( MAXX ( VALUES ( {tbl}[Country] ), [{key} Window Value] ), [{key} Window Value] )""", PCT, "Concentration",
      "Share of the window value held by the largest country")
    # volatility
    M(f"{key} Monthly CV", f"""
        VAR Months = CALCULATETABLE ( VALUES ( 'Date'[Year Month Key] ), REMOVEFILTERS ( 'Date' ), {WIN} )
        RETURN DIVIDE ( STDEVX.P ( Months, {base} ), AVERAGEX ( Months, {base} ) )""", "0.00", "Concentration",
      "Standard deviation of monthly value divided by its mean, over the window. Higher means more volatile.")
    M(f"{key} Lowest Month vs Average", f"""
        VAR Months = CALCULATETABLE ( VALUES ( 'Date'[Year Month Key] ), REMOVEFILTERS ( 'Date' ), {WIN} )
        RETURN DIVIDE ( MINX ( Months, {base} ), AVERAGEX ( Months, {base} ) ) - 1""", CHG, "Concentration")

# ---- price and volume ----
M("Export Unit Value", "DIVIDE ( [Total Exports FOB], [Export Quantity] )", r"\$#,0.00", "Price and volume",
  "FOB value per unit. Only where one unit of measure is in context.")
M("Import Unit Value", "DIVIDE ( [Imports Value], [Import Quantity] )", r"\$#,0.00", "Price and volume",
  "Import value per unit on the chosen basis. Only where one unit of measure is in context.")
for key, tbl, val, qty, ql in (
    ("Export", "Exports", "[Total Exports FOB]", "SUM ( Exports[TotalQty] )", "[Export Quantity]"),
    ("Import", "Imports", "[Imports Value]", "SUM ( Imports[Qty] )", "[Import Quantity]"),
):
    for lab, f in (("Latest 12m", L12), ("Compare 12m", C12)):
        M(f"{key} Unit Value {lab}",
          f"DIVIDE ( CALCULATE ( {val}, REMOVEFILTERS ( 'Date' ), {f} ), CALCULATE ( {ql}, REMOVEFILTERS ( 'Date' ), {f} ) )",
          r"\$#,0.00", "Price and volume")
        M(f"{key} Quantity {lab}", f"CALCULATE ( {ql}, REMOVEFILTERS ( 'Date' ), {f} )", INT, "Price and volume")
    M(f"{key} Unit Value Change %", f"IF ( NOT ISBLANK ( [{key} Unit Value Latest 12m] ) && NOT ISBLANK ( [{key} Unit Value Compare 12m] ), DIVIDE ( [{key} Unit Value Latest 12m], [{key} Unit Value Compare 12m] ) - 1 )", CHG, "Price and volume")
    M(f"{key} Quantity Change %", f"IF ( NOT ISBLANK ( [{key} Quantity Latest 12m] ) && NOT ISBLANK ( [{key} Quantity Compare 12m] ), DIVIDE ( [{key} Quantity Latest 12m], [{key} Quantity Compare 12m] ) - 1 )", CHG, "Price and volume")
    plus = "Export" if key == "Export" else "Import"
    core = f"""
        SUMX (
            SUMMARIZE ( {tbl}, {tbl}[HS10], {tbl}[UOM], {tbl}[Country] ),
            VAR V1 = CALCULATE ( {val}, REMOVEFILTERS ( 'Date' ), {L12} )
            VAR Q1 = CALCULATE ( {qty}, REMOVEFILTERS ( 'Date' ), {L12} )
            VAR V0 = CALCULATE ( {val}, REMOVEFILTERS ( 'Date' ), {C12} )
            VAR Q0 = CALCULATE ( {qty}, REMOVEFILTERS ( 'Date' ), {C12} )
            VAR P1 = DIVIDE ( V1, Q1 )
            VAR P0 = DIVIDE ( V0, Q0 )
            RETURN IF ( Q1 > 0 && Q0 > 0 && P0 > 0 && P1 >= P0 / 5 && P1 <= P0 * 5, @@EFFECT@@ )
        )"""
    M(f"{key}s Price Effect", core.replace("@@EFFECT@@", "( P1 - P0 ) * Q1"), MONEY, "Price and volume",
      "Change explained by unit price, for lines (item, unit, country) traded in both periods. Lines whose unit price moved more than fivefold are left out as likely quantity errors")
    M(f"{key}s Volume Effect", core.replace("@@EFFECT@@", "( Q1 - Q0 ) * P0"), MONEY, "Price and volume",
      "Change explained by quantity, for lines traded in both periods")
    chg = "[Exports Change]" if key == "Export" else "[Imports Change]"
    M(f"{key}s New and Lost Lines", f"{chg} - [{key}s Price Effect] - [{key}s Volume Effect]", MONEY, "Price and volume",
      "Remainder: lines traded in only one period, or whose unit price moved more than fivefold (likely quantity errors in the source)")

# ---- sectors and hub ----
M("Big Five Share of Exports", """
    DIVIDE (
        CALCULATE ( [Total Exports FOB], HS[Big Five] = "Big Five" ),
        CALCULATE ( [Total Exports FOB], REMOVEFILTERS ( HS ) )
    )""", PCT, "Sectors")
M("Exports Niche Change", 'CALCULATE ( [Exports Change], HS[Big Five] = "Other" )', MONEY, "Sectors",
  "Export change for chapters outside the Big Five")
M("Exports Niche Change %", 'CALCULATE ( [Exports Change %], HS[Big Five] = "Other" )', CHG, "Sectors")
M("Exports Niche Growth Rank", """
    VAR V = [Exports Niche Change %]
    RETURN
        IF (
            NOT ISBLANK ( V ),
            RANKX ( FILTER ( ALLSELECTED ( HS[Chapter] ), NOT ISBLANK ( [Exports Niche Change %] ) ), [Exports Niche Change %], V, DESC, DENSE )
        )""", "0", "Sectors")
M("Exports Niche Top 10 Growth %", """
    VAR R = [Exports Niche Growth Rank]
    RETURN IF ( NOT ISBLANK ( R ) && R <= 10, [Exports Niche Change %] )""", CHG, "Sectors")
M("Re-exports Share of Window", "DIVIDE ( [Re-exports Window Value], [Exports Window Value] )", PCT, "Sectors")

# ---- balance by month ----
M("Average Monthly Balance", """
    VAR LFY = [Last Full Year]
    RETURN
        CALCULATE (
            AVERAGEX ( VALUES ( 'Date'[Year Month Key] ), [Trade Balance] ),
            'Date'[Year] <= LFY
        )""", MONEY, "Seasonality", "Average balance in the month shown, across full years")

# ---- seasonality ----
for key, base in (("Exports", "[Total Exports FOB]"), ("Imports", "[Imports Value]")):
    M(f"{key} Month Share of Year", f"""
        DIVIDE ( {base}, CALCULATE ( {base}, REMOVEFILTERS ( 'Date'[Month], 'Date'[Month Number] ) ) )""", PCT, "Seasonality",
      "The month's value as a share of its calendar year")
    M(f"{key} Seasonal Index", f"""
        AVERAGEX (
            FILTER ( ALL ( 'Date'[Year] ), 'Date'[Year] <= [Last Full Year] ),
            VAR Y = 'Date'[Year]
            VAR MV = CALCULATE ( {base}, 'Date'[Year] = Y )
            VAR YT = CALCULATE ( {base}, REMOVEFILTERS ( 'Date' ), 'Date'[Year] = Y )
            RETURN DIVIDE ( MV, YT / 12 )
        )""", "0.00", "Seasonality", "Average of month value divided by the year's monthly average, across full years. 1.00 is an average month.")
    M(f"{key} Peak Month", f"""
        IF (
            HASONEVALUE ( 'Date'[Year] ),
            CONCATENATEX ( TOPN ( 1, VALUES ( 'Date'[Month] ), {base} ), 'Date'[Month], ", " ),
            CONCATENATEX ( TOPN ( 1, VALUES ( 'Date'[Month] ), [{key} Seasonal Index] ), 'Date'[Month], ", " )
        )""", None, "Seasonality",
      "Month with the highest value in the year shown. With no single year, the month with the highest seasonal index across full years.")
M("Imports Pre-Christmas Index", """
    VAR LFY = [Last Full Year]
    VAR Late =
        CALCULATE ( [Imports Value], 'Date'[Month Number] >= 10, 'Date'[Year] <= LFY ) / 3
    VAR Early =
        CALCULATE ( [Imports Value], 'Date'[Month Number] <= 9, 'Date'[Year] <= LFY ) / 9
    RETURN DIVIDE ( Late, Early )""", "0.00", "Seasonality",
  "Average monthly imports for October to December divided by the average for January to September, across full years")

# =====================================================================
# SEMANTIC MODEL
# =====================================================================
DATE_COLS = ["Date", "Year", "Quarter", "Month Number", "Month", "Year Month", "Year Month Key"]
HS_COLS = ["HS10", "Description", "Chapter Code", "Heading Code", "Subheading Code", "Chapter", "Heading", "Subheading",
           "HS10 Item", "In Current HS", "Big Five Group", "Big Five"]
IMP_COLS = ["MonthDate", "HS10", "Country", "UOM", "VFD", "CIF", "Qty", "Status", "BEC"]
EXP_COLS = ["MonthDate", "HS10", "Country", "UOM", "DomesticFOB", "ReexportFOB", "TotalFOB", "DomesticQty", "ReexportQty", "TotalQty", "Status"]
COLS = {"Date": DATE_COLS, "HS": HS_COLS, "Country": ["Country"], "Imports": IMP_COLS, "Exports": EXP_COLS,
        "BEC": ["BEC", "BEC Description", "Broad Category", "Broad Order", "BEC Order"], "Period": ["Label", "Years"], "Window Basis": ["Basis"], "Import Basis": ["Basis"], "Min Base": ["Label", "Value"]}
MEAS_NAMES = {m[0] for m in MEASURES}


def col(name, dtype, fmt=None, hidden=True, summ="none", desc=None, sort=None):
    s = ""
    if desc:
        s += "\t/// %s\n" % desc
    s += "\tcolumn %s\n\t\tdataType: %s\n" % (qn(name), dtype)
    if hidden:
        s += "\t\tisHidden\n"
    if fmt:
        s += "\t\tformatString: %s\n" % fmt
    s += "\t\tlineageTag: %s\n\t\tsummarizeBy: %s\n\t\tsourceColumn: %s\n" % (lt("col" + name + dtype + str(desc)), summ, name)
    if sort:
        s += "\t\tsortByColumn: %s\n" % qn(sort)
    return s + "\n"


def tmdl_expr(name, body, desc=None, param=None, resulttype=None):
    s = ""
    if desc:
        s += "/// %s\n" % desc
    lines = textwrap.dedent(body).strip("\n").split("\n")
    if param is not None:
        s += "expression %s = %s meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n" % (name, param)
    elif len(lines) == 1:
        s += "expression %s = %s\n" % (name, lines[0])
    else:
        s += "expression %s =\n" % name + "".join("\t\t%s\n" % l for l in lines)
    s += "\tlineageTag: %s\n" % lt("expr" + name)
    if resulttype:
        s += "\n\tannotation PBI_ResultType = %s\n" % resulttype
    return s + "\n"


def expressions(scope):
    if scope == "all":
        imp_dir, exp_dir, ref_dir = '"Imports\\"', '"Exports\\"', '"Reference\\"'
    else:
        imp_dir, exp_dir, ref_dir = '"Imports\\SampleData\\"', '"Exports\\SampleData\\"', '"Imports\\SampleData\\"'
    s = tmdl_expr("DataRoot", "", "The Trade folder, ending with a backslash. Every data file is read from beneath it.",
                  param='"%s\\"' % WIN_ROOT, resulttype="Text")
    s += tmdl_expr("ImportsDir", "DataRoot & " + imp_dir, "Folder holding the yearly 'YYYY Imports.csv' files", resulttype="Text")
    s += tmdl_expr("ExportsDir", "DataRoot & " + exp_dir, "Folder holding the yearly 'YYYY Exports.csv' files", resulttype="Text")
    s += tmdl_expr("HSC10Dir", "DataRoot & " + ref_dir, "Folder holding HSC10.csv, the current HS10 classification", resulttype="Text")
    names = lambda cols: "{" + ", ".join('"%s"' % c for c in cols) + "}"
    icols = ["Column%d" % i for i in range(1, 10)]
    inames = ["month", "hs", "hs_desc", "uom", "country", "vfd", "cif", "qty", "status"]
    ecols = ["Column%d" % i for i in range(1, 13)]
    enames = ["month", "hs", "hs_desc", "uom", "country", "dom_fob", "dom_qty", "re_fob", "re_qty", "tot_fob", "tot_qty", "status"]
    s += tmdl_expr("fnReadImports", f"""
        (content as binary) as table =>
        let
            Csv = Csv.Document(content, [Delimiter = ",", Columns = 9, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
            NoHeader = Table.Skip(Csv, 1),
            Named = Table.RenameColumns(NoHeader, List.Zip({{{names(icols)}, {names(inames)}}}))
        in
            Named""", "Reads one yearly imports file. Columns are named by position because header names have changed between files.")
    s += tmdl_expr("fnReadExports", f"""
        (content as binary) as table =>
        let
            Csv = Csv.Document(content, [Delimiter = ",", Columns = 12, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
            NoHeader = Table.Skip(Csv, 1),
            Named = Table.RenameColumns(NoHeader, List.Zip({{{names(ecols)}, {names(enames)}}}))
        in
            Named""", "Reads one yearly exports file. Columns are named by position because header names have changed between files.")
    for nm, d, suffix, fn in (("ImportsRaw", "ImportsDir", " Imports.csv", "fnReadImports"), ("ExportsRaw", "ExportsDir", " Exports.csv", "fnReadExports")):
        s += tmdl_expr(nm, f"""
            let
                Source = Folder.Files(DataRoot),
                Files = Table.SelectRows(Source, each Text.EndsWith([Name], "{suffix}") and Text.Lower([Folder Path]) = Text.Lower({d})),
                Read = Table.AddColumn(Files, "Data", each {fn}([Content])),
                Combined = Table.Combine(Read[Data])
            in
                Combined""")
    s += tmdl_expr("HSC10Ref", """
        let
            Files = Folder.Files(DataRoot),
            RefFile = Table.SelectRows(Files, each [Name] = "HSC10.csv" and Text.Lower([Folder Path]) = Text.Lower(HSC10Dir)){0}[Content],
            Source = Csv.Document(RefFile, [Delimiter = ",", Columns = 2, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
            Padded = Table.AddColumn(Promoted, "CodeP", each
                let c = Text.Trim([Code]), n = Text.Length(c),
                    w = if n <= 2 then 2 else if n <= 4 then 4 else if n <= 6 then 6 else 10
                in Text.PadStart(c, w, "0"), type text),
            Result = Table.SelectColumns(Padded, {"CodeP", "Descriptor"})
        in
            Result""", "HSC10.csv, the current HS10 classification, read through the same folder source as the data")
    s += tmdl_expr("BECRef", """
        let
            Files = Folder.Files(DataRoot),
            RefFile = Table.SelectRows(Files, each [Name] = "BEC_Concordance.csv" and Text.Lower([Folder Path]) = Text.Lower(HSC10Dir)){0}[Content],
            Source = Csv.Document(RefFile, [Delimiter = ",", Columns = 4, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
            Keyed = Table.AddColumn(Promoted, "Key", each Text.Trim([HSVersion]) & "|" & Text.PadStart(Text.Trim([HS6]), 6, "0"), type text),
            Result = Table.SelectColumns(Keyed, {"Key", "BEC"})
        in
            Result""", "WITS concordance from HS6 to BEC (HS 2012, 2017 and 2022 versions), read through the same folder source as the data")
    return s


def fact_tmdl(kind):
    if kind == "Imports":
        s = "/// Monthly NZ imports by HS10 item and country of origin. Values NZD.\ntable Imports\n\tlineageTag: %s\n\n" % lt("tblImports")
        s += col("MonthDate", "dateTime", "mmm yyyy") + col("HS10", "string") + col("Country", "string")
        s += col("UOM", "string", hidden=False, desc="Unit of measure for Qty (blank for value-only items)")
        s += col("VFD", "int64", "#,0", summ="sum") + col("CIF", "int64", "#,0", summ="sum") + col("Qty", "double", "#,0", summ="sum")
        s += col("Status", "string", hidden=False) + col("BEC", "string", desc="BEC code from the WITS concordance for the HS version in force that year. U where the HS6 code is not in the concordance.")
        steps = """
            Source = ImportsRaw,
            ToNum = (t as nullable text) as nullable number =>
                let s = if t = null then "" else Text.Trim(Text.Remove(t, {",", " "})) in
                if s = "" then null else Number.FromText(s, "en-US"),
            Added = Table.AddColumn(Source, "MonthDate", each #date(Number.FromText(Text.Start([month], 4)), Number.FromText(Text.End([month], 2)), 1), type date),
            HS = Table.AddColumn(Added, "HS10", each Text.PadStart(Text.Trim([hs]), 10, "0"), type text),
            Ctry = Table.AddColumn(HS, "Country", each if [country] = "Naoero" then "Nauru" else [country], type text),
            UOM = Table.AddColumn(Ctry, "UOM", each if Text.Trim([uom]) = "" then null else Text.Trim([uom]), type text),
            VFD = Table.AddColumn(UOM, "VFD", each ToNum([vfd]), Int64.Type),
            CIF = Table.AddColumn(VFD, "CIF", each ToNum([cif]), Int64.Type),
            Qty = Table.AddColumn(CIF, "Qty", each ToNum([qty]), type number),
            Status = Table.AddColumn(Qty, "Status", each [status], type text),
            BECBuf = Table.Buffer(BECRef),
            BECKey = Table.AddColumn(Status, "BECKey", each (if Date.Year([MonthDate]) < 2017 then "HS2012" else if Date.Year([MonthDate]) < 2022 then "HS2017" else "HS2022") & "|" & Text.Start([HS10], 6), type text),
            Joined = Table.NestedJoin(BECKey, {"BECKey"}, BECBuf, {"Key"}, "B", JoinKind.LeftOuter),
            Expanded = Table.ExpandTableColumn(Joined, "B", {"BEC"}, {"BEC"}),
            Coded = Table.ReplaceValue(Expanded, null, "U", Replacer.ReplaceValue, {"BEC"}),
            Result = Table.SelectColumns(Coded, {"MonthDate", "HS10", "Country", "UOM", "VFD", "CIF", "Qty", "Status", "BEC"})"""
    else:
        s = "/// Monthly NZ merchandise exports by HS10 item and country of destination. Values NZD FOB.\ntable Exports\n\tlineageTag: %s\n\n" % lt("tblExports")
        s += col("MonthDate", "dateTime", "mmm yyyy") + col("HS10", "string") + col("Country", "string")
        s += col("UOM", "string", hidden=False, desc="Unit of measure for quantities (blank for value-only items)")
        s += col("DomesticFOB", "int64", "#,0", summ="sum", desc="Exports of New Zealand-produced goods, NZD FOB")
        s += col("ReexportFOB", "int64", "#,0", summ="sum", desc="Re-exports of goods previously imported, NZD FOB")
        s += col("TotalFOB", "int64", "#,0", summ="sum", desc="Domestic exports plus re-exports, NZD FOB")
        s += col("DomesticQty", "double", "#,0", summ="sum") + col("ReexportQty", "double", "#,0", summ="sum") + col("TotalQty", "double", "#,0", summ="sum")
        s += col("Status", "string", hidden=False)
        steps = """
            Source = ExportsRaw,
            ToNum = (t as nullable text) as nullable number =>
                let s = if t = null then "" else Text.Trim(Text.Remove(t, {",", " "})) in
                if s = "" then null else Number.FromText(s, "en-US"),
            Added = Table.AddColumn(Source, "MonthDate", each #date(Number.FromText(Text.Start([month], 4)), Number.FromText(Text.End([month], 2)), 1), type date),
            HS = Table.AddColumn(Added, "HS10", each Text.PadStart(Text.Trim([hs]), 10, "0"), type text),
            Ctry = Table.AddColumn(HS, "Country", each if [country] = "Naoero" then "Nauru" else [country], type text),
            UOM = Table.AddColumn(Ctry, "UOM", each if Text.Trim([uom]) = "" then null else Text.Trim([uom]), type text),
            DomFOB = Table.AddColumn(UOM, "DomesticFOB", each ToNum([dom_fob]), Int64.Type),
            ReFOB = Table.AddColumn(DomFOB, "ReexportFOB", each ToNum([re_fob]), Int64.Type),
            TotFOB = Table.AddColumn(ReFOB, "TotalFOB", each ToNum([tot_fob]), Int64.Type),
            DomQty = Table.AddColumn(TotFOB, "DomesticQty", each ToNum([dom_qty]), type number),
            ReQty = Table.AddColumn(DomQty, "ReexportQty", each ToNum([re_qty]), type number),
            TotQty = Table.AddColumn(ReQty, "TotalQty", each ToNum([tot_qty]), type number),
            Status = Table.AddColumn(TotQty, "Status", each [status], type text),
            Result = Table.SelectColumns(Status, {"MonthDate", "HS10", "Country", "UOM", "DomesticFOB", "ReexportFOB", "TotalFOB", "DomesticQty", "ReexportQty", "TotalQty", "Status"})"""
    body = "\n".join("\t\t\t\t    " + l for l in textwrap.dedent(steps).strip("\n").split("\n"))
    s += "\tpartition %s = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n%s\n\t\t\t\tin\n\t\t\t\t    Result\n\n\tannotation PBI_ResultType = Table\n" % (kind, body.replace(",\n\t\t\t\t    Result", ",\n\t\t\t\t    Result"))
    return s


HS_TMDL = '''/// HS product hierarchy from both import and export files. Older codes not in the current HSC10 classification take descriptions from the trade files.
table HS
	lineageTag: %s

	column HS10
		dataType: string
		isKey
		lineageTag: %s
		summarizeBy: none
		sourceColumn: HS10

	column Description
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Description

	column 'Chapter Code'
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Chapter Code

	column 'Heading Code'
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Heading Code

	column 'Subheading Code'
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Subheading Code

	column Chapter
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Chapter

	column Heading
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Heading

	column Subheading
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Subheading

	column 'HS10 Item'
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: HS10 Item

	column 'In Current HS'
		dataType: boolean
		lineageTag: %s
		summarizeBy: none
		sourceColumn: In Current HS

	/// Big Five export sectors: meat (02), dairy (04), meat preparations (16), forestry (44), pulp and paper (47 and 48)
	column 'Big Five Group'
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Big Five Group

	column 'Big Five'
		dataType: string
		lineageTag: %s
		summarizeBy: none
		sourceColumn: Big Five

	partition HS = m
		mode: import
		source =
				let
				    Imp = Table.SelectColumns(ImportsRaw, {"month", "hs", "hs_desc"}),
				    Exp = Table.SelectColumns(ExportsRaw, {"month", "hs", "hs_desc"}),
				    Source = Table.Combine({Imp, Exp}),
				    Keyed = Table.AddColumn(Source, "HS10", each Text.PadStart(Text.Trim([hs]), 10, "0"), type text),
				    Latest = Table.Group(Keyed, {"HS10"}, {{"Description", each Table.Max(_, "month")[hs_desc], type text}}),
				    Ref = Table.Buffer(HSC10Ref),
				    RefRecord = Record.FromList(Ref[Descriptor], Ref[CodeP]),
				    Get = (code as text) as nullable text => Record.FieldOrDefault(RefRecord, code, null),
				    Ch = Table.AddColumn(Latest, "Chapter Code", each Text.Start([HS10], 2), type text),
				    Hd = Table.AddColumn(Ch, "Heading Code", each Text.Start([HS10], 4), type text),
				    Sh = Table.AddColumn(Hd, "Subheading Code", each Text.Start([HS10], 6), type text),
				    ChD = Table.AddColumn(Sh, "Chapter", each [Chapter Code] & " " & (Get([Chapter Code]) ?? "(not in current HS)"), type text),
				    HdD = Table.AddColumn(ChD, "Heading", each [Heading Code] & " " & (Get([Heading Code]) ?? "(not in current HS)"), type text),
				    ShD = Table.AddColumn(HdD, "Subheading", each [Subheading Code] & " " & (Get([Subheading Code]) ?? "(not in current HS)"), type text),
				    Item = Table.AddColumn(ShD, "HS10 Item", each [HS10] & " " & [Description], type text),
				    Current = Table.AddColumn(Item, "In Current HS", each Get([HS10]) <> null, type logical),
				    Grp = Table.AddColumn(Current, "Big Five Group", each
				        let c = [Chapter Code] in
				        if c = "02" then "Meat" else if c = "04" then "Dairy" else if c = "16" then "Meat preparations"
				        else if c = "44" then "Forestry" else if c = "47" or c = "48" then "Pulp and paper" else "Other", type text),
				    Flag = Table.AddColumn(Grp, "Big Five", each if [Big Five Group] = "Other" then "Other" else "Big Five", type text)
				in
				    Flag

'''

COUNTRY_TMDL = '''/// Country of origin (imports) or destination (exports)
table Country
	lineageTag: %s

	column Country
		dataType: string
		isKey
		lineageTag: %s
		dataCategory: Country
		summarizeBy: none
		sourceColumn: Country

	partition Country = m
		mode: import
		source =
				let
				    Combined = Table.Combine({Table.SelectColumns(Imports, {"Country"}), Table.SelectColumns(Exports, {"Country"})}),
				    Source = Table.Distinct(Combined),
				    Sorted = Table.Sort(Source, {{"Country", Order.Ascending}})
				in
				    Sorted

'''

DATE_TMDL = '''table Date
	lineageTag: %s
	dataCategory: Time

	column Date
		isUnique
		lineageTag: %s
		isNameInferred
		sourceColumn: [Date]

	column Year
		formatString: 0
		lineageTag: %s
		summarizeBy: none
		isNameInferred
		sourceColumn: [Year]

	column Quarter
		lineageTag: %s
		isNameInferred
		sourceColumn: [Quarter]

	column 'Month Number'
		isHidden
		lineageTag: %s
		summarizeBy: none
		isNameInferred
		sourceColumn: [Month Number]

	column Month
		lineageTag: %s
		isNameInferred
		sourceColumn: [Month]
		sortByColumn: 'Month Number'

	column 'Year Month'
		lineageTag: %s
		isNameInferred
		sourceColumn: [Year Month]
		sortByColumn: 'Year Month Key'

	column 'Year Month Key'
		isHidden
		lineageTag: %s
		summarizeBy: none
		isNameInferred
		sourceColumn: [Year Month Key]

	partition Date = calculated
		mode: import
		source =
				VAR LastMonth = EOMONTH ( MAX ( CALCULATE ( MAX ( Imports[MonthDate] ) ), CALCULATE ( MAX ( Exports[MonthDate] ) ) ), 0 )
				VAR LastM = IF ( ISBLANK ( LastMonth ), DATE ( 2026, 12, 31 ), LastMonth )
				RETURN
				ADDCOLUMNS (
				    CALENDAR ( DATE ( 2015, 1, 1 ), LastM ),
				    "Year", YEAR ( [Date] ),
				    "Quarter", "Q" & QUARTER ( [Date] ),
				    "Month Number", MONTH ( [Date] ),
				    "Month", FORMAT ( [Date], "mmm" ),
				    "Year Month", FORMAT ( [Date], "mmm yyyy" ),
				    "Year Month Key", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
				)
'''


BEC_ROWS = [  # code, description, broad category, broad order (UN broad economic categories)
    ("41", "Capital goods, except transport equipment", CAP, 1), ("521", "Transport equipment, industrial", CAP, 1),
    ("111", "Food and beverages, primary, for industry", INTER, 2), ("121", "Food and beverages, processed, for industry", INTER, 2),
    ("21", "Industrial supplies, primary", INTER, 2), ("22", "Industrial supplies, processed", INTER, 2),
    ("31", "Fuels and lubricants, primary", INTER, 2), ("32", "Fuels and lubricants, processed", INTER, 2),
    ("322", "Fuels and lubricants, processed, other", INTER, 2), ("42", "Parts and accessories of capital goods", INTER, 2),
    ("53", "Parts and accessories of transport equipment", INTER, 2),
    ("112", "Food and beverages, primary, for households", CONS, 3), ("122", "Food and beverages, processed, for households", CONS, 3),
    ("51", "Passenger motor cars", CONS, 3), ("522", "Transport equipment, non-industrial", CONS, 3),
    ("61", "Consumer goods, durable", CONS, 3), ("62", "Consumer goods, semi-durable", CONS, 3), ("63", "Consumer goods, non-durable", CONS, 3),
    ("7", "Goods not elsewhere specified", OTH, 4), ("11", "Food and beverages, primary, use not specified", OTH, 4),
    ("12", "Food and beverages, processed, use not specified", OTH, 4), ("U", "Not in the concordance", OTH, 4),
]


def bec_tmdl():
    s = "/// WITS broad economic categories (BEC) grouped into capital, intermediate and consumption goods. Applies to imports only.\ntable BEC\n\tlineageTag: %s\n\n" % lt("tblBEC")
    spec = [("BEC", "string", "STRING", "BEC Order", True), ("BEC Description", "string", "STRING", "BEC Order", False),
            ("Broad Category", "string", "STRING", "Broad Order", False), ("Broad Order", "int64", "INTEGER", None, False), ("BEC Order", "int64", "INTEGER", None, False)]
    for cn, tt, _, srt, key in spec:
        s += "\tcolumn %s\n\t\tdataType: %s\n" % (qn(cn), tt) + ("\t\tisKey\n" if key else "") + "\t\tlineageTag: %s\n\t\tsummarizeBy: none\n\t\tsourceColumn: [%s]\n" % (lt("BEC" + cn), cn)
        if srt:
            s += "\t\tsortByColumn: %s\n" % qn(srt)
        s += "\n"
    rows = [(c, d, g, o, i + 1) for i, (c, d, g, o) in enumerate(BEC_ROWS)]
    data = ", ".join("{ " + ", ".join(json.dumps(v) if isinstance(v, str) else str(v) for v in r) + " }" for r in rows)
    decl = ", ".join('"%s", %s' % (cn, dt) for cn, _, dt, _, _ in spec)
    s += "\tpartition BEC = calculated\n\t\tmode: import\n\t\tsource = DATATABLE ( %s, { %s } )\n" % (decl, data)
    return s


def disconnected(name, cols, rows, sortcol=None, desc=None):
    """Calculated DATATABLE. cols: [(name, tmdlType, daxType)]"""
    s = ("/// %s\n" % desc if desc else "") + "table %s\n\tlineageTag: %s\n\n" % (qn(name), lt("tbl" + name))
    for cn, tt, _ in cols:
        s += "\tcolumn %s\n\t\tdataType: %s\n\t\tlineageTag: %s\n\t\tsummarizeBy: none\n\t\tsourceColumn: [%s]\n" % (qn(cn), tt, lt(name + cn), cn)
        if sortcol and cn != sortcol:
            s += "\t\tsortByColumn: %s\n" % qn(sortcol)
        s += "\n"
    decl = ", ".join('"%s", %s' % (cn, dt) for cn, _, dt in cols)
    data = ", ".join("{ " + ", ".join(json.dumps(v) if isinstance(v, str) else str(v) for v in r) + " }" for r in rows)
    s += "\tpartition %s = calculated\n\t\tmode: import\n\t\tsource = DATATABLE ( %s, { %s } )\n" % (qn(name), decl, data)
    return s


def measures_tmdl():
    s = "/// Report measures\ntable _Measures\n\tlineageTag: %s\n\n" % lt("tblMeasures")
    for name, expr, fmt, folder, desc in MEASURES:
        if desc:
            s += "\t/// %s\n" % desc
        lines = expr.split("\n")
        if len(lines) == 1:
            s += "\tmeasure %s = %s\n" % (qn(name), lines[0].strip())
        else:
            s += "\tmeasure %s =\n" % qn(name) + "".join("\t\t\t%s\n" % l for l in lines)
        if fmt:
            s += "\t\tformatString: %s\n" % fmt
        s += "\t\tdisplayFolder: %s\n\t\tlineageTag: %s\n\n" % (folder, lt("m" + name))
    s += "\tcolumn x\n\t\tisHidden\n\t\tlineageTag: %s\n\t\tisNameInferred\n\t\tsourceColumn: [x]\n\n" % lt("colx")
    s += "\tpartition _Measures = calculated\n\t\tmode: import\n\t\tsource = ROW ( \"x\", BLANK () )\n"
    return s


def build_model(sm_dir, scope):
    D = os.path.join(sm_dir, "definition")
    T = os.path.join(D, "tables")
    scope_text = "Scope: all countries." if scope == "all" else "Scope: Singapore, Indonesia, Malaysia and Viet Nam only."
    write(os.path.join(D, "database.tmdl"), "database\n\tcompatibilityLevel: 1606\n")
    write(os.path.join(D, "cultures", "en-NZ.tmdl"), "cultureInfo en-NZ\n")
    write(os.path.join(D, "model.tmdl"), """model Model
	culture: en-NZ
	defaultPowerBIDataSourceVersion: powerBI_V3
	sourceQueryCulture: en-NZ
	valueFilterBehavior: independent
	dataAccessOptions
		legacyRedirects
		returnErrorValuesAsNull

annotation __PBI_TimeIntelligenceEnabled = 0

annotation PBI_ProTooling = ["DevMode","MCP-PBIModeling"]

annotation PBI_QueryOrder = ["Imports","Exports","HS","Country","DataRoot","ImportsDir","ExportsDir","HSC10Dir","fnReadImports","fnReadExports","ImportsRaw","ExportsRaw","HSC10Ref","BECRef"]

ref table Imports
ref table Exports
ref table HS
ref table Country
ref table Date
ref table BEC
ref table Period
ref table 'Window Basis'
ref table 'Import Basis'
ref table 'Min Base'
ref table _Measures

ref cultureInfo en-NZ
""")
    write(os.path.join(D, "relationships.tmdl"), "\n".join(
        "relationship %s_%s_%s\n\tfromColumn: %s.%s\n\ttoColumn: %s.%s\n" % (f, c, t, f, c, t, tc)
        for f in ("Imports", "Exports") for c, t, tc in (("HS10", "HS", "HS10"), ("Country", "Country", "Country"), ("MonthDate", "Date", "Date"))))
    write(os.path.join(D, "relationships.tmdl"), open(os.path.join(D, "relationships.tmdl")).read() + "\nrelationship Imports_BEC_BEC\n\tfromColumn: Imports.BEC\n\ttoColumn: BEC.BEC\n")
    write(os.path.join(T, "BEC.tmdl"), bec_tmdl())
    write(os.path.join(D, "expressions.tmdl"), expressions(scope))
    write(os.path.join(T, "Imports.tmdl"), fact_tmdl("Imports"))
    write(os.path.join(T, "Exports.tmdl"), fact_tmdl("Exports"))
    write(os.path.join(T, "HS.tmdl"), HS_TMDL % tuple(lt("hs%d" % i) for i in range(13)))
    write(os.path.join(T, "Country.tmdl"), COUNTRY_TMDL % (lt("tblCountry"), lt("colCountry")))
    write(os.path.join(T, "Date.tmdl"), DATE_TMDL % tuple(lt("date%d" % i) for i in range(8)))
    write(os.path.join(T, "Period.tmdl"), disconnected("Period", [("Label", "string", "STRING"), ("Years", "int64", "INTEGER")],
                                                        [("1 year", 1), ("2 years", 2), ("5 years", 5), ("10 years", 10)], "Years",
                                                        "Slicer values for the number of years in a window"))
    write(os.path.join(T, "Window Basis.tmdl"), disconnected("Window Basis", [("Basis", "string", "STRING")],
                                                              [("Rolling 12 months",), ("Calendar years",)], None,
                                                              "Slicer values for how windows end"))
    write(os.path.join(T, "Import Basis.tmdl"), disconnected("Import Basis", [("Basis", "string", "STRING")], [("CIF",), ("VFD",)], None,
                                                              "Slicer values for the import valuation used by balance and totals"))
    write(os.path.join(T, "Min Base.tmdl"), disconnected("Min Base", [("Label", "string", "STRING"), ("Value", "int64", "INTEGER")],
                                                          [("No minimum", 0), ("$100,000", 100000), ("$1 million", 1000000),
                                                           ("$10 million", 10000000), ("$100 million", 100000000)], "Value",
                                                          "Slicer values for the smallest comparison value at which a percentage change is shown"))
    ms = measures_tmdl().replace("@@SCOPE@@", scope_text)
    write(os.path.join(T, "_Measures.tmdl"), ms)
    return D


def write_dax_files(root, scope):
    scope_text = "Scope: all countries." if scope == "all" else "Scope: Singapore, Indonesia, Malaysia and Viet Nam only."
    for name, expr, fmt, folder, desc in MEASURES:
        write(os.path.join(root, "DAX", folder, name + ".dax"), expr.replace("@@SCOPE@@", scope_text) + "\n")


# =====================================================================
# REPORT
# =====================================================================
NAVY, GOLD, WINE, SAGE = "#25455F", "#A8863F", "#8C3B4A", "#7D8F69"
PW, PH = 1920, 1080


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def check(entity, prop):
    if entity == "_Measures":
        assert prop in MEAS_NAMES, "unknown measure " + prop
    else:
        assert prop in COLS[entity], "unknown column %s.%s" % (entity, prop)


def f_col(entity, prop):
    check(entity, prop)
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def f_meas(prop):
    check("_Measures", prop)
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": prop}}


def proj(spec, active=None):
    """spec: 'Entity.Prop' for a column, or 'm:Name' for a measure"""
    if spec.startswith("m:"):
        n = spec[2:]
        p = {"field": f_meas(n), "queryRef": "_Measures." + n, "nativeQueryRef": n}
    else:
        e, n = spec.split(".", 1)
        p = {"field": f_col(e, n), "queryRef": "%s.%s" % (e, n), "nativeQueryRef": n}
    if active is not None:
        p["active"] = active
    return p


def field_of(spec):
    return proj(spec)["field"]


class Page:
    def __init__(self, pid, name):
        self.id, self.name, self.visuals, self.n = pid, name, [], 0

    def add(self, vis_name, x, y, w, h, visual, extra=None):
        self.n += 1
        z = self.n * 1000
        d = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json",
             "name": vis_name,
             "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
             "visual": visual}
        if extra:
            d["visual"].update(extra)
        self.visuals.append(d)


def title_obj(text):
    return {"title": [{"properties": {"show": lit("true"), "text": lit("'%s'" % text.replace("'", "''"))}}]}


def base_visual(vtype, qs, title, objects=None, sort=None):
    q = {"queryState": qs}
    if sort:
        meas, direction = sort
        fld = field_of(meas)
        q["sortDefinition"] = {"sort": [{"field": fld, "direction": direction}], "isDefaultSort": True}
    v = {"visualType": vtype, "query": q}
    if objects:
        v["objects"] = objects
    v["visualContainerObjects"] = title_obj(title)
    v["drillFilterOtherVisuals"] = True
    return v


def colours(pairs):
    """pairs: {'m:Name': '#hex'} -> dataPoint fills per measure"""
    out = []
    for spec, c in pairs.items():
        out.append({"properties": {"fill": {"solid": {"color": lit("'%s'" % c)}}}, "selector": {"metadata": "_Measures." + spec[2:]}})
    return {"dataPoint": out}


def card(title, measure):
    qs = {"Values": {"projections": [proj("m:" + measure)]}}
    obj = {"categoryLabels": [{"properties": {"show": lit("false")}}]}
    return base_visual("card", qs, title, obj)


def slicer(title, spec, single=False, search=False):
    qs = {"Values": {"projections": [proj(spec, True)]}}
    sel = {"selectAllCheckboxEnabled": lit("false" if single else "true")}
    if single:
        sel["singleSelect"] = lit("true")
    obj = {"data": [{"properties": {"mode": lit("'Dropdown'")}}], "selection": [{"properties": sel}]}
    return base_visual("slicer", qs, title, obj)


def chart(vtype, title, cat, vals, series=None, sort=None, colors=None, extra_obj=None):
    qs = {"Category": {"projections": [proj(cat, True)]}, "Y": {"projections": [proj(v) for v in vals]}}
    if series:
        qs["Series"] = {"projections": [proj(series, True)]}
    obj = colours(colors) if colors else {}
    if extra_obj:
        obj.update(extra_obj)
    return base_visual(vtype, qs, title, obj or None, sort)


def nocat_chart(vtype, title, vals, colors=None):
    qs = {"Y": {"projections": [proj(v) for v in vals]}}
    return base_visual(vtype, qs, title, colours(colors) if colors else None)


def table(title, cols, sort=None, totals=True):
    qs = {"Values": {"projections": [proj(c) for c in cols]}}
    obj = None if totals else {"total": [{"properties": {"totals": lit("false")}}]}
    w = []
    for k, c in enumerate(cols):
        if c.startswith("HS."):
            w.append({"properties": {"value": lit("300D" if k == 0 else "400D" if c == "HS.HS10 Item" else "260D")}, "selector": {"metadata": c}})
    if cols[0].startswith("HS."):
        for c in cols[1:]:
            if c.startswith("m:"):
                w.append({"properties": {"value": lit("105D")}, "selector": {"metadata": "_Measures." + c[2:]}})
    if w:
        obj = dict(obj or {}, columnWidth=w)
    return base_visual("tableEx", qs, title, obj, sort)


def matrix(title, rows, columns, vals, sort=None, row_active_first_only=False):
    qs = {"Rows": {"projections": [proj(r, (i == 0) if row_active_first_only else True) for i, r in enumerate(rows)]},
          "Values": {"projections": [proj(v) for v in vals]}}
    if columns:
        qs["Columns"] = {"projections": [proj(c, True) for c in columns]}
    widths = [{"properties": {"value": lit("330D")}, "selector": {"metadata": rows[0]}}]
    for v in vals:
        widths.append({"properties": {"value": lit("125D")}, "selector": {"metadata": "_Measures." + v[2:]}})
    return base_visual("pivotTable", qs, title, None if columns else {"columnWidth": widths}, sort)


def treemap(title, group, val):
    qs = {"Group": {"projections": [proj(group, True)]}, "Values": {"projections": [proj("m:" + val)]}}
    return base_visual("treemap", qs, title, {"labels": [{"properties": {"show": lit("true")}}]})


def scatter(title, detail, x, y, size):
    qs = {"Category": {"projections": [proj(detail, True)]}, "X": {"projections": [proj("m:" + x)]},
          "Y": {"projections": [proj("m:" + y)]}, "Size": {"projections": [proj("m:" + size)]}}
    return base_visual("scatterChart", qs, title)


def textbox(paras):
    """paras: list of (bold_lead, text, size). A lead of None gives a plain paragraph."""
    ps = []
    for lead, text, size in paras:
        runs = []
        if lead:
            runs.append({"value": lead, "textStyle": {"fontSize": "%dpt" % size, "fontWeight": "bold"}})
        if text:
            runs.append({"value": text, "textStyle": {"fontSize": "%dpt" % size}})
        ps.append({"textRuns": runs})
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps}}]}}


SLICERS = {
    "Window": ("Window", "Window Basis.Basis", True, "Window"),
    "Period": ("Period", "Period.Label", True, "Period"),
    "Basis": ("Import basis", "Import Basis.Basis", True, "Basis"),
    "MinBase": ("Min base for % change", "Min Base.Label", True, "MinBase"),
    "Year": ("Year", "Date.Year", False, None),
    "Chapter": ("Chapter", "HS.Chapter", False, "Chapter"),
    "Country": ("Country", "Country.Country", False, "Country"),
    "BigFive": ("Big Five", "HS.Big Five Group", False, "BigFive"),
    "BECCat": ("Use category", "BEC.Broad Category", False, "BECCat"),
    "ImpStatus": ("Imports status", "Imports.Status", False, None),
    "ExpStatus": ("Exports status", "Exports.Status", False, None),
}


def sync_extra(group):
    if not group:
        return None
    return {"syncGroup": {"groupName": group, "fieldChanges": True, "filterChanges": True}}


GAP, LEFT, WIDTH = 20, 30, 1860
COLW = (WIDTH - 11 * GAP) / 12.0


def span_w(span):
    return int(round(span * COLW + (span - 1) * GAP))


def span_x(col0):
    return int(round(LEFT + col0 * (COLW + GAP)))


def new_page(pid, name, title, slicers):
    pg = Page(pid, name)
    pg.add("v00Title", 30, 15, 1100, 60, textbox([(None, title, 20)]))
    pg.visuals[-1]["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["textStyle"]["fontWeight"] = "bold"
    pg.add("v00DataNote", 1150, 15, 740, 60, base_visual("card", {"Values": {"projections": [proj("m:Data Note")]}}, "",
           {"categoryLabels": [{"properties": {"show": lit("false")}}], "labels": [{"properties": {"fontSize": lit("11D")}}]}))
    n = len(slicers)
    sw = int((WIDTH - (6 - 1) * GAP) / 6)
    for i, k in enumerate(slicers):
        t, spec, single, grp = SLICERS[k]
        pg.add("v01Slicer%s" % k, LEFT + i * (sw + GAP), 90, sw, 90, slicer(t, spec, single), sync_extra(grp))
    return pg


def layout(pg, rows):
    """rows: [(height, [(span, name, visual), ...])]. Spans in a row sum to 12 or less."""
    y = 200
    for h, cells in rows:
        c = 0
        for span, name, vis in cells:
            pg.add(name, span_x(c), y, span_w(span), h, vis)
            c += span
        y += h + GAP
    assert y - GAP <= 1060 + 1, "page %s too tall: %d" % (pg.name, y - GAP)


def pages_for(scope):
    ALL = scope == "all"
    pages = []
    TTL = "NZ merchandise trade"

    # ---------- Overview ----------
    pg = new_page("pg01Overview", "Overview", TTL + ": overview", ["Window", "Period", "Basis", "Chapter", "Country"] if ALL else ["Window", "Period", "Basis", "Chapter", "Country"])
    layout(pg, [
        (140, [(2, "v10KpiExp", card("Exports FOB, year to date", "Total Exports FOB YTD")),
               (2, "v11KpiExpYoy", card("Exports, change on last year to date", "FOB YTD YoY %")),
               (2, "v12KpiImp", card("Imports, year to date", "Imports Value YTD")),
               (2, "v13KpiImpYoy", card("Imports, change on last year to date", "Imports YTD YoY %")),
               (2, "v14KpiBal", card("Trade balance, year to date", "Trade Balance YTD")),
               (2, "v15KpiRe", card("Re-exports, share of exports", "Re-export Share %"))]),
        (320, [(8, "v20LineMonthly", chart("lineChart", "Monthly exports (FOB) and imports", "Date.Year Month",
                                          ["m:Total Exports FOB", "m:Imports Value"], colors={"m:Total Exports FOB": NAVY, "m:Imports Value": GOLD})),
               (4, "v21ColBalance", chart("clusteredColumnChart", "Monthly trade balance", "Date.Year Month", ["m:Trade Balance"], colors={"m:Trade Balance": NAVY}))]),
        (340, [(6, "v22BarExp", chart("clusteredBarChart", "Top 10 export chapters, selected years", "HS.Chapter", ["m:Exports Top 10 (chapter)"],
                                      sort=("m:Exports Top 10 (chapter)", "Descending"), colors={"m:Exports Top 10 (chapter)": NAVY})),
               (6, "v23BarImp", chart("clusteredBarChart", "Top 10 import chapters, selected years", "HS.Chapter", ["m:Imports Top 10 (chapter)"],
                                      sort=("m:Imports Top 10 (chapter)", "Descending"), colors={"m:Imports Top 10 (chapter)": GOLD}))]),
    ])
    pages.append(pg)

    # ---------- Rankings ----------
    pg = new_page("pg02Rankings", "Rankings", TTL + ": rankings and movers", ["Window", "Period", "Basis", "MinBase", "Chapter"])
    r3 = [(4 if ALL else 3, "v30Scatter", scatter("Export change against size, by chapter", "HS.Chapter", "Exports Latest 12m", "Exports Change %", "Exports Latest 12m")),
          (4 if ALL else 3, "v31Streak", table("Years of consecutive growth, to last full year", ["HS.Chapter", "m:Exports Growth Streak", "m:Imports Growth Streak"],
                                                sort=("m:Exports Growth Streak", "Descending"))),
          (4 if ALL else 3, "v32RankYear", matrix("Export chapters in the top 10, by year (rank)", ["HS.Chapter"], ["Date.Year"], ["m:Exports Top 10 Rank in Year"]))]
    if not ALL:
        r3.append((3, "v33Volatility", table("Volatility: variation in monthly value", ["HS.Chapter", "m:Exports Monthly CV", "m:Imports Monthly CV"],
                                              sort=("m:Exports Monthly CV", "Descending"))))
    layout(pg, [
        (260, [(6, "v20TopExp", chart("clusteredBarChart", "Top 5 and bottom 5 export chapters, selected years", "HS.Chapter",
                                      ["m:Exports Top 5 (chapter)", "m:Exports Bottom 5 (chapter)"], sort=("m:Exports Window Value", "Descending"),
                                      colors={"m:Exports Top 5 (chapter)": NAVY, "m:Exports Bottom 5 (chapter)": GOLD})),
               (6, "v21TopImp", chart("clusteredBarChart", "Top 5 and bottom 5 import chapters, selected years", "HS.Chapter",
                                      ["m:Imports Top 5 (chapter)", "m:Imports Bottom 5 (chapter)"], sort=("m:Imports Window Value", "Descending"),
                                      colors={"m:Imports Top 5 (chapter)": NAVY, "m:Imports Bottom 5 (chapter)": GOLD}))]),
        (260, [(6, "v22MoveExp", chart("clusteredBarChart", "Biggest export movers, change over selected years", "HS.Chapter", ["m:Exports Top Movers (chapter)"],
                                       sort=("m:Exports Change", "Descending"), colors={"m:Exports Top Movers (chapter)": NAVY})),
               (6, "v23MoveImp", chart("clusteredBarChart", "Biggest import movers, change over selected years", "HS.Chapter", ["m:Imports Top Movers (chapter)"],
                                       sort=("m:Imports Change", "Descending"), colors={"m:Imports Top Movers (chapter)": GOLD}))]),
        (280, r3),
    ])
    pages.append(pg)

    # ---------- Products ----------
    pg = new_page("pg03Products", "Products", TTL + ": products", ["Year", "Chapter", "BigFive", "Country"])
    # matrix spans both rows, so place by hand
    pg.add("v20TreeExp", span_x(0), 200, span_w(4), 420, treemap("Exports by HS chapter (FOB)", "HS.Chapter", "Total Exports FOB"))
    pg.add("v21TreeImp", span_x(0), 640, span_w(4), 420, treemap("Imports by HS chapter", "HS.Chapter", "Imports Value"))
    pg.add("v22Matrix", span_x(4), 200, span_w(8), 860, matrix(
        "HS hierarchy: chapter > heading > subheading > item",
        ["HS.Chapter", "HS.Heading", "HS.Subheading", "HS.HS10 Item"], None,
        ["m:Total Exports FOB", "m:FOB Share %", "m:FOB YoY %", "m:Imports Value", "m:Imports Share %", "m:Imports YoY %", "m:Trade Balance"],
        row_active_first_only=True))
    pages.append(pg)

    # ---------- Countries (four markets) / Partners (all) ----------
    if not ALL:
        pg = new_page("pg04Countries", "Countries", TTL + ": countries", ["Year", "Chapter", "Basis"])
        layout(pg, [
            (430, [(6, "v20BarCountry", chart("clusteredBarChart", "Exports and imports by country", "Country.Country",
                                              ["m:Total Exports FOB", "m:Imports Value"], sort=("m:Total Trade", "Descending"),
                                              colors={"m:Total Exports FOB": NAVY, "m:Imports Value": GOLD})),
                   (6, "v21Table", table("Country summary", ["Country.Country", "m:Total Exports FOB", "m:FOB Share %", "m:FOB YoY %",
                                                              "m:Imports Value", "m:Imports Share %", "m:Imports YoY %", "m:Trade Balance"],
                                         sort=("m:Total Trade", "Descending")))]),
            (410, [(6, "v22LineExp", chart("lineChart", "Annual exports by country (FOB)", "Date.Year", ["m:Total Exports FOB"], series="Country.Country")),
                   (6, "v23LineImp", chart("lineChart", "Annual imports by country", "Date.Year", ["m:Imports Value"], series="Country.Country"))]),
        ])
        pages.append(pg)
    else:
        pg = new_page("pg04Partners", "Partners", TTL + ": trading partners", ["Window", "Period", "Basis", "MinBase", "Chapter"])
        layout(pg, [
            (420, [(8, "v20Top10", table("Ten largest trading partners, selected years",
                                         ["Country.Country", "m:Partner Total Trade (Top 10)", "m:Partner Exports (Top 10)", "m:Partner Imports (Top 10)",
                                          "m:Partner Balance (Top 10)", "m:Partner Rank Latest 12m (Top 10)", "m:Partner Rank Change (Top 10)"],
                                         sort=("m:Partner Total Trade (Top 10)", "Descending"))),
                   (4, "v21RankMove", chart("clusteredBarChart", "Places gained or lost, latest 12 months against comparison", "Country.Country",
                                            ["m:Partner Rank Change (Top 10)"], sort=("m:Partner Rank Change (Top 10)", "Descending"),
                                            colors={"m:Partner Rank Change (Top 10)": NAVY}))]),
            (420, [(4, "v22Emerging", table("When each country first reached the partner threshold",
                                            ["Country.Country", "m:Partner First Year Above Threshold", "m:Total Trade Latest 12m"],
                                            sort=("m:Partner First Year Above Threshold", "Descending"), totals=False)),
                   (4, "v23Growth", table("Fastest growing markets", ["Country.Country", "m:Exports Latest 12m", "m:Exports Change %", "m:Imports Latest 12m", "m:Imports Change %"],
                                          sort=("m:Exports Change %", "Descending"))),
                   (4, "v24Breadth", table("Range of products traded, selected years",
                                           ["Country.Country", "m:Exports Items Traded", "m:Imports Items Traded"], sort=("m:Exports Items Traded", "Descending")))]),
        ])
        pages.append(pg)

    # ---------- Concentration (all countries) ----------
    if ALL:
        pg = new_page("pg05Concentration", "Concentration", TTL + ": concentration and resilience", ["Window", "Period", "Basis", "Chapter", "BigFive"])
        layout(pg, [
            (300, [(4, "v20TopShare", chart("lineChart", "Share going to or from the top 3 and top 5 countries", "Date.Year",
                                            ["m:Exports Top 3 Share", "m:Exports Top 5 Share", "m:Imports Top 3 Share", "m:Imports Top 5 Share"])),
                   (4, "v21Hhi", chart("lineChart", "Concentration index (HHI) by year", "Date.Year", ["m:Exports HHI", "m:Imports HHI"],
                                       colors={"m:Exports HHI": NAVY, "m:Imports HHI": GOLD})),
                   (4, "v22Buyers", chart("clusteredBarChart", "Largest export buyers, share of selection", "Country.Country", ["m:Exports Share Top 10 (country)"],
                                          sort=("m:Exports Share Top 10 (country)", "Descending"), colors={"m:Exports Share Top 10 (country)": NAVY}))]),
            (270, [(6, "v23Single", table("Export products by number of buyers, HS6", ["HS.Subheading", "m:Exports Window Value", "m:Exports Partner Count",
                                                                                   "m:Exports Top Partner", "m:Exports Top Partner Share"],
                                          sort=("m:Exports Top Partner Share", "Descending"))),
                   (6, "v24Supply", table("Import products by number of suppliers, HS6", ["HS.Subheading", "m:Imports Window Value", "m:Imports Partner Count",
                                                                                      "m:Imports Top Partner", "m:Imports Top Partner Share"],
                                          sort=("m:Imports Top Partner Share", "Descending")))]),
            (250, [(12, "v25Vol", table("Volatility: variation in monthly value, selected years",
                                        ["HS.Chapter", "m:Exports Monthly CV", "m:Exports Lowest Month vs Average", "m:Imports Monthly CV", "m:Imports Lowest Month vs Average"],
                                        sort=("m:Exports Monthly CV", "Descending")))]),
        ])
        pages.append(pg)

    # ---------- Balance ----------
    pg = new_page("pg06Balance", "Balance", TTL + ": trade balance", ["Window", "Period", "Basis", "Chapter", "Country"])
    rows = []
    if ALL:
        rows.append((280, [(6, "v20BalCountry", chart("clusteredBarChart", "Balance by country: largest surpluses and deficits", "Country.Country",
                                                       ["m:Balance Top and Bottom 5 (country)"], sort=("m:Balance Window Value", "Descending"),
                                                       colors={"m:Balance Top and Bottom 5 (country)": NAVY})),
                           (6, "v21BalMoveCountry", chart("clusteredBarChart", "Balance change by country", "Country.Country", ["m:Balance Top Movers (country)"],
                                                          sort=("m:Balance Change", "Descending"), colors={"m:Balance Top Movers (country)": GOLD}))]))
    rows.append((280, [(6, "v22BalChapter", chart("clusteredBarChart", "Balance by chapter: largest surpluses and deficits", "HS.Chapter",
                                                  ["m:Balance Top and Bottom 5 (chapter)"], sort=("m:Balance Window Value", "Descending"),
                                                  colors={"m:Balance Top and Bottom 5 (chapter)": NAVY})),
                       (6, "v23BalMoveChapter", chart("clusteredBarChart", "Balance change by chapter", "HS.Chapter", ["m:Balance Top Movers (chapter)"],
                                                      sort=("m:Balance Change", "Descending"), colors={"m:Balance Top Movers (chapter)": GOLD}))]))
    rows.append((260 if ALL else 540, [(8, "v24BalMonth", chart("clusteredColumnChart", "Balance by month", "Date.Year Month", ["m:Trade Balance"], colors={"m:Trade Balance": NAVY})),
                                        (4, "v25BalAvg", chart("clusteredColumnChart", "Average balance by calendar month, full years", "Date.Month", ["m:Average Monthly Balance"],
                                                               colors={"m:Average Monthly Balance": GOLD}))]))
    layout(pg, rows)
    pages.append(pg)

    # ---------- Price and freight ----------
    pg = new_page("pg07Price", "Price and freight", TTL + ": price, volume and freight", ["Window", "Period", "Basis", "Chapter", "Country"])
    rows = [
        (280, [(6, "v20UnitValue", chart("lineChart", "Unit value by month (blank unless the selection has one unit of measure; try a single chapter)", "Date.Year Month",
                                         ["m:Export Unit Value", "m:Import Unit Value"], colors={"m:Export Unit Value": NAVY, "m:Import Unit Value": GOLD})),
               (6, "v21Pvm", nocat_chart("clusteredColumnChart", "Change split: price, volume, new and lost lines",
                                         ["m:Exports Price Effect", "m:Exports Volume Effect", "m:Exports New and Lost Lines",
                                          "m:Imports Price Effect", "m:Imports Volume Effect", "m:Imports New and Lost Lines"]))]),
        (280, [(6, "v22ImpInfl", table("Import unit prices by heading, largest by value first", ["HS.Heading", "m:Import Unit Value Latest 12m", "m:Import Unit Value Compare 12m",
                                                                                                 "m:Import Unit Value Change %", "m:Import Quantity Change %", "m:Imports Latest 12m"],
                                       sort=("m:Imports Latest 12m", "Descending"))),
               (6, "v23ExpPrice", table("Export unit prices by heading, largest by value first", ["HS.Heading", "m:Export Unit Value Latest 12m", "m:Export Unit Value Compare 12m",
                                                                                                  "m:Export Unit Value Change %", "m:Export Quantity Change %", "m:Exports Latest 12m"],
                                        sort=("m:Exports Latest 12m", "Descending")))]),
    ]
    fr = [(6, "v24FreightChapter", chart("clusteredBarChart", "Freight and insurance gap by chapter (CIF less VFD, share of VFD)", "HS.Chapter", ["m:Freight Gap %"],
                                         sort=("m:Freight Gap %", "Descending"), colors={"m:Freight Gap %": GOLD}))]
    if ALL:
        fr.insert(0, (6, "v25FreightCountry", chart("clusteredBarChart", "Freight and insurance gap by country", "Country.Country", ["m:Freight Gap %"],
                                                    sort=("m:Freight Gap %", "Descending"), colors={"m:Freight Gap %": GOLD})))
    else:
        fr = [(12, fr[0][1], fr[0][2])]
    rows.append((260, fr))
    layout(pg, rows)
    pages.append(pg)

    # ---------- Sectors and hub (all countries) ----------
    if ALL:
        pg = new_page("pg08Sectors", "Sectors and hub", TTL + ": sectors and hub role", ["Window", "Period", "Basis", "MinBase", "Chapter"])
        layout(pg, [
            (420, [(4, "v20BigFive", chart("columnChart", "Exports by Big Five sector and the rest (FOB)", "Date.Year", ["m:Total Exports FOB"], series="HS.Big Five Group")),
                   (4, "v21Niche", chart("clusteredBarChart", "Fastest growing exports outside the Big Five", "HS.Chapter", ["m:Exports Niche Top 10 Growth %"],
                                         sort=("m:Exports Niche Top 10 Growth %", "Descending"), colors={"m:Exports Niche Top 10 Growth %": SAGE})),
                   (4, "v22ReProd", chart("clusteredBarChart", "Re-exports by chapter, selected years", "HS.Chapter", ["m:Re-exports Top 10 (chapter)"],
                                          sort=("m:Re-exports Top 10 (chapter)", "Descending"), colors={"m:Re-exports Top 10 (chapter)": NAVY}))]),
            (420, [(6, "v23ReDest", chart("clusteredBarChart", "Re-export destinations, selected years", "Country.Country", ["m:Re-exports Top 10 (country)"],
                                          sort=("m:Re-exports Top 10 (country)", "Descending"), colors={"m:Re-exports Top 10 (country)": NAVY})),
                   (6, "v24DomRe", chart("lineChart", "Domestic exports and re-exports by month (FOB)", "Date.Year Month", ["m:Domestic Exports FOB", "m:Re-exports FOB"],
                                         colors={"m:Domestic Exports FOB": NAVY, "m:Re-exports FOB": GOLD}))]),
        ])
        pages.append(pg)

    # ---------- Import use (BEC) ----------
    pg = new_page("pg12ImportUse", "Import use", TTL + ": imports by end use (capital, intermediate, consumption)", ["Window", "Period", "Basis", "BECCat", "Chapter", "Country"])
    layout(pg, [
        (140, [(3, "v10KpiCap", card("Capital goods, share of imports", "Capital Goods Share of Imports")),
               (3, "v11KpiInt", card("Intermediate goods, share of imports", "Intermediate Goods Share of Imports")),
               (3, "v12KpiCon", card("Consumption goods, share of imports", "Consumption Goods Share of Imports")),
               (3, "v13KpiUnc", card("Other and unclassified, share of imports", "Unclassified Share of Imports"))]),
        (340, [(5, "v20ColYear", chart("columnChart", "Imports by end use and year", "Date.Year", ["m:Imports Value"], series="BEC.Broad Category")),
               (7, "v21TabCat", table("End use categories: selected years", ["BEC.Broad Category", "m:Imports Window Value", "m:Imports Share of Window",
                                                                              "m:Imports Latest 12m", "m:Imports Change %", "m:Imports Share Change (pts)"]))]),
        (340, [(6, "v22TabBec", table("BEC codes", ["BEC.BEC Description", "m:Imports Window Value", "m:Imports Share of Window", "m:Imports Change %"],
                                      sort=("m:Imports Window Value", "Descending"))),
               (6, "v23BarChap", chart("clusteredBarChart", "Top 10 import chapters in the categories selected", "HS.Chapter", ["m:Imports Top 10 (chapter)"],
                                       sort=("m:Imports Top 10 (chapter)", "Descending"), colors={"m:Imports Top 10 (chapter)": GOLD}))]),
    ])
    pages.append(pg)

    # ---------- Seasonality ----------
    pg = new_page("pg09Seasonality", "Seasonality", TTL + ": seasonality", ["Basis", "Chapter", "Country", "BigFive"])
    layout(pg, [
        (410, [(6, "v20HeatExp", matrix("Exports: each month's share of its year", ["Date.Month"], ["Date.Year"], ["m:Exports Month Share of Year"])),
               (6, "v21HeatImp", matrix("Imports: each month's share of its year", ["Date.Month"], ["Date.Year"], ["m:Imports Month Share of Year"]))]),
        (310, [(3, "v22Index", chart("lineChart", "Seasonal index by month, full years (1.00 is an average month)", "Date.Month",
                                     ["m:Exports Seasonal Index", "m:Imports Seasonal Index"], colors={"m:Exports Seasonal Index": NAVY, "m:Imports Seasonal Index": GOLD})),
               (3, "v23Peak", table("Peak month by year", ["Date.Year", "m:Exports Peak Month", "m:Imports Peak Month"], totals=False)),
               (6, "v24Xmas", table("Imports: October to December against January to September", ["m:Imports Pre-Christmas Index", "HS.Chapter"],
                                    sort=("m:Imports Pre-Christmas Index", "Descending")))]),
        (100, [(6, "v25PeakExp", card("Exports: typical peak month, full years (highest seasonal index)", "Exports Peak Month")),
               (6, "v26PeakImp", card("Imports: typical peak month, full years (highest seasonal index)", "Imports Peak Month"))]),
    ])
    pages.append(pg)

    # ---------- Detail ----------
    pg = new_page("pg10Detail", "Detail", TTL + ": detail", ["Year", "Chapter", "Country", "ImpStatus", "ExpStatus"])
    layout(pg, [
        (420, [(12, "v20TableImp", table("Imports by month, item and country", ["Date.Year Month", "Country.Country", "HS.HS10 Item", "Imports.UOM", "m:Import Quantity",
                                                                              "m:Imports VFD", "m:Imports CIF"], sort=("m:Imports CIF", "Descending")))]),
        (420, [(12, "v21TableExp", table("Exports by month, item and country", ["Date.Year Month", "Country.Country", "HS.HS10 Item", "Exports.UOM", "m:Export Quantity",
                                                                              "m:Domestic Exports FOB", "m:Re-exports FOB", "m:Total Exports FOB"], sort=("m:Total Exports FOB", "Descending")))]),
    ])
    pages.append(pg)

    # ---------- Definitions and notes ----------
    pg = Page("pg11Definitions", "Definitions and notes")
    pg.add("v00Title", 30, 15, 1100, 60, textbox([(None, TTL + ": definitions and notes", 20)]))
    pg.visuals[-1]["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["textStyle"]["fontWeight"] = "bold"
    pg.add("v00DataNote", 1150, 15, 740, 60, base_visual("card", {"Values": {"projections": [proj("m:Data Note")]}}, "",
           {"categoryLabels": [{"properties": {"show": lit("false")}}], "labels": [{"properties": {"fontSize": lit("11D")}}]}))
    defs = [
        ("Values", None, 16),
        ("FOB (free on board) - ", "The value of exported goods at the New Zealand border, before international freight and insurance. Total exports are domestic exports plus re-exports.", 11),
        ("CIF (cost, insurance and freight) - ", "The value of imported goods at the New Zealand border including international freight and insurance. Stats NZ's headline import basis.", 11),
        ("VFD (value for duty) - ", "The customs value, generally the price paid excluding international freight and insurance.", 11),
        ("Import basis slicer - ", "Chooses whether import totals, trade balance and total trade use CIF or VFD. Exports are always FOB, so the balance mixes the two valuations and the page says which.", 11),
        ("Freight gap - ", "CIF less VFD as a share of VFD. It approximates freight and insurance and is not an exact figure.", 11),
        ("Re-exports - ", "Goods imported and exported again without substantial change.", 11),
        ("Trade balance - ", "Exports FOB less imports on the chosen basis. Positive is a surplus, negative a deficit.", 11),
        ("Unit value - ", "Value divided by quantity. Shown only where one unit of measure is in context, so kilograms and litres are never added together.", 11),
        ("Price and volume split - ", "Compares each item, unit and country line traded in both 12-month periods. Price effect is the change in unit value times current quantity. Volume effect is the change in quantity times the earlier unit value. The remainder is lines traded in only one period.", 11),
        ("Big Five - ", "Meat (chapter 02), dairy (04), meat preparations (16), forestry (44) and pulp and paper (47 and 48). Other chapters are grouped as Other.", 11),
        ("HHI - ", "Herfindahl-Hirschman index: the sum of squared country shares times 10,000. Higher means more concentrated.", 11),
        ("Seasonal heatmaps - ", "Each cell is the month's share of its calendar year. The part year shows shares of the months so far, so its cells are not comparable with full years.", 11),
        ("Seasonal index - ", "A month's value divided by the average month of its year, averaged across full years. 1.00 is an average month.", 11),
        ("Peak month - ", "The month with the highest value in each year. The cards under the table on the Seasonality page show the month with the highest seasonal index across full years, so growth over time and the part year do not distort it.", 11),
    ]
    notes = [
        ("Notes and caveats", None, 16),
        ("Scope - ", "@@SCOPE@@", 11),
        ("Windows - ", "Period (1, 2, 5 or 10 years) and Window set the dates used on the Rankings, Partners, Concentration, Balance, Price and freight and Sectors pages. Rolling 12 months ends at the latest month with data. Calendar years ends at 31 December of the last full year.", 11),
        ("Part year - ", "In Calendar years mode the part year is left out of the windows, so the latest year with 12 months is the end point. The part year appears through the year-to-date measures on the Overview page, which compare it with the same months of the previous year.", 11),
        ("Change over years - ", "Change compares the 12 months ending at the window end with the 12 months ending the selected number of years earlier. Rankings by value use the whole selected span.", 11),
        ("Provisional data - ", "The latest months are provisional and may be revised. Rolling windows include them. The data note at the top of each page names the first provisional month.", 11),
        ("Minimum base - ", "Percentage changes from very small bases can mislead. The Min base slicer hides a percentage when the comparison value is below the chosen amount.", 11),
        ("Import end use grouping - ", "BEC codes 11 and 12 are food and beverage parent codes with no stated use, so they sit in Other and unclassified. BEC code 32 (processed fuels) sits in intermediate goods.", 11),
        ("Price and volume - ", "Unit values and the price and volume split use lines defined by HS10 item, unit of measure and country, so only like units are compared. Lines whose unit price moved more than fivefold between the two periods are treated as likely quantity errors in the source and fall into New and lost lines. Unit values are blank where a selection mixes units of measure.", 11),
        ("Top and bottom five - ", "Bottom five lists chapters with a value above zero, so empty chapters are not ranked.", 11),
        ("Classification - ", "Chapters, headings and subheadings come from the HS10 code and the current HS classification. Codes retired by HS revisions keep the description from the trade files and are flagged as not in the current HS.", 11),
        ("Import end use - ", "Imports only. The first six digits of each HS10 code are matched to the World Bank WITS concordance from HS to BEC (broad economic categories), using the HS version in force: HS 2012 for 2015 and 2016, HS 2017 for 2017 to 2021 and HS 2022 from 2022. BEC codes are grouped into capital goods (41, 521), intermediate goods (111, 121, 21, 22, 31, 32, 322, 42, 53) and consumption goods (112, 122, 51, 522, 61, 62, 63). Other and unclassified holds BEC 7, food and beverage codes 11 and 12 with no stated use, and codes not in the concordance, such as chapter 98 and coins.", 11),
        ("Source - ", "Stats NZ overseas merchandise trade, licensed for re-use under Creative Commons Attribution 4.0 International.", 11),
    ]
    scope_text = "Scope: all countries." if ALL else "Scope: Singapore, Indonesia, Malaysia and Viet Nam only. Rankings of partners, concentration, the Big Five and hub pages are in the all-countries report."
    notes = [(a, b.replace("@@SCOPE@@", scope_text) if b else b, c) for a, b, c in notes]
    pg.add("v01Values", 30, 90, 900, 970, textbox(defs))
    pg.add("v02Notes", 960, 90, 930, 970, textbox(notes))
    pages.append(pg)
    return pages


def build_report(rp_dir, sm_rel, display, scope):
    pages = pages_for(scope)
    D = os.path.join(rp_dir, "definition")
    jwrite(os.path.join(rp_dir, "definition.pbir"), {"version": "4.0", "datasetReference": {"byPath": {"path": "../" + sm_rel}}})
    src = os.path.join(TRADE, "Archive", "Imports", "imports.Report")
    os.makedirs(D, exist_ok=True)
    shutil.copy(os.path.join(src, "definition", "report.json"), os.path.join(D, "report.json"))
    shutil.copy(os.path.join(src, "definition", "version.json"), os.path.join(D, "version.json"))
    shutil.copytree(os.path.join(src, "StaticResources"), os.path.join(rp_dir, "StaticResources"), dirs_exist_ok=True)
    jwrite(os.path.join(D, "pages", "pages.json"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.id for p in pages], "activePageName": pages[0].id})
    for p in pages:
        jwrite(os.path.join(D, "pages", p.id, "page.json"), {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
            "name": p.id, "displayName": p.name, "displayOption": "FitToPage", "height": PH, "width": PW})
        for v in p.visuals:
            jwrite(os.path.join(D, "pages", p.id, "visuals", v["name"], "visual.json"), v)
    return pages


def build_project(folder, slug, scope):
    root = os.path.join(TRADE, folder)
    if os.path.exists(root):
        for sub in (slug + ".Report", slug + ".SemanticModel", "DAX"):
            shutil.rmtree(os.path.join(root, sub), ignore_errors=True)
    sm = os.path.join(root, slug + ".SemanticModel")
    rp = os.path.join(root, slug + ".Report")
    jwrite(os.path.join(root, slug + ".pbip"), {"version": "1.0", "artifacts": [{"report": {"path": slug + ".Report"}}], "settings": {"enableAutoRecovery": True}})
    jwrite(os.path.join(sm, "definition.pbism"), {"version": "4.2", "settings": {}})
    for p, kind in ((sm, "SemanticModel"), (rp, "Report")):
        jwrite(os.path.join(p, ".platform"), {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": kind, "displayName": slug},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid5(NS, slug + kind))}})
    build_model(sm, scope)
    write_dax_files(root, scope)
    pages = build_report(rp, slug + ".SemanticModel", slug, scope)
    nvis = sum(len(p.visuals) for p in pages)
    print("%s: %d pages, %d visuals, %d measures" % (folder, len(pages), nvis, len(MEASURES)))


if __name__ == "__main__":
    build_project("Trade-AllCountries", "trade-allcountries", "all")
    build_project("Trade-4Markets", "trade-4markets", "four")
