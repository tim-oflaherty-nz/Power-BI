"""Build Exports\\exports.pbip by copying the finished imports.pbip and rewriting it for exports.

Run on the device: python3 build_exports_pbip.py <Trade folder>
Leaves Imports untouched. Overwrites Exports\\exports.* (not the CSVs).
"""
import json, os, re, shutil, sys, uuid

TRADE = sys.argv[1]
SRC = os.path.join(TRADE, "Imports")
DST = os.path.join(TRADE, "Exports")
WIN_TRADE = r"C:\Users\Tim\source\repos\Power-BI\Trade"

SM_SRC, SM = os.path.join(SRC, "imports.SemanticModel"), os.path.join(DST, "exports.SemanticModel")
RP_SRC, RP = os.path.join(SRC, "imports.Report"), os.path.join(DST, "exports.Report")

for p in (SM, RP):
    if os.path.exists(p):
        shutil.rmtree(p)
ignore = shutil.ignore_patterns(".pbi", "diagramLayout.json", "cache.abf")
shutil.copytree(SM_SRC, SM, ignore=ignore)
shutil.copytree(RP_SRC, RP, ignore=ignore)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------- pbip, pbir, platform ----------
write(os.path.join(DST, "exports.pbip"), json.dumps({
    "version": "1.0",
    "artifacts": [{"report": {"path": "exports.Report"}}],
    "settings": {"enableAutoRecovery": True}}, indent=2))
write(os.path.join(RP, "definition.pbir"), json.dumps({
    "version": "4.0",
    "datasetReference": {"byPath": {"path": "../exports.SemanticModel"}}}, indent=2))
