"""Set Overview chart colours: trend lines navy, bars and columns gold.
Usage: python3 set_overview_colours.py <path to *.Report folder>
Close the report in Power BI Desktop first.
"""
import glob, json, os, sys

NAVY, GOLD = "#25455F", "#A8863F"
rep = sys.argv[1]
page = os.path.join(rep, "definition", "pages", "0dcde574ce3ff1989beb", "visuals")
for f in sorted(glob.glob(os.path.join(page, "*", "visual.json"))):
    with open(f, encoding="utf-8") as fh:
        j = json.load(fh)
    vt = j["visual"]["visualType"]
    if vt == "lineChart":
        colour = NAVY
    elif vt in ("clusteredColumnChart", "clusteredBarChart", "columnChart", "barChart"):
        colour = GOLD
    else:
        continue
    refs = [p["queryRef"] for k, v in j["visual"]["query"]["queryState"].items()
            if k in ("Y", "Values") for p in v["projections"]]
    lit = {"solid": {"color": {"expr": {"Literal": {"Value": "'%s'" % colour}}}}}
    points = [{"properties": {"fill": lit}, "selector": {"metadata": r}} for r in refs]
    j["visual"].setdefault("objects", {})["dataPoint"] = points
    with open(f, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(j, fh, indent=2, ensure_ascii=False)
    print(os.path.basename(os.path.dirname(f)), vt, colour, refs)
