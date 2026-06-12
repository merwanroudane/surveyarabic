# -*- coding: utf-8 -*-
"""
Response-quality screening: straightlining, low variance, missingness,
multivariate outliers (Mahalanobis), weak / duplicated open answers.

No respondent is ever dropped automatically -- a review table is produced
for the researcher, as required methodologically.
"""

import numpy as np
import pandas as pd
from scipy import stats

from .textutils import WEAK_ANSWERS, normalize_ar


def straightlining(num_df, items, threshold=0.9):
    """Share of identical answers per respondent across Likert items."""
    sub = num_df[items]
    def frac_same(row):
        vals = row.dropna()
        if len(vals) < 3:
            return np.nan
        return vals.value_counts().iloc[0] / len(vals)
    frac = sub.apply(frac_same, axis=1)
    return pd.DataFrame({
        "نسبة الإجابات المتطابقة": frac.round(3),
        "نمط ثابت (Straightlining)": frac >= threshold,
    })


def low_variance(num_df, items, sd_threshold=0.5):
    """Respondents whose answers barely vary (SD below threshold)."""
    sd = num_df[items].std(axis=1, ddof=0)
    return pd.DataFrame({
        "الانحراف المعياري للإجابات": sd.round(3),
        "تباين منخفض": sd < sd_threshold,
    })


def missing_per_respondent(df, threshold=0.2):
    """Share of missing answers per respondent."""
    frac = df.isna().mean(axis=1)
    return pd.DataFrame({
        "نسبة القيم المفقودة": frac.round(3),
        "نقص مرتفع في الإجابات": frac > threshold,
    })


def mahalanobis_outliers(num_df, items, alpha=0.001):
    """Multivariate outliers via Mahalanobis distance vs chi-square cutoff."""
    sub = num_df[items].dropna()
    flags = pd.Series(False, index=num_df.index)
    dist = pd.Series(np.nan, index=num_df.index)
    if len(sub) > len(items) + 2:
        x = sub.to_numpy(dtype=float)
        diff = x - x.mean(axis=0)
        cov_inv = np.linalg.pinv(np.cov(x, rowvar=False))
        d2 = np.einsum("ij,jk,ik->i", diff, cov_inv, diff)
        cutoff = stats.chi2.ppf(1 - alpha, df=len(items))
        dist.loc[sub.index] = np.round(d2, 3)
        flags.loc[sub.index] = d2 > cutoff
    return pd.DataFrame({"مسافة ماهالانوبس²": dist, "قيمة شاذة متعددة المتغيرات": flags})


def weak_text_answers(df, text_cols, min_tokens=3):
    """Flag empty/boilerplate open answers and exact duplicates."""
    out = {}
    for col in text_cols:
        s = df[col]
        norm = s.map(lambda v: normalize_ar(v) if isinstance(v, str) else "")
        weak = norm.map(lambda t: t in WEAK_ANSWERS or 0 < len(t.split()) < min_tokens)
        dup = norm.duplicated(keep=False) & (norm != "")
        out[col] = pd.DataFrame({
            f"إجابة ضعيفة ({col})": weak,
            f"إجابة مكررة ({col})": dup,
        })
    return out


def quality_report(df, num_df, items, text_cols=None):
    """Combined per-respondent quality table + Arabic summary table."""
    parts = [
        straightlining(num_df, items),
        low_variance(num_df, items),
        missing_per_respondent(df),
        mahalanobis_outliers(num_df, items),
    ]
    if text_cols:
        parts.extend(weak_text_answers(df, text_cols).values())
    detail = pd.concat(parts, axis=1)
    detail.insert(0, "المشارك", np.arange(1, len(detail) + 1))

    flag_cols = [c for c in detail.columns if detail[c].dtype == bool]
    detail["عدد المؤشرات السلبية"] = detail[flag_cols].sum(axis=1)

    summary = pd.DataFrame(
        [(c, int(detail[c].sum()), round(100 * detail[c].mean(), 1)) for c in flag_cols],
        columns=["المؤشر", "عدد الحالات", "النسبة %"])
    summary.loc[len(summary)] = ["مشاركون لديهم مؤشران فأكثر",
                                 int((detail["عدد المؤشرات السلبية"] >= 2).sum()),
                                 round(100 * (detail["عدد المؤشرات السلبية"] >= 2).mean(), 1)]
    return detail, summary
