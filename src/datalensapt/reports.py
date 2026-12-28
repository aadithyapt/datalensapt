"""Aggregate-only reports. No source records are written to disk."""
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from .core import (_numeric, correlation_report, data_summary, missing_report,
                   outlier_report)


def _validate(df):
    if df.empty or not df.columns.is_unique or not all(isinstance(c, str) for c in df):
        raise ValueError("Expected a nonempty table with distinct string column names")


def quality_score(df):
    """Equal weight for populated cells and distinct full rows."""
    _validate(df)
    return round(50 * (2 - df.isna().to_numpy().mean() - df.duplicated().mean()), 2)


def cleaning_suggestions(df):
    """Return checks to review without editing data."""
    _validate(df)
    notes = []
    repeats = int(df.duplicated().sum())
    if repeats:
        notes.append(f"Check {repeats} repeated row(s) against the record key before removal.")
    for name, col in df.items():
        nulls = int(col.isna().sum())
        if nulls:
            notes.append(f"{name} has {nulls} missing value(s). Check the source before filling.")
        spaces = sum(isinstance(v, str) and (not v.strip() or v != v.strip()) for v in col)
        if spaces:
            notes.append(f"{name} has {spaces} blank or padded string(s). Review whitespace.")
    for name, col in _numeric(df).items():
        if col.count() < df[name].count():
            notes.append(f"{name} contains infinity. Check divisions and numeric limits.")
    for name, n in outlier_report(df).flagged.items():
        if n:
            notes.append(f"{name} has {n} value(s) outside the IQR fences. Verify units.")
    return notes


def _tables(df):
    _validate(df)
    summary = data_summary(df).join(missing_report(df))
    checks = cleaning_suggestions(df) or ["No issues flagged by these checks."]
    return {"Overview": pd.DataFrame({"value": [len(df), len(df.columns),
            int(df.duplicated().sum()), quality_score(df)]},
            index=["Rows", "Columns", "Repeated rows", "Quality / 100"]),
            "Columns": summary, "Suggestions": pd.DataFrame({"review": checks}),
            "Outliers": outlier_report(df), "Correlations": correlation_report(df)}


def _chart(title, labels, counts):
    peak = max(counts) or 1
    rows = "".join(f'<div class="bar"><span>{escape(str(label))}</span>'
                   f'<meter min="0" max="{peak}" value="{n}"></meter><b>{n}</b></div>'
                   for label, n in zip(labels, counts))
    return f"<details><summary>{escape(title)}</summary>{rows}</details>"


def generate_charts(df):
    """Return HTML with expandable missing counts and numeric histograms."""
    _validate(df)
    charts = [_chart("Missing cells by column", df.columns, df.isna().sum().tolist())]
    for name, col in _numeric(df).items():
        x = col.dropna().to_numpy(dtype=float)
        if not len(x):
            continue
        counts, edges = np.histogram(x, bins=min(8, len(np.unique(x))))
        labels = [f"{a:.4g} to {b:.4g}" for a, b in zip(edges, edges[1:])]
        charts.append(_chart(f"Distribution of {name}", labels, counts))
    return "".join(charts).replace("<details>", "<details open>", 1)


STYLE = """
body{font:16px system-ui;color:#153b40;background:#f1f5f4;margin:auto;
max-width:1080px;padding:4vw}header,section,details{background:white;padding:1.3rem;
border-radius:14px;margin:1rem 0;overflow:auto}header{background:#10383d;color:white}
header strong{color:#a6edcf;font-size:2rem}h1,h2{margin:.3rem 0 1rem}
summary{cursor:pointer;font-weight:bold}table{width:100%;border-collapse:collapse}
td,th{text-align:right;padding:.7rem;border-bottom:1px solid #d7e4df}
th:first-child{text-align:left}thead{background:#e2f2ed}
.bar{display:grid;grid-template-columns:35% 1fr 12%;gap:2%;align-items:center;
overflow-wrap:anywhere;margin:.7rem 0}meter{width:100%;height:24px}
input{padding:.7rem;border:1px solid #52817b;border-radius:8px;max-width:85%}
a{color:#096755;margin-right:1rem}li{margin:.6rem 0}
"""
NOTE = "Score = 50% cell completeness + 50% full-row uniqueness. Accuracy is not measured."


