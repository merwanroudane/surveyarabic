# -*- coding: utf-8 -*-
"""
Validity analysis: internal consistency (item-dimension correlations),
KMO & Bartlett, exploratory factor analysis, Fornell-Larcker and HTMT.
"""

import numpy as np
import pandas as pd

from .reliability import composite_reliability_ave


def item_dimension_correlations(num_df, dimensions):
    """Pearson r of each item with its own dimension mean (internal validity)."""
    from scipy import stats
    rows = []
    for dim, items in dimensions.items():
        dim_score = num_df[items].mean(axis=1)
        for col in items:
            mask = num_df[col].notna() & dim_score.notna()
            if mask.sum() > 3:
                r, p = stats.pearsonr(num_df.loc[mask, col], dim_score[mask])
            else:
                r, p = float("nan"), float("nan")
            rows.append({
                "المحور": dim, "الفقرة": col,
                "معامل الارتباط بالمحور": round(r, 3),
                "القيمة الاحتمالية p": round(p, 4),
                "الدلالة": "دالة" if (pd.notna(p) and p < 0.05) else "غير دالة",
            })
    return pd.DataFrame(rows)


def kmo_bartlett(num_df, items):
    """KMO measure and Bartlett's sphericity test as an Arabic table."""
    from factor_analyzer.factor_analyzer import (calculate_bartlett_sphericity,
                                                 calculate_kmo)
    d = num_df[items].dropna()
    chi2, p = calculate_bartlett_sphericity(d.to_numpy())
    _, kmo_model = calculate_kmo(d.to_numpy())
    kmo_msg = ("ممتازة" if kmo_model >= 0.9 else "جيدة جداً" if kmo_model >= 0.8
               else "جيدة" if kmo_model >= 0.7 else "متوسطة" if kmo_model >= 0.6
               else "غير كافية")
    table = pd.DataFrame([
        ("اختبار KMO لكفاية العينة", round(float(kmo_model), 3), f"كفاية العينة {kmo_msg}"),
        ("اختبار بارتليت Chi-square", round(float(chi2), 3), ""),
        ("القيمة الاحتمالية p لاختبار بارتليت", round(float(p), 4),
         "مصفوفة الارتباط مناسبة للتحليل العاملي" if p < 0.05 else "غير مناسبة للتحليل العاملي"),
    ], columns=["الاختبار", "القيمة", "التفسير"])
    return table, float(kmo_model), float(p)


def efa(num_df, items, n_factors=None, rotation="varimax"):
    """Exploratory factor analysis -> (loadings table, variance table, scree eigenvalues)."""
    from ._compat import patch_factor_analyzer
    patch_factor_analyzer()
    from factor_analyzer import FactorAnalyzer
    d = num_df[items].dropna()

    probe = FactorAnalyzer(n_factors=min(len(items), max(2, len(items) // 2)),
                           rotation=None)
    probe.fit(d.to_numpy())
    eigenvalues, _ = probe.get_eigenvalues()
    if n_factors is None:
        n_factors = max(1, int((eigenvalues > 1).sum()))  # Kaiser criterion

    fa = FactorAnalyzer(n_factors=n_factors, rotation=rotation if n_factors > 1 else None)
    fa.fit(d.to_numpy())

    load = pd.DataFrame(fa.loadings_, index=items,
                        columns=[f"العامل {i+1}" for i in range(n_factors)]).round(3)
    load.insert(0, "الفقرة", items)
    load = load.reset_index(drop=True)
    load["الشيوع (Communality)"] = np.round(fa.get_communalities(), 3)

    var = pd.DataFrame(fa.get_factor_variance(),
                       index=["الجذر الكامن", "نسبة التباين المفسر", "التباين التراكمي"],
                       columns=[f"العامل {i+1}" for i in range(n_factors)]).round(3)
    var = var.reset_index().rename(columns={"index": "المؤشر"})
    return load, var, list(np.round(eigenvalues, 3))


def fornell_larcker(num_df, dimensions):
    """Fornell-Larcker matrix: sqrt(AVE) on diagonal vs dimension correlations."""
    dims = list(dimensions)
    scores = pd.DataFrame({d: num_df[items].mean(axis=1) for d, items in dimensions.items()})
    corr = scores.corr()
    mat = corr.copy()
    for d in dims:
        _, ave = composite_reliability_ave(num_df[dimensions[d]])
        mat.loc[d, d] = np.sqrt(ave) if pd.notna(ave) else np.nan
    # upper triangle blanked for the classic presentation
    out = mat.round(3).astype(object)
    for i, a in enumerate(dims):
        for j in range(i + 1, len(dims)):
            out.loc[a, dims[j]] = ""
    out.insert(0, "المحور", dims)
    return out.reset_index(drop=True)


def htmt_matrix(num_df, dimensions):
    """Heterotrait-monotrait ratio (HTMT) between every pair of dimensions."""
    dims = list(dimensions)
    corr = num_df[[it for items in dimensions.values() for it in items]].corr().abs()

    def mean_within(items):
        if len(items) < 2:
            return np.nan
        block = corr.loc[items, items].to_numpy()
        iu = np.triu_indices(len(items), k=1)
        return block[iu].mean()

    out = pd.DataFrame(index=dims, columns=dims, dtype=object)
    for i, a in enumerate(dims):
        for j, b in enumerate(dims):
            if i == j:
                out.loc[a, b] = "—"
            elif i > j:
                hetero = corr.loc[dimensions[a], dimensions[b]].to_numpy().mean()
                mono = np.sqrt(mean_within(dimensions[a]) * mean_within(dimensions[b]))
                out.loc[a, b] = round(hetero / mono, 3) if mono and not np.isnan(mono) else np.nan
            else:
                out.loc[a, b] = ""
    out.insert(0, "المحور", dims)
    return out.reset_index(drop=True)
