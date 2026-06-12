# -*- coding: utf-8 -*-
"""
Inferential tests with automatic parametric / non-parametric selection,
effect sizes, correlation matrices and regression -- Arabic output tables.
"""

import numpy as np
import pandas as pd
from scipy import stats


def _normal(groups, alpha=0.05):
    """True when every group passes Shapiro-Wilk (n capped at 500)."""
    for g in groups:
        g = np.asarray(g, dtype=float)
        g = g[~np.isnan(g)]
        if len(g) < 3:
            return False
        sample = g if len(g) <= 500 else np.random.default_rng(0).choice(g, 500, replace=False)
        if stats.shapiro(sample).pvalue < alpha:
            return False
    return True


def _sig_text(p):
    if pd.isna(p):
        return "تعذر الحساب"
    return "دالة إحصائياً" if p < 0.05 else "غير دالة إحصائياً"


def compare_groups(num_df, group_series, targets, force=None):
    """Compare ``targets`` (dimension scores / items) across the levels of
    ``group_series``.

    Two levels  -> independent t-test or Mann-Whitney U.
    Three plus  -> one-way ANOVA or Kruskal-Wallis.
    ``force``   -> "parametric" / "nonparametric" to override the
                   Shapiro-based automatic choice.
    Returns an Arabic results table with effect sizes.
    """
    rows = []
    levels = [lv for lv in group_series.dropna().unique()]
    k = len(levels)
    if k < 2:
        return pd.DataFrame()

    for col in targets.columns:
        groups = [targets.loc[group_series == lv, col].dropna().to_numpy() for lv in levels]
        groups = [g for g in groups if len(g) >= 2]
        if len(groups) < 2:
            continue
        parametric = (force == "parametric") if force else _normal(groups)

        if k == 2 and len(groups) == 2:
            g1, g2 = groups
            if parametric:
                t, p = stats.ttest_ind(g1, g2, equal_var=False)
                sp = np.sqrt(((len(g1) - 1) * g1.var(ddof=1) + (len(g2) - 1) * g2.var(ddof=1))
                             / (len(g1) + len(g2) - 2))
                eff, eff_name = (g1.mean() - g2.mean()) / sp if sp else np.nan, "Cohen's d"
                test_name, stat = "اختبار t لعينتين مستقلتين", t
            else:
                u, p = stats.mannwhitneyu(g1, g2, alternative="two-sided")
                eff, eff_name = 1 - 2 * u / (len(g1) * len(g2)), "Rank-biserial r"
                test_name, stat = "اختبار مان-ويتني U", u
        else:
            if parametric:
                f, p = stats.f_oneway(*groups)
                all_v = np.concatenate(groups)
                ss_b = sum(len(g) * (g.mean() - all_v.mean()) ** 2 for g in groups)
                ss_t = ((all_v - all_v.mean()) ** 2).sum()
                eff, eff_name = (ss_b / ss_t if ss_t else np.nan), "Eta squared"
                test_name, stat = "تحليل التباين الأحادي ANOVA", f
            else:
                h, p = stats.kruskal(*groups)
                n = sum(len(g) for g in groups)
                eff, eff_name = (h - len(groups) + 1) / (n - len(groups)), "Epsilon squared"
                test_name, stat = "اختبار كروسكال-واليس", h

        means = " / ".join(f"{lv}: {targets.loc[group_series == lv, col].mean():.2f}"
                           for lv in levels)
        rows.append({
            "المتغير التابع": col, "الاختبار": test_name,
            "قيمة الإحصائي": round(float(stat), 3),
            "القيمة الاحتمالية p": round(float(p), 4),
            "حجم الأثر": f"{eff_name} = {eff:.3f}" if pd.notna(eff) else "",
            "متوسطات المجموعات": means,
            "النتيجة": _sig_text(p),
        })
    return pd.DataFrame(rows)


def chi_square_table(df, var1, var2):
    """Chi-square test of independence + Cramer's V for two nominal variables."""
    ct = pd.crosstab(df[var1], df[var2])
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    n = ct.to_numpy().sum()
    v = np.sqrt(chi2 / (n * (min(ct.shape) - 1))) if min(ct.shape) > 1 else np.nan
    res = pd.DataFrame([{
        "المتغير الأول": var1, "المتغير الثاني": var2,
        "قيمة كاي تربيع": round(float(chi2), 3), "درجات الحرية": int(dof),
        "القيمة الاحتمالية p": round(float(p), 4),
        "معامل كرامير V": round(float(v), 3) if pd.notna(v) else "",
        "النتيجة": _sig_text(p),
    }])
    return res, ct


def correlation_matrix(scores_df, method="pearson"):
    """Correlation matrix (pearson/spearman/kendall) + p-value matrix."""
    cols = scores_df.columns
    r_mat = scores_df.corr(method=method).round(3)
    p_mat = pd.DataFrame(np.ones((len(cols), len(cols))), index=cols, columns=cols)
    func = {"pearson": stats.pearsonr, "spearman": stats.spearmanr,
            "kendall": stats.kendalltau}[method]
    for i, a in enumerate(cols):
        for j, b in enumerate(cols):
            if i < j:
                mask = scores_df[a].notna() & scores_df[b].notna()
                if mask.sum() > 3:
                    _, p = func(scores_df.loc[mask, a], scores_df.loc[mask, b])
                    p_mat.loc[a, b] = p_mat.loc[b, a] = round(float(p), 4)
    return r_mat, p_mat


def linear_regression(scores_df, dependent, predictors):
    """OLS regression of ``dependent`` on ``predictors`` -> (coef table, model summary table)."""
    import statsmodels.api as sm
    d = scores_df[[dependent] + predictors].dropna()
    X = sm.add_constant(d[predictors])
    model = sm.OLS(d[dependent], X).fit()

    coef = pd.DataFrame({
        "المتغير": ["الثابت"] + predictors,
        "المعامل B": np.round(model.params.to_numpy(), 3),
        "الخطأ المعياري": np.round(model.bse.to_numpy(), 3),
        "قيمة t": np.round(model.tvalues.to_numpy(), 3),
        "القيمة الاحتمالية p": np.round(model.pvalues.to_numpy(), 4),
    })
    coef["النتيجة"] = coef["القيمة الاحتمالية p"].map(_sig_text)

    summary = pd.DataFrame([
        ("المتغير التابع", dependent),
        ("حجم العينة", int(model.nobs)),
        ("معامل التحديد R²", round(model.rsquared, 3)),
        ("R² المعدل", round(model.rsquared_adj, 3)),
        ("إحصائي F", round(float(model.fvalue), 3)),
        ("القيمة الاحتمالية للنموذج", round(float(model.f_pvalue), 4)),
    ], columns=["المؤشر", "القيمة"])
    return coef, summary
