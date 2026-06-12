# -*- coding: utf-8 -*-
"""
Reliability analysis: Cronbach's alpha, item-total statistics,
alpha-if-item-deleted, McDonald's omega, composite reliability and AVE.
"""

import numpy as np
import pandas as pd


def cronbach_alpha(items_df):
    """Cronbach's alpha for a set of item columns (listwise deletion)."""
    d = items_df.dropna()
    k = d.shape[1]
    if k < 2 or len(d) < 3:
        return float("nan")
    item_vars = d.var(axis=0, ddof=1)
    total_var = d.sum(axis=1).var(ddof=1)
    if total_var == 0:
        return float("nan")
    return float((k / (k - 1)) * (1 - item_vars.sum() / total_var))


def alpha_interpretation(alpha):
    """Arabic interpretation of an alpha/omega coefficient."""
    if pd.isna(alpha):
        return "تعذر الحساب"
    if alpha >= 0.90:
        return "ثبات عالٍ جداً (قد يشير إلى تشابه زائد بين الفقرات)"
    if alpha >= 0.80:
        return "ثبات جيد"
    if alpha >= 0.70:
        return "ثبات مقبول"
    if alpha >= 0.60:
        return "ثبات ضعيف نسبياً"
    return "ثبات غير مقبول"


def item_total_statistics(items_df):
    """Corrected item-total correlation and alpha-if-item-deleted table."""
    d = items_df.dropna()
    rows = []
    for col in d.columns:
        rest = d.drop(columns=[col]).sum(axis=1)
        r = d[col].corr(rest)
        a_del = cronbach_alpha(d.drop(columns=[col]))
        rows.append({
            "الفقرة": col,
            "معامل ارتباط الفقرة بالمجموع المصحح": round(r, 3) if pd.notna(r) else r,
            "ألفا عند حذف الفقرة": round(a_del, 3) if pd.notna(a_del) else a_del,
        })
    return pd.DataFrame(rows)


def _single_factor_loadings(items_df):
    """Standardized loadings + uniquenesses from a 1-factor model."""
    d = items_df.dropna()
    z = (d - d.mean()) / d.std(ddof=1)
    try:
        from ._compat import patch_factor_analyzer
        patch_factor_analyzer()
        from factor_analyzer import FactorAnalyzer
        fa = FactorAnalyzer(n_factors=1, rotation=None, method="minres")
        fa.fit(z.to_numpy())
        loadings = fa.loadings_.ravel()
    except Exception:
        # fallback: first principal component loadings
        corr = np.corrcoef(z.to_numpy(), rowvar=False)
        vals, vecs = np.linalg.eigh(corr)
        loadings = vecs[:, -1] * np.sqrt(vals[-1])
    loadings = np.abs(loadings)
    uniq = np.clip(1 - loadings ** 2, 1e-6, None)
    return loadings, uniq


def mcdonald_omega(items_df):
    """McDonald's omega total from a single-factor solution."""
    if items_df.dropna().shape[0] < 5 or items_df.shape[1] < 3:
        return float("nan")
    try:
        lam, theta = _single_factor_loadings(items_df)
    except Exception:
        return float("nan")
    s = lam.sum() ** 2
    return float(s / (s + theta.sum()))


def composite_reliability_ave(items_df):
    """Composite reliability (CR) and average variance extracted (AVE)."""
    if items_df.dropna().shape[0] < 5 or items_df.shape[1] < 2:
        return float("nan"), float("nan")
    try:
        lam, theta = _single_factor_loadings(items_df)
    except Exception:
        return float("nan"), float("nan")
    cr = lam.sum() ** 2 / (lam.sum() ** 2 + theta.sum())
    ave = (lam ** 2).mean()
    return float(cr), float(ave)


def reliability_table(num_df, dimensions):
    """Summary table: alpha, omega, CR, AVE per dimension + overall alpha."""
    rows = []
    all_items = [it for items in dimensions.values() for it in items]
    for dim, items in dimensions.items():
        sub = num_df[items]
        a = cronbach_alpha(sub)
        w = mcdonald_omega(sub)
        cr, ave = composite_reliability_ave(sub)
        rows.append({
            "المحور": dim, "عدد الفقرات": len(items),
            "معامل كرونباخ ألفا": round(a, 3) if pd.notna(a) else a,
            "معامل أوميغا (ماكدونالد)": round(w, 3) if pd.notna(w) else w,
            "الثبات المركب CR": round(cr, 3) if pd.notna(cr) else cr,
            "متوسط التباين المستخرج AVE": round(ave, 3) if pd.notna(ave) else ave,
            "التفسير": alpha_interpretation(a),
        })
    a_all = cronbach_alpha(num_df[all_items])
    w_all = mcdonald_omega(num_df[all_items])
    rows.append({
        "المحور": "الاستبيان ككل", "عدد الفقرات": len(all_items),
        "معامل كرونباخ ألفا": round(a_all, 3) if pd.notna(a_all) else a_all,
        "معامل أوميغا (ماكدونالد)": round(w_all, 3) if pd.notna(w_all) else w_all,
        "الثبات المركب CR": float("nan"),
        "متوسط التباين المستخرج AVE": float("nan"),
        "التفسير": alpha_interpretation(a_all),
    })
    return pd.DataFrame(rows)
