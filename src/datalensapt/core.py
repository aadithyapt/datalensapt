"""Small, inspectable checks for pandas tables."""

import numpy as np
import pandas as pd

__all__ = ["data_summary", "missing_report", "duplicate_report", "outlier_report",
           "correlation_report", "churn_analysis"]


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