def generate_report(df, path="datalensapt.html"):
    """Write an offline dashboard with column search and expandable charts."""
    tables = _tables(df)
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DataLensAPT | Data quality</title><style>{STYLE}</style>
<header>DataLensAPT / DATA QUALITY<h1>{len(df):,} rows · {len(df.columns)} columns</h1>
<strong>{quality_score(df):g} / 100</strong> · {df.duplicated().sum()} repeated rows after first occurrence
<p>{NOTE}</p></header>
<nav><a href="#Columns">Columns</a><a href="#charts">Charts</a>
<a href="#Outliers">Outliers</a><a href="#Correlations">Correlations</a></nav>
<section><h2>Suggested checks</h2><ul>"""
    page += "".join(f"<li>{escape(s)}</li>" for s in tables["Suggestions"].review)
    page += '</ul></section><label>Find a column <input type="search" id="find"></label>'
    for title in ("Columns", "Outliers", "Correlations"):
        table = tables[title]
        body = table.to_html(escape=True, border=0, na_rep="—", float_format=lambda v: f"{v:.3f}") if len(table.columns) else "No numeric columns."
        page += f'<section id="{title}"><h2>{title}</h2>{body}</section>'
        if title == "Columns":
            page += '<h2 id="charts">Charts</h2>' + generate_charts(df)
    page += """<script>
document.querySelector('#find').addEventListener('input',function(){
 for(const row of document.querySelectorAll('#Columns tbody tr')){
  row.hidden=!row.cells[0].textContent.toLowerCase().includes(this.value.toLowerCase());
 }
});
</script></html>"""
    target = Path(path)
    target.write_text(page, encoding="utf-8")
    return target


def _rows(table):
    for row in table.itertuples(index=True, name=None):
        yield [None if pd.isna(v) else v for v in row]


def export_excel(df, path="datalensapt.xlsx"):
    """Write five formatted sheets, treating user strings as literal text."""
    import xlsxwriter
    tables = _tables(df)
    with xlsxwriter.Workbook(str(path), {"strings_to_formulas": False,
                                        "strings_to_urls": False}) as book:
        top = book.add_format({"bold": True, "bg_color": "#10383D", "font_color": "white"})
        cell = book.add_format({"text_wrap": True, "valign": "vcenter", "num_format": "General"})
        for title, table in tables.items():
            sheet = book.add_worksheet(title)
            sheet.freeze_panes(1, 1)
            sheet.set_column(0, len(table.columns), 22)
            sheet.set_column(0, 0, 30)
            sheet.set_row(0, 26)
            if title == "Suggestions":
                sheet.set_column(1, 1, 80)
            sheet.write_row(0, 0, ["Metric" if title == "Overview" else
                            "Item" if title == "Suggestions" else "Column", *table.columns], top)
            for i, row in enumerate(_rows(table), 1):
                sheet.set_row(i, 42 if title == "Suggestions" else 24)
                sheet.write_row(i, 0, row, cell)
            if title == "Overview":
                sheet.merge_range("A7:D8", NOTE, cell)
            if title == "Columns":
                sheet.autofilter(0, 0, len(table), len(table.columns))
                sheet.conditional_format(1, 5, len(table), 5,
                    {"type": "data_bar", "bar_color": "#64c6ad", "min_type": "num",
                     "max_type": "num", "min_value": 0, "max_value": 100})
    return Path(path)


def export_pdf(df, path="datalensapt.pdf"):
    """Write a paginated summary PDF with column checks and suggestions."""
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, LongTable, Spacer
    from reportlab.lib.colors import HexColor, white
    tables = _tables(df)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), title="DataLensAPT | Quality report",
                            leftMargin=40, rightMargin=40, topMargin=38, bottomMargin=42)
    flow = [Paragraph("DataLensAPT", styles["Title"]),
            Paragraph(f"Quality score {quality_score(df):g} / 100", styles["Heading2"]),
            Paragraph(NOTE, styles["BodyText"])]
    for title in ("Overview", "Columns", "Suggestions", "Outliers"):
        table = tables[title]
        flow.append(Paragraph(title, styles["Heading2"]))
        if title == "Suggestions":
            flow.extend(Paragraph(escape(s), styles["BodyText"]) for s in table.review)
            continue
        if table.empty:
            flow.append(Paragraph("No numeric columns.", styles["BodyText"]))
            continue
        rows = [["Metric" if title == "Overview" else "Column", *table.columns]]
        for row in _rows(table):
            vals = ["-" if v is None else f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float)
                    else str(v) for v in row]
            rows.append([Paragraph(escape(v), styles["BodyText"]) for v in vals])
        flow.append(LongTable(rows, repeatRows=1, colWidths=[145]+[360/len(table.columns)]*len(table.columns),
                    style=[("BACKGROUND",(0,0),(-1,0),HexColor("#10383D")),
                           ("TEXTCOLOR",(0,0),(-1,0),white),
                           ("ROWBACKGROUNDS",(0,1),(-1,-1),[white,HexColor("#E2F2ED")]),
                           ("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
        flow.append(Spacer(1, 8))
    doc.build(flow)
    return Path(path)
