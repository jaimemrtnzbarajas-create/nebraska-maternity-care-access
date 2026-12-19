"""Extract county tables from the Nebraska DHHS Vital Statistics Reports (PDFs).

Called by src/clean.py. How it works, in plain terms:
1. pdfplumber reads each page's text line by line. We find the pages for a
   table by its title (e.g. "TABLE 13:"), so we don't hard-code page numbers.
2. A data line looks like "Box Butte 110 37 3 2 2 12.2": a county name, then
   numbers. A regular expression splits the name from the numbers.
3. We check the parse: all 93 counties are present exactly once, and the
   county numbers add up to the STATE/TOTAL row the report itself prints. If
   any check fails, the pipeline stops.

Note: these reports print small counts (even 1s and 2s). We keep them here,
in the processed data, so we can pool them. Nothing based on 9 or fewer
births is ever shown in a figure or table (see README).
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pdfplumber

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "ne_vital_stats"
YEARS = range(2012, 2017)

# A county (or STATE/TOTAL) name, then 2+ numbers like 3,222 or 12.2 or 0.0.
LINE = re.compile(r"^([A-Z][A-Za-z .']*?)\s+((?:-?[\d,]+(?:\.\d+)?\s*){2,})$")


def table_lines(pdf_path: Path, title: str) -> list[tuple[str, list[float]]]:
    """Return (name, numbers) for every data line on pages whose text contains `title`."""
    rows = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if title not in text:
                continue
            for line in text.split("\n"):
                m = LINE.match(line.strip())
                if m:
                    nums = [float(x.replace(",", "")) for x in m.group(2).split()]
                    rows.append((m.group(1).strip(), nums))
    return rows


def to_frame(rows, columns, total_label, counties: pd.DataFrame, what: str) -> pd.DataFrame:
    """Turn parsed lines into a county table, attach FIPS codes, and run the checks."""
    rows = [(n, v) for n, v in rows if len(v) == len(columns)]
    df = pd.DataFrame([[n, *v] for n, v in rows], columns=["name", *columns])
    total = df[df["name"] == total_label]
    df = df[df["name"] != total_label]
    df = df.merge(counties, left_on="name", right_on="county_name", how="left")

    unknown = df.loc[df["county_fips"].isna(), "name"].tolist()
    if unknown:
        raise SystemExit(f"CHECK FAILED ({what}): lines not matched to a county: {unknown}")
    if len(df) != 93 or df["county_fips"].duplicated().any():
        raise SystemExit(f"CHECK FAILED ({what}): expected 93 unique counties, got {len(df)}")
    if len(total) != 1:
        raise SystemExit(f"CHECK FAILED ({what}): expected one {total_label} row, got {len(total)}")
    for c in columns:
        if "pct" in c or "rate" in c:
            continue  # percents and rates don't add up; counts do
        if df[c].sum() != total[c].iloc[0]:
            raise SystemExit(f"CHECK FAILED ({what}): {c} counties sum {df[c].sum()} != {total_label} {total[c].iloc[0]}")
    print(f"  ok: {what}: 93 counties, every count column adds up to the {total_label} row")
    return df.drop(columns=["name"])


def prenatal_care(counties: pd.DataFrame) -> pd.DataFrame:
    """Table 13, one year per report, stacked into 2012-2016 and pooled."""
    cols = ["pnc_1st", "pnc_2nd", "pnc_3rd", "pnc_none", "pnc_unknown", "pct_inadequate_kotelchuck"]
    years = []
    for y in YEARS:
        f = RAW / f"Vital_Statistics_Report_{y}.pdf"
        t = to_frame(table_lines(f, "TABLE 13:"), cols, "STATE", counties, f"Table 13, {y}")
        t["year"] = y
        years.append(t)
    return pd.concat(years, ignore_index=True)


def birth_weight_and_preterm(counties: pd.DataFrame) -> pd.DataFrame:
    """Table 15 (birth weight) and Table S6a (preterm), using their 2012-2016 pooled columns."""
    f = RAW / "Vital_Statistics_Report_2016.pdf"
    bw_cols = ["vlbw_2016", "vlbw_rate_2016", "lbw_2016", "lbw_rate_2016",
               "vlbw_2012_16", "vlbw_rate_2012_16", "lbw_2012_16", "lbw_rate_2012_16"]
    bw = to_frame(table_lines(f, "TABLE 15:"), bw_cols, "STATE", counties, "Table 15 (birth weight)")
    pt_cols = ["preterm_2016", "births_2016", "pct_preterm_2016",
               "preterm_2012_16", "births_2012_16", "pct_preterm_2012_16"]
    pt = to_frame(table_lines(f, "TABLE S6a:"), pt_cols, "TOTAL", counties, "Table S6a (preterm)")
    keep_bw = ["county_fips", "vlbw_2012_16", "lbw_2012_16"]
    keep_pt = ["county_fips", "county_name", "births_2012_16", "preterm_2012_16"]
    return pt[keep_pt].merge(bw[keep_bw], on="county_fips", validate="one_to_one")


# Table 4 lines have a place name (towns of 2,500+ marked with "*" in some
# rows) and 7 numbers: occurrence and residence for 3 years, then a birth rate.
T4_LINE = re.compile(r"^(\*?\s*[A-Z][A-Za-z .']*?)\s+((?:[\d,]+(?:\.\d+)?\s*){6,7})$")


def births_by_place(counties: pd.DataFrame) -> pd.DataFrame:
    """Table 4: births *occurring* in each county and town, 2012-2016.

    "Occurrence" counts births that happened in a place, whoever the mother
    was. A town with dozens of births a year almost certainly has a hospital
    delivering babies; that's how we check CMS's obstetric flag.

    The table lists each county, then its towns of 2,500+ people, then
    "Balance of Co." (everything else). pdfplumber drops the indentation, so
    we tell counties from towns by name: a line is a county if its name is
    one of the 93 counties and differs from the county we're already in
    (York County contains the town of York, for example).
    The 2014 report covers 2012-2014 and the 2016 report covers 2014-2016.
    """
    names = set(counties["county_name"])
    frames = []
    for report in (2014, 2016):
        rows, current = [], None
        with pdfplumber.open(RAW / f"Vital_Statistics_Report_{report}.pdf") as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                if "TABLE 4:" not in text:
                    continue
                first_year = int(re.search(r"TABLE 4:.*?(\d{4})-\d{4}", text).group(1))
                for line in text.split("\n"):
                    m = T4_LINE.match(line.strip())
                    if not m:
                        continue
                    raw_name = m.group(1).strip()
                    nums = [float(x.replace(",", "")) for x in m.group(2).split()]
                    name = raw_name.lstrip("* ").strip()
                    if name == "STATE":
                        kind = "state"
                    elif name.startswith("Balance of"):
                        kind = "balance"
                    elif name in names and not raw_name.startswith("*") and name != current:
                        kind, current = "county", name
                    else:
                        kind = "town"
                    for i in range(3):
                        rows.append({"place": name, "kind": kind,
                                     "county_name": current if kind != "state" else None,
                                     "year": first_year + i, "births_occurring": int(nums[2 * i])})
        df = pd.DataFrame(rows)
        frames.append(df if report == 2016 else df[df["year"] < 2014])
    t4 = pd.concat(frames, ignore_index=True)

    for year, g in t4.groupby("year"):
        state = g.loc[g["kind"] == "state", "births_occurring"].iloc[0]
        cty = g[g["kind"] == "county"]
        if len(cty) != 93 or cty["births_occurring"].sum() != state:
            raise SystemExit(f"CHECK FAILED (Table 4, {year}): counties don't add up to the STATE row")
        for county, cg in g[g["kind"] != "state"].groupby("county_name"):
            parts = cg[cg["kind"].isin(["town", "balance"])]
            if len(parts) and parts["births_occurring"].sum() != cg.loc[cg["kind"] == "county", "births_occurring"].iloc[0]:
                raise SystemExit(f"CHECK FAILED (Table 4, {year}): towns in {county} don't add up to the county")
    print("  ok: Table 4, 2012-2016: counties add up to STATE, towns + balance add up to each county")
    return t4.merge(counties, on="county_name", how="left")
