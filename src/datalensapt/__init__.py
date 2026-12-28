"""Small, inspectable checks for pandas tables."""
from pathlib import Path

import numpy as np
import pandas as pd

__all__ = ["data_summary", "missing_report", "duplicate_report", "outlier_report",
           "correlation_report", "churn_analysis", "generate_report"]


def data_summary(df):
    """Column types and non-null counts, including distinct values."""
    return pd.DataFrame({"dtype": df.dtypes.astype(str), "present": df.count(),
                         "distinct": df.nunique()})


def missing_report(df):
    """Return null counts and percentages. Empty tables have undefined percentages."""
    return pd.DataFrame({"missing": df.isna().sum(), "percent": df.isna().mean() * 100})


def duplicate_report(df, subset=None):
    """Show every row in each repeated group, including the first occurrence."""
    return df.loc[df.duplicated(subset=subset, keep=False)].copy()


def _numeric(df):
    return df.select_dtypes(include="number").replace([np.inf, -np.inf], np.nan)


def outlier_report(df):
    """Return Tukey fences and counts for finite numeric values."""
    x = _numeric(df)
    low, high = x.quantile(.25), x.quantile(.75)
    margin = 1.5 * (high - low)
    lower, upper = low - margin, high + margin
    return pd.DataFrame({"lower": lower, "upper": upper,
                         "flagged": (x.lt(lower) | x.gt(upper)).sum()})


def correlation_report(df):
    """Pairwise Pearson correlations using finite observations."""
    return _numeric(df).corr()


def churn_analysis(df, group, event, customer):
    """Count binary events once per customer. Return rates as fractions."""
    fields = [group, event, customer]
    if len(set(fields)) != 3 or not df.columns.is_unique:
        raise ValueError("Select three distinct fields with unique column names")
    x = df[fields].copy()
    if x.empty or x.isna().any().any():
        raise ValueError("Provide complete customer, group and event observations")
    for col in (customer, group):
        x[col] = x[col].astype(str).str.strip()
        if x[col].eq("").any():
            raise ValueError(f"Blank value in {col}")
    if x[customer].duplicated().any():
        raise ValueError("Repeated customer ID")
    if not x[event].isin([0, 1]).all():
        raise ValueError("Events must be numeric 0 or 1")
    x[event] = x[event].astype(int)
    return x.groupby(group)[event].agg(customers="size", events="sum", rate="mean")


def generate_report(df, path="datalensapt.html"):
    """Write a local aggregate HTML report without sample rows."""
    sections = [("Columns", data_summary(df)), ("Missing values (%)", missing_report(df)),
                ("Outliers · 1.5 × IQR", outlier_report(df)),
                ("Pearson correlation", correlation_report(df))]
    html = """<!doctype html><meta charset="utf-8"><title>DataLensAPT profile</title>
<style>body{font:16px system-ui;color:#163341;background:#f4f8f8;margin:5% auto;
max-width:1040px;padding:1rem}h2{margin-top:2em;color:#09675e}
section{overflow:auto}table{width:100%;border-collapse:collapse;background:white}
th,td{text-align:right;padding:.7rem;border-bottom:1px solid #dde7e9}
th:first-child{text-align:left}thead{background:#163341;color:white}</style>"""
    html += f"<h1>DataLensAPT</h1><p>{len(df):,} rows · {len(df.columns)} columns · "
    html += f"{df.duplicated().sum():,} repeated rows after first occurrence</p>"
    for title, table in sections:
        body = table.to_html(escape=True, border=0, float_format=lambda v: f"{v:.3f}",
                             na_rep="—") if len(table.columns) else "No numeric columns."
        html += f"<h2>{title}</h2><section>{body}</section>"
    target = Path(path)
    target.write_text(html, encoding="utf-8")
    return target
