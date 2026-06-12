# -*- coding: utf-8 -*-
"""Descriptive statistics with Arabic-labelled output tables."""

import pandas as pd

from .likert import agreement_level


def sample_overview(df):
    """Participants / variables / missing-value overview table."""
    n_missing = int(df.isna().sum().sum())
    total_cells = int(df.size)
    rows = [
        ("عدد المشاركين", len(df)),
        ("عدد المتغيرات", df.shape[1]),
        ("عدد القيم المفقودة", n_missing),
        ("نسبة القيم المفقودة %", round(100 * n_missing / total_cells, 2) if total_cells else 0),
        ("عدد الصفوف المكتملة", int(df.dropna().shape[0])),
    ]
    return pd.DataFrame(rows, columns=["المؤشر", "القيمة"])


def frequency_table(series, label=None):
    """Frequencies + percentages for one categorical variable."""
    counts = series.value_counts(dropna=False)
    total = counts.sum()
    out = pd.DataFrame({
        "الفئة": [("قيمة مفقودة" if pd.isna(idx) else idx) for idx in counts.index],
        "التكرار": counts.to_numpy(),
        "النسبة المئوية %": (100 * counts / total).round(2).to_numpy(),
    })
    if label:
        out.insert(0, "المتغير", [label] + [""] * (len(out) - 1))
    return out


def demographics_tables(df, demo_cols):
    """One frequency table per demographic variable -> dict of DataFrames."""
    return {col: frequency_table(df[col], label=col)
            for col in demo_cols if col in df.columns}


def item_statistics(num_df, items, item_labels=None, scale_min=1, scale_max=5):
    """Per-item table: mean, SD, median, mode, min, max, rank and level."""
    rows = []
    for col in items:
        s = num_df[col].dropna()
        mode = s.mode()
        rows.append({
            "الفقرة": col,
            "نص الفقرة": (item_labels or {}).get(col, col),
            "العدد": int(s.count()),
            "المتوسط الحسابي": round(s.mean(), 3) if len(s) else float("nan"),
            "الانحراف المعياري": round(s.std(ddof=1), 3) if len(s) > 1 else float("nan"),
            "الوسيط": round(s.median(), 2) if len(s) else float("nan"),
            "المنوال": mode.iloc[0] if len(mode) else float("nan"),
            "أقل قيمة": s.min() if len(s) else float("nan"),
            "أكبر قيمة": s.max() if len(s) else float("nan"),
        })
    table = pd.DataFrame(rows)
    table["الترتيب"] = table["المتوسط الحسابي"].rank(ascending=False, method="min").astype("Int64")
    table["مستوى الموافقة"] = table["المتوسط الحسابي"].map(
        lambda m: agreement_level(m, scale_min, scale_max))
    return table


def dimension_statistics(num_df, dimensions, scale_min=1, scale_max=5):
    """Per-dimension table: mean of item means, SD, rank, level."""
    rows = []
    for dim, items in dimensions.items():
        sub = num_df[items]
        person_means = sub.mean(axis=1)
        rows.append({
            "المحور": dim,
            "عدد الفقرات": len(items),
            "المتوسط الحسابي": round(person_means.mean(), 3),
            "الانحراف المعياري": round(person_means.std(ddof=1), 3),
            "أقل قيمة": round(person_means.min(), 2),
            "أكبر قيمة": round(person_means.max(), 2),
        })
    table = pd.DataFrame(rows)
    table["الترتيب"] = table["المتوسط الحسابي"].rank(ascending=False, method="min").astype("Int64")
    table["المستوى"] = table["المتوسط الحسابي"].map(
        lambda m: agreement_level(m, scale_min, scale_max))
    return table


def dimension_scores(num_df, dimensions):
    """Respondent-level mean score per dimension (DataFrame n x dims)."""
    return pd.DataFrame({dim: num_df[items].mean(axis=1)
                         for dim, items in dimensions.items()})


def likert_percentages(num_df, items, scale_labels):
    """Percentage of each response category per item (for stacked charts)."""
    cats = sorted(scale_labels)
    rows = {}
    for col in items:
        counts = num_df[col].value_counts(normalize=True)
        rows[col] = [round(100 * counts.get(c, 0.0), 2) for c in cats]
    return pd.DataFrame(rows, index=[scale_labels[c] for c in cats]).T