for folder, kind in ((SM, "SemanticModel"), (RP, "Report")):
    write(os.path.join(folder, ".platform"), json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": kind, "displayName": "exports"},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid4())}}, indent=2))

# ---------- semantic model ----------
D = os.path.join(SM, "definition")
T = os.path.join(D, "tables")
os.remove(os.path.join(T, "Imports.tmdl"))

model = read(os.path.join(D, "model.tmdl")).replace("ref table Imports", "ref table Exports")
write(os.path.join(D, "model.tmdl"), model)

write(os.path.join(D, "relationships.tmdl"), """relationship Exports_HS10_HS_HS10
\tfromColumn: Exports.HS10
\ttoColumn: HS.HS10

relationship Exports_Country_Country_Country
\tfromColumn: Exports.Country
\ttoColumn: Country.Country

relationship Exports_MonthDate_Date_Date
\tfromColumn: Exports.MonthDate
\ttoColumn: Date.Date
""")

write(os.path.join(D, "expressions.tmdl"), r'''/// Folder holding the yearly 'YYYY Exports.csv' files
expression FolderPath = "%s\Exports" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
	lineageTag: LT

/// Reads one yearly file. Columns are named by position because the 2026 file uses different header names.
expression fnReadExports =
		(content as binary) as table =>
		let
		    Csv = Csv.Document(content, [Delimiter = ",", Columns = 12, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
		    NoHeader = Table.Skip(Csv, 1),
		    Named = Table.RenameColumns(NoHeader, List.Zip({
		        {"Column1", "Column2", "Column3", "Column4", "Column5", "Column6", "Column7", "Column8", "Column9", "Column10", "Column11", "Column12"},
		        {"month", "hs", "hs_desc", "uom", "country", "dom_fob", "dom_qty", "re_fob", "re_qty", "tot_fob", "tot_qty", "status"}}))
		in
		    Named
	lineageTag: LT

expression ExportsRaw =
		let
		    Source = Folder.Files(FolderPath),
		    Files = Table.SelectRows(Source, each Text.EndsWith([Name], " Exports.csv") and Text.Lower([Folder Path]) = Text.Lower(FolderPath & "\")),
		    Read = Table.AddColumn(Files, "Data", each fnReadExports([Content])),
		    Combined = Table.Combine(Read[Data])
		in
		    Combined
	lineageTag: LT

expression HSC10Ref =
		let
		    Source = Csv.Document(File.Contents(ReferencePath & "\HSC10.csv"), [Delimiter = ",", Columns = 2, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
		    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
		    Padded = Table.AddColumn(Promoted, "CodeP", each
		        let c = Text.Trim([Code]), n = Text.Length(c),
		            w = if n <= 2 then 2 else if n <= 4 then 4 else if n <= 6 then 6 else 10
		        in Text.PadStart(c, w, "0"), type text),
		    Result = Table.SelectColumns(Padded, {"CodeP", "Descriptor"})
		in
		    Result
	lineageTag: LT

/// Shared folder holding HSC10.csv (used by imports and exports)
expression ReferencePath = "%s\Reference" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
	lineageTag: LT
''' % (WIN_TRADE, WIN_TRADE))


def col(name, dtype, fmt=None, hidden=True, summ="none", desc=None):
    s = ""
    if desc:
        s += "\t/// %s\n" % desc
    s += "\tcolumn %s\n\t\tdataType: %s\n" % (name, dtype)
    if hidden:
        s += "\t\tisHidden\n"
    if fmt:
        s += "\t\tformatString: %s\n" % fmt
    s += "\t\tlineageTag: LT\n\t\tsummarizeBy: %s\n\t\tsourceColumn: %s\n\n" % (summ, name)
    return s


exports = "/// Monthly NZ merchandise exports by HS10 item and country of destination. Values NZD FOB.\ntable Exports\n\tlineageTag: LT\n\n"
exports += col("MonthDate", "dateTime", "mmm yyyy")
exports += col("HS10", "string")
exports += col("Country", "string")
exports += col("UOM", "string", hidden=False, desc="Unit of measure for quantities (blank for value-only items)")
exports += col("DomesticFOB", "int64", "#,0", summ="sum", desc="Exports of New Zealand-produced goods, NZD FOB")
exports += col("ReexportFOB", "int64", "#,0", summ="sum", desc="Re-exports of goods previously imported, NZD FOB")
exports += col("TotalFOB", "int64", "#,0", summ="sum", desc="Domestic exports plus re-exports, NZD FOB")
exports += col("DomesticQty", "double", "#,0", summ="sum")
exports += col("ReexportQty", "double", "#,0", summ="sum")
exports += col("TotalQty", "double", "#,0", summ="sum")
exports += col("Status", "string", hidden=False)
exports += """\tpartition Exports = m
\t\tmode: import
\t\tsource =
\t\t\t\tlet
\t\t\t\t    Source = ExportsRaw,
\t\t\t\t    ToNum = (t as nullable text) as nullable number =>
\t\t\t\t        let s = if t = null then "" else Text.Trim(Text.Remove(t, {",", " "})) in
\t\t\t\t        if s = "" then null else Number.FromText(s, "en-US"),
\t\t\t\t    Added = Table.AddColumn(Source, "MonthDate", each #date(Number.FromText(Text.Start([month], 4)), Number.FromText(Text.End([month], 2)), 1), type date),
\t\t\t\t    HS = Table.AddColumn(Added, "HS10", each Text.PadStart(Text.Trim([hs]), 10, "0"), type text),
\t\t\t\t    Ctry = Table.AddColumn(HS, "Country", each if [country] = "Naoero" then "Nauru" else [country], type text),
\t\t\t\t    UOM = Table.AddColumn(Ctry, "UOM", each if Text.Trim([uom]) = "" then null else Text.Trim([uom]), type text),
\t\t\t\t    DomFOB = Table.AddColumn(UOM, "DomesticFOB", each ToNum([dom_fob]), Int64.Type),
\t\t\t\t    ReFOB = Table.AddColumn(DomFOB, "ReexportFOB", each ToNum([re_fob]), Int64.Type),
\t\t\t\t    TotFOB = Table.AddColumn(ReFOB, "TotalFOB", each ToNum([tot_fob]), Int64.Type),
\t\t\t\t    DomQty = Table.AddColumn(TotFOB, "DomesticQty", each ToNum([dom_qty]), type number),
\t\t\t\t    ReQty = Table.AddColumn(DomQty, "ReexportQty", each ToNum([re_qty]), type number),
\t\t\t\t    TotQty = Table.AddColumn(ReQty, "TotalQty", each ToNum([tot_qty]), type number),
\t\t\t\t    Status = Table.AddColumn(TotQty, "Status", each [status], type text),
\t\t\t\t    Result = Table.SelectColumns(Status, {"MonthDate", "HS10", "Country", "UOM", "DomesticFOB", "ReexportFOB", "TotalFOB", "DomesticQty", "ReexportQty", "TotalQty", "Status"})
\t\t\t\tin
\t\t\t\t    Result

"""
write(os.path.join(T, "Exports.tmdl"), exports)

hs = read(os.path.join(T, "HS.tmdl"))
hs = hs.replace("ImportsRaw", "ExportsRaw").replace("from the import files", "from the export files")
write(os.path.join(T, "HS.tmdl"), hs)

ctry = read(os.path.join(T, "Country.tmdl"))
ctry = ctry.replace("Imports", "Exports").replace("/// Country of origin", "/// Country of destination")
write(os.path.join(T, "Country.tmdl"), ctry)

dt = read(os.path.join(T, "Date.tmdl")).replace("Imports[MonthDate]", "Exports[MonthDate]")
write(os.path.join(T, "Date.tmdl"), dt)

M = [
    ("Total Exports FOB", "SUM ( Exports[TotalFOB] )", r"\$#,0", "Value", "Domestic exports plus re-exports, NZD FOB. Headline measure."),
    ("Domestic Exports FOB", "SUM ( Exports[DomesticFOB] )", r"\$#,0", "Value", "Exports of New Zealand-produced goods, NZD FOB"),
    ("Re-exports FOB", "SUM ( Exports[ReexportFOB] )", r"\$#,0", "Value", "Goods imported and then exported without substantial change, NZD FOB"),
    ("Re-export Share %", "DIVIDE ( [Re-exports FOB], [Total Exports FOB] )", "0.0%", "Value", None),
    ("Quantity", "IF ( HASONEVALUE ( Exports[UOM] ), SUM ( Exports[TotalQty] ) )", "#,0", "Value", "Total exports quantity. Only returns a value when a single unit of measure is in context"),
    ("Latest Data Month", "CALCULATE ( MAX ( Exports[MonthDate] ), REMOVEFILTERS () )", "mmmm yyyy", "Info", None),
    ("Total Exports FOB PY", "CALCULATE ( [Total Exports FOB], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )", r"\$#,0", "Time", None),
    ("FOB YoY %", "DIVIDE ( [Total Exports FOB] - [Total Exports FOB PY], [Total Exports FOB PY] )", "+0.0%;-0.0%;0.0%", "Time", None),
    ("Total Exports FOB YTD", "CALCULATE ( [Total Exports FOB], DATESYTD ( 'Date'[Date] ) )", r"\$#,0", "Time", None),
    ("Total Exports FOB PY YTD",
     "\n\t\t\tVAR Latest = [Latest Data Month]\n\t\t\tVAR Cap = IF ( MAX ( 'Date'[Year] ) = YEAR ( Latest ), MONTH ( Latest ), 12 )\n\t\t\tRETURN\n\t\t\t    CALCULATE ( [Total Exports FOB], DATESYTD ( SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), 'Date'[Month Number] <= Cap )",
     r"\$#,0", "Time", "Prior-year YTD, capped at the latest month with data so a part year compares like for like"),
    ("FOB YTD YoY %", "DIVIDE ( [Total Exports FOB YTD] - [Total Exports FOB PY YTD], [Total Exports FOB PY YTD] )", "+0.0%;-0.0%;0.0%", "Time", None),
    ("Total Exports FOB Rolling 12m", "CALCULATE ( [Total Exports FOB], DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -12, MONTH ) )", r"\$#,0", "Time", None),
    ("FOB Share %", "DIVIDE ( [Total Exports FOB], CALCULATE ( [Total Exports FOB], ALLSELECTED ( HS ), ALLSELECTED ( Country ) ) )", "0.0%", "Value", None),
    ("Provisional FOB", "CALCULATE ( [Total Exports FOB], Exports[Status] = \"Provisional\" )", r"\$#,0", "Info", None),
    ("Data Note",
     "\n\t\t\tVAR Latest = [Latest Data Month]\n\t\t\tVAR Prov = CALCULATE ( MIN ( Exports[MonthDate] ), Exports[Status] = \"Provisional\", REMOVEFILTERS () )\n\t\t\tRETURN\n\t\t\t    \"Data to \" & FORMAT ( Latest, \"mmmm yyyy\" )\n\t\t\t        & IF ( NOT ISBLANK ( Prov ), \". \" & FORMAT ( Prov, \"mmmm yyyy\" ) & \" onward is provisional.\", \".\" )\n\t\t\t        & \" Values NZD FOB.\"",
     None, "Info", None),
    ("Countries Count", "DISTINCTCOUNT ( Exports[Country] )", "#,0", "Info", None),
    ("HS10 Count", "DISTINCTCOUNT ( Exports[HS10] )", "#,0", "Info", None),
]
ms = "/// Report measures\ntable _Measures\n\tlineageTag: LT\n\n"
for name, expr, fmt, folder, desc in M:
    q = "'%s'" % name if re.search(r"[^A-Za-z0-9_]", name) else name
    if desc:
        ms += "\t/// %s\n" % desc
    ms += "\tmeasure %s = %s\n" % (q, expr)
    if fmt:
        ms += "\t\tformatString: %s\n" % fmt
    ms += "\t\tdisplayFolder: %s\n\t\tlineageTag: LT\n\n" % folder
ms += "\tcolumn x\n\t\tisHidden\n\t\tisNameInferred\n\t\tsourceColumn: [x]\n\n\tpartition _Measures = calculated\n\t\tmode: import\n\t\tsource = ROW ( \"x\", BLANK () )\n\n"
write(os.path.join(T, "_Measures.tmdl"), ms)

# fresh lineage tags everywhere in the model
for root, _, files in os.walk(D):
    for fn in files:
        if fn.endswith(".tmdl"):
            p = os.path.join(root, fn)
            s = re.sub(r"lineageTag: [0-9a-fA-F-]+|lineageTag: LT", lambda m: "lineageTag: " + str(uuid.uuid4()), read(p))
            write(p, s)

# ---------- report ----------
MEASURE_MAP = [
    ("Imports CIF Rolling 12m", "Total Exports FOB Rolling 12m"),
    ("Imports CIF PY YTD", "Total Exports FOB PY YTD"),
    ("Imports CIF YTD", "Total Exports FOB YTD"),
    ("Imports CIF PY", "Total Exports FOB PY"),
    ("Imports CIF", "Total Exports FOB"),
    ("Imports VFD", "Domestic Exports FOB"),
    ("Freight and Insurance", "Re-exports FOB"),
    ("CIF YTD YoY %", "FOB YTD YoY %"),
    ("CIF YoY %", "FOB YoY %"),
    ("CIF Share %", "FOB Share %"),
    ("Provisional CIF", "Provisional FOB"),
]
TEXT_MAP = [
    ("'Annual imports (CIF)'", "'Annual exports (FOB)'"),
    ("'Annual trend for selection (CIF)'", "'Annual trend for selection (FOB)'"),
    ("'Freight and insurance (CIF less VFD)'", "'Re-exports (FOB, NZD)'"),
    ("'Imports (CIF, NZD)'", "'Total exports (FOB, NZD)'"),
    ("'Imports (VFD, NZD)'", "'Domestic exports (FOB, NZD)'"),
    ("'Imports by HS chapter (CIF)'", "'Exports by HS chapter (FOB)'"),
    ("'Imports by country of origin (CIF)'", "'Exports by country of destination (FOB)'"),
    ("'Imports by country (CIF)'", "'Exports by country of destination (FOB)'"),
    ("'Monthly imports (CIF)'", "'Monthly exports (FOB)'"),
    ("'Share of imports by HS chapter (CIF)'", "'Share of exports by HS chapter (FOB)'"),
    ('"NZ merchandise imports"', '"NZ merchandise exports"'),
    ('"Imports by product"', '"Exports by product"'),
    ('"Imports by country of origin"', '"Exports by country of destination"'),
    ('"Import detail"', '"Export detail"'),
]
PAGES = os.path.join(RP, "definition", "pages")
for root, _, files in os.walk(PAGES):
    for fn in files:
        if fn != "visual.json":
            continue
        p = os.path.join(root, fn)
        s = read(p)
        for a, b in MEASURE_MAP:
            s = s.replace('"Property": "%s"' % a, '"Property": "%s"' % b)
            s = s.replace('"_Measures.%s"' % a, '"_Measures.%s"' % b)
            s = s.replace('"nativeQueryRef": "%s"' % a, '"nativeQueryRef": "%s"' % b)
            s = s.replace("_Measures.%s)" % a, "_Measures.%s)" % b)
        s = s.replace('"Entity": "Imports"', '"Entity": "Exports"').replace('"Imports.', '"Exports.')
        for a, b in TEXT_MAP:
            s = s.replace(a, b)
        j = json.loads(s)
        # clear any slicer selection saved in the imports report
        gen = j.get("visual", {}).get("objects", {}).get("general")
        if j.get("visual", {}).get("visualType") == "slicer" and gen:
            for g in gen:
                g.get("properties", {}).pop("filter", None)
            j["visual"]["objects"]["general"] = [g for g in gen if g.get("properties")]
            if not j["visual"]["objects"]["general"]:
                del j["visual"]["objects"]["general"]
        # detail table: add re-exports column between domestic and total
        if j.get("name") == "v20Table" and "pg04Detail" in p:
            proj = j["visual"]["query"]["queryState"]["Values"]["projections"]
            i = next(k for k, x in enumerate(proj) if x.get("nativeQueryRef") == "Domestic Exports FOB")
            proj.insert(i + 1, {
                "field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "Re-exports FOB"}},
                "queryRef": "_Measures.Re-exports FOB", "nativeQueryRef": "Re-exports FOB"})
        write(p, json.dumps(j, indent=2, ensure_ascii=False))


# ---------- definitions page ----------
def para_head(t):
    return {"textRuns": [{"value": t, "textStyle": {"fontSize": "16pt", "fontWeight": "bold"}}]}


def para(term, text):
    return {"textRuns": [{"value": term + " - ", "textStyle": {"fontSize": "11pt", "fontWeight": "bold"}},
                         {"value": text, "textStyle": {"fontSize": "11pt"}}]}


BLANK = {"textRuns": [{"value": ""}]}
DEFS = {
    "v01Values": [
        para_head("Values"),
        para("FOB (free on board)", "The value of goods once loaded on the ship or aircraft at the New Zealand port of departure. It excludes international freight and insurance to the overseas buyer. Stats NZ values exports this way, and it is the basis for every value in this report."),
        para("Total exports", "Domestic exports plus re-exports. The headline measure in this report."),
        para("Domestic exports", "Goods grown, produced or manufactured in New Zealand, including imported goods that were substantially changed here."),
        para("Re-exports", "Goods that were imported and are exported again without substantial change, for example machinery sent back to the supplier."),
        para("CIF (cost, insurance and freight)", "The value of goods including freight and insurance to the destination. Imports are valued CIF, so an exports FOB figure is not directly comparable with an imports CIF figure."),
        para("NZD", "All values are in New Zealand dollars at the time of trade. They are not adjusted for inflation or exchange-rate movements."),
        para("Merchandise trade", "Physical goods crossing the New Zealand border. Services, such as tourism or education, are not included."),
        BLANK,
        para_head("Measures"),
        para("YTD (year to date)", "From January to the latest month in the selection."),
        para("Change on same period last year", "The current period compared with the same months of the previous year. For 2026 this compares January to the latest month with the same months of 2025."),
        para("Rolling 12 months", "The total for the 12 months ending in the selected month."),
        para("Share %", "Value as a percentage of the total for the current selection."),
    ],
    "v02Classification": [
        para_head("Product classification"),
        para("HS (Harmonized System)", "The international product classification maintained by the World Customs Organization. It is revised about every five years."),
        para("Chapter", "The first 2 digits of the code. A broad product group, for example 04 Dairy produce."),
        para("Heading", "The first 4 digits. A narrower product group within a chapter."),
        para("Subheading", "The first 6 digits. The most detailed level that is the same in every country."),
        para("HS10 item", "The full 10-digit code. Digits 7 to 10 are New Zealand extensions used for statistical purposes."),
        para("Chapters 98 and 99", "New Zealand-specific provisions, for example confidential items and goods not classified elsewhere."),
        para("Confidential items", "Trade that Stats NZ suppresses at item level to protect individual exporters. It is reported under a single code (9809000000), so the true product is not shown."),
        para("(not in current HS)", "A code used in earlier years that a later HS revision replaced. It no longer appears in the current HSC10 classification."),
        BLANK,
        para_head("Units of measure"),
        para("Quantity", "Total exports quantity in the unit shown for the item. It is only meaningful for one unit at a time, and many items are recorded by value only."),
        para("Common unit codes", "NMB number of items, KGM kilograms, LTR litres, MTK square metres, NPR pairs, TNE tonnes."),
    ],
    "v03Origin": [
        para_head("Destination and status"),
        para("Country of destination", "The country the goods are shipped to, as known at the time of export. It is not necessarily where the goods are finally consumed, for example goods sent through a trading hub such as Singapore or Hong Kong."),
        para("Not Stated", "The destination was not recorded. It appears in 2015 only."),
        para("Final", "Figures that are not expected to change."),
        para("Provisional", "Early figures for recent months. They may be revised as late or corrected export entries are processed. The data note at the top of each page shows which months are provisional."),
        BLANK,
        para_head("Data notes"),
        para("Source files", "Yearly export files for 2015 to 2026, by month, HS10 item and country of destination. The 2026 file uses different column names, so columns are read by position."),
        para("Classification lookup", "HSC10.csv, the current 10-digit HS classification, supplies chapter, heading and subheading names. For older codes, the item descriptions come from the export files."),
        para("Naoero", "Merged into Nauru. The 2026 file switches from Nauru to Naoero in June 2026; both names refer to the same country."),
    ],
}
for v, paras in DEFS.items():
    p = os.path.join(PAGES, "pg05Definitions", "visuals", v, "visual.json")
    j = json.loads(read(p))
    j["visual"]["objects"]["general"][0]["properties"]["paragraphs"] = paras
    write(p, json.dumps(j, indent=2, ensure_ascii=False))

# ---------- leftovers check ----------
left = []
for root, _, files in os.walk(DST):
    if ".csv" in root:
        continue
    for fn in files:
        if fn.endswith((".json", ".tmdl", ".pbir", ".pbip", ".pbism")) and "BaseThemes" not in root and "RegisteredResources" not in root:
            s = read(os.path.join(root, fn))
            for w in re.findall(r"[^\"\n]{0,30}(?:[Ii]mport|CIF|VFD|[Oo]rigin)[^\"\n]{0,30}", s):
                left.append((os.path.relpath(os.path.join(root, fn), DST), w))
for x in left:
    print("CHECK", x)
print("done")
