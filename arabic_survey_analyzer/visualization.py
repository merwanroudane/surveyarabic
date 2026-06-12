# -*- coding: utf-8 -*-
"""
Publication-quality charts with full Arabic text support (reshaping + bidi)
and MATLAB Parula as the default palette.  Every function saves a PNG and
returns the path.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .colors import bluered_colors, get_cmap, parula_colors
from .textutils import ar

plt.rcParams.update({
    "font.family": ["Tahoma", "Arial", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
})

_NAVY = "#1F3864"


def _save(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{name}.png")
    fig.savefig(path)
    plt.close(fig)
    return path


def _style_title(axis, title):
    axis.set_title(ar(title), fontsize=13, fontweight="bold", color=_NAVY, pad=12)


# ------------------------------------------------------------ Likert chart --
def likert_diverging_chart(pct_df, out_dir, name="likert_items",
                           title="توزيع الإجابات على فقرات الاستبيان"):
    """Diverging stacked bar chart (Heiberger-Robbins style) for Likert items.

    ``pct_df``: rows = items, columns = ordered response categories (% each).
    Negative categories run left of zero, positive right, neutral centred.
    """
    cats = list(pct_df.columns)
    k = len(cats)
    neg_idx = list(range(k // 2))
    has_neutral = k % 2 == 1
    pos_idx = list(range(k // 2 + (1 if has_neutral else 0), k))

    # red shades for disagreement, grey neutral, teal-green for agreement
    negs = ["#B2182B", "#EF8A62", "#FDDBC7"][3 - len(neg_idx):]
    poss = ["#D1E5F0", "#67A9CF", "#2166AC"][:len(pos_idx)]
    colors = negs + (["#BDBDBD"] if has_neutral else []) + poss

    items = list(pct_df.index)
    y = np.arange(len(items))[::-1]
    fig, axis = plt.subplots(figsize=(9.5, max(3.2, 0.5 * len(items) + 1.6)))

    lefts = -(pct_df.iloc[:, neg_idx].sum(axis=1)
              + (pct_df.iloc[:, k // 2] / 2 if has_neutral else 0)).to_numpy()
    for j, cat in enumerate(cats):
        widths = pct_df[cat].to_numpy()
        axis.barh(y, widths, left=lefts, height=0.62, color=colors[j],
                  edgecolor="white", linewidth=0.6, label=ar(cat))
        for yi, (w, l) in enumerate(zip(widths, lefts)):
            if w >= 7:
                axis.text(l + w / 2, y[yi], f"{w:.0f}%", ha="center", va="center",
                          fontsize=8, color="black")
        lefts = lefts + widths

    axis.axvline(0, color=_NAVY, linewidth=1)
    axis.set_yticks(y)
    axis.set_yticklabels([ar(i) for i in items], fontsize=10)
    axis.set_xlabel(ar("النسبة المئوية للإجابات %"), fontsize=10)
    axis.xaxis.set_major_formatter(lambda v, _: f"{abs(v):.0f}")
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13),
                ncol=min(k, 5), fontsize=8, frameon=False)
    _style_title(axis, title)
    return _save(fig, out_dir, name)


# -------------------------------------------------------- means bar charts --
def item_means_chart(item_table, out_dir, name="item_means",
                     title="المتوسطات الحسابية لفقرات الاستبيان", scale_max=5):
    items = item_table["الفقرة"].tolist()
    means = item_table["المتوسط الحسابي"].to_numpy()
    sds = item_table["الانحراف المعياري"].to_numpy()
    colors = parula_colors(len(items))

    fig, axis = plt.subplots(figsize=(9, max(3.2, 0.42 * len(items) + 1.5)))
    y = np.arange(len(items))[::-1]
    axis.barh(y, means, xerr=sds, color=colors, edgecolor="white",
              error_kw={"ecolor": "#555555", "capsize": 3, "elinewidth": 1})
    for yi, m in zip(y, means):
        axis.text(m + 0.06, yi, f"{m:.2f}", va="center", fontsize=9, color=_NAVY)
    axis.set_yticks(y)
    axis.set_yticklabels([ar(i) for i in items], fontsize=10)
    axis.set_xlim(0, scale_max + 0.6)
    axis.set_xlabel(ar("المتوسط الحسابي"), fontsize=10)
    _style_title(axis, title)
    return _save(fig, out_dir, name)


def dimension_means_chart(dim_table, out_dir, name="dimension_means",
                          title="مقارنة متوسطات محاور الاستبيان", scale_max=5):
    dims = dim_table["المحور"].tolist()
    means = dim_table["المتوسط الحسابي"].to_numpy()
    sds = dim_table["الانحراف المعياري"].to_numpy()
    colors = parula_colors(max(len(dims), 3))

    fig, axis = plt.subplots(figsize=(max(6.5, 1.5 * len(dims) + 2), 4.6))
    x = np.arange(len(dims))
    axis.bar(x, means, yerr=sds, color=colors[:len(dims)], width=0.55,
             edgecolor="white", error_kw={"ecolor": "#555555", "capsize": 4})
    for xi, m in zip(x, means):
        axis.text(xi, m + 0.12, f"{m:.2f}", ha="center", fontsize=10,
                  fontweight="bold", color=_NAVY)
    axis.set_xticks(x)
    axis.set_xticklabels([ar(d) for d in dims], fontsize=10)
    axis.set_ylim(0, scale_max + 0.5)
    axis.set_ylabel(ar("المتوسط الحسابي"), fontsize=10)
    _style_title(axis, title)
    return _save(fig, out_dir, name)


# ------------------------------------------------------------------- radar --
def dimensions_radar_chart(dim_table, out_dir, name="dimensions_radar",
                           title="الملف الإشعاعي لمحاور الاستبيان", scale_max=5):
    dims = dim_table["المحور"].tolist()
    means = dim_table["المتوسط الحسابي"].tolist()
    if len(dims) < 3:
        return None
    angles = np.linspace(0, 2 * np.pi, len(dims), endpoint=False).tolist()
    means_c = means + means[:1]
    angles_c = angles + angles[:1]

    fig, axis = plt.subplots(figsize=(6.4, 6.4), subplot_kw={"polar": True})
    main = parula_colors(8)[2]
    axis.plot(angles_c, means_c, color=main, linewidth=2)
    axis.fill(angles_c, means_c, color=main, alpha=0.25)
    axis.set_xticks(angles)
    axis.set_xticklabels([ar(d) for d in dims], fontsize=10)
    axis.set_ylim(0, scale_max)
    axis.set_title(ar(title), fontsize=13, fontweight="bold", color=_NAVY, pad=22)
    for a, m in zip(angles, means):
        axis.text(a, m + 0.25, f"{m:.2f}", ha="center", fontsize=9, color=_NAVY)
    return _save(fig, out_dir, name)


# ----------------------------------------------------------------- heatmap --
def correlation_heatmap(r_mat, out_dir, name="correlation_heatmap",
                        title="مصفوفة الارتباط بين المحاور", colorscale="Parula"):
    labels = [ar(c) for c in r_mat.columns]
    fig, axis = plt.subplots(figsize=(1.1 * len(labels) + 3, 1.0 * len(labels) + 2.4))
    im = axis.imshow(r_mat.to_numpy(dtype=float), cmap=get_cmap(colorscale),
                     vmin=-1, vmax=1)
    axis.set_xticks(range(len(labels)))
    axis.set_yticks(range(len(labels)))
    axis.set_xticklabels(labels, rotation=30, ha="right", fontsize=9)
    axis.set_yticklabels(labels, fontsize=9)
    axis.grid(False)
    for i in range(len(labels)):
        for j in range(len(labels)):
            v = float(r_mat.iloc[i, j])
            axis.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                      color="white" if abs(v) > 0.6 else "black")
    fig.colorbar(im, ax=axis, shrink=0.85, label=ar("معامل الارتباط"))
    _style_title(axis, title)
    return _save(fig, out_dir, name)


# ------------------------------------------------------------ demographics --
def demographic_chart(freq_table, var_name, out_dir, name=None):
    """Pie for <=5 categories, horizontal bars otherwise."""
    cats = freq_table["الفئة"].astype(str).tolist()
    pcts = freq_table["النسبة المئوية %"].to_numpy()
    colors = parula_colors(max(len(cats), 3))
    name = name or f"demo_{var_name}"

    if len(cats) <= 5:
        fig, axis = plt.subplots(figsize=(6.2, 5))
        wedges, _, _ = axis.pie(
            pcts, labels=[ar(c) for c in cats], colors=colors[:len(cats)],
            autopct="%1.1f%%", startangle=90, counterclock=False,
            wedgeprops={"edgecolor": "white", "linewidth": 1.5},
            textprops={"fontsize": 10})
        axis.set_title(ar(f"توزيع أفراد العينة حسب {var_name}"),
                       fontsize=13, fontweight="bold", color=_NAVY)
    else:
        fig, axis = plt.subplots(figsize=(8, 0.45 * len(cats) + 1.8))
        y = np.arange(len(cats))[::-1]
        axis.barh(y, pcts, color=colors[:len(cats)], edgecolor="white")
        for yi, p in zip(y, pcts):
            axis.text(p + 0.5, yi, f"{p:.1f}%", va="center", fontsize=9)
        axis.set_yticks(y)
        axis.set_yticklabels([ar(c) for c in cats], fontsize=10)
        axis.set_xlabel(ar("النسبة المئوية %"))
        _style_title(axis, f"توزيع أفراد العينة حسب {var_name}")
    return _save(fig, out_dir, name)


# ------------------------------------------------------------------ groups --
def group_boxplot(scores_df, group_series, target, out_dir, name=None,
                  title=None):
    levels = [lv for lv in group_series.dropna().unique()]
    data = [scores_df.loc[group_series == lv, target].dropna() for lv in levels]
    colors = parula_colors(max(len(levels), 3))
    name = name or f"box_{target}"

    fig, axis = plt.subplots(figsize=(max(6, 1.4 * len(levels) + 2), 4.6))
    bp = axis.boxplot(data, patch_artist=True, widths=0.5,
                      medianprops={"color": _NAVY, "linewidth": 2})
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c)
        patch.set_alpha(0.8)
    axis.set_xticklabels([ar(str(lv)) for lv in levels], fontsize=10)
    axis.set_ylabel(ar("الدرجة"), fontsize=10)
    _style_title(axis, title or f"توزيع درجات ({target}) حسب المجموعات")
    return _save(fig, out_dir, name)


# --------------------------------------------------------------- screeplot --
def scree_plot(eigenvalues, out_dir, name="scree_plot",
               title="مخطط الجذور الكامنة (Scree Plot)"):
    fig, axis = plt.subplots(figsize=(7, 4.4))
    x = np.arange(1, len(eigenvalues) + 1)
    main = parula_colors(8)[1]
    axis.plot(x, eigenvalues, "o-", color=main, linewidth=2, markersize=7)
    axis.axhline(1, color="#B2182B", linestyle="--", linewidth=1.2,
                 label=ar("محك كايزر (الجذر = 1)"))
    axis.set_xticks(x)
    axis.set_xlabel(ar("رقم العامل"), fontsize=10)
    axis.set_ylabel(ar("الجذر الكامن"), fontsize=10)
    axis.legend(fontsize=9)
    _style_title(axis, title)
    return _save(fig, out_dir, name)


# ------------------------------------------------------------- reliability --
def reliability_chart(rel_table, out_dir, name="reliability",
                      title="معاملات الثبات لمحاور الاستبيان"):
    rows = rel_table[rel_table["المحور"] != "الاستبيان ككل"]
    dims = rows["المحور"].tolist()
    alphas = rows["معامل كرونباخ ألفا"].to_numpy(dtype=float)
    omegas = rows["معامل أوميغا (ماكدونالد)"].to_numpy(dtype=float)
    x = np.arange(len(dims))
    c1, c2 = parula_colors(6)[1], parula_colors(6)[4]

    fig, axis = plt.subplots(figsize=(max(6.5, 1.6 * len(dims) + 2), 4.4))
    axis.bar(x - 0.18, alphas, width=0.36, color=c1, label=ar("كرونباخ ألفا"))
    axis.bar(x + 0.18, omegas, width=0.36, color=c2, label=ar("أوميغا"))
    axis.axhline(0.7, color="#B2182B", linestyle="--", linewidth=1.2,
                 label=ar("الحد الأدنى المقبول 0.70"))
    for xi, (a, w) in enumerate(zip(alphas, omegas)):
        axis.text(xi - 0.18, a + 0.015, f"{a:.2f}", ha="center", fontsize=8)
        axis.text(xi + 0.18, w + 0.015, f"{w:.2f}", ha="center", fontsize=8)
    axis.set_xticks(x)
    axis.set_xticklabels([ar(d) for d in dims], fontsize=10)
    axis.set_ylim(0, 1.05)
    axis.legend(fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.10),
                ncol=3, frameon=False)
    _style_title(axis, title)
    return _save(fig, out_dir, name)


# ------------------------------------------------------------------ text  --
def keywords_chart(kw_df, column_name, out_dir, name=None):
    if kw_df.empty:
        return None
    words = kw_df["الكلمة المفتاحية"].tolist()[:15][::-1]
    counts = kw_df["التكرار"].tolist()[:15][::-1]
    name = name or f"keywords_{column_name}"

    fig, axis = plt.subplots(figsize=(8, 0.4 * len(words) + 1.8))
    axis.barh(np.arange(len(words)), counts,
              color=parula_colors(len(words)), edgecolor="white")
    axis.set_yticks(np.arange(len(words)))
    axis.set_yticklabels([ar(w) for w in words], fontsize=10)
    axis.set_xlabel(ar("التكرار"), fontsize=10)
    _style_title(axis, f"أكثر الكلمات تكراراً في ({column_name})")
    return _save(fig, out_dir, name)


def sentiment_chart(sent_summary, column_name, out_dir, name=None):
    if sent_summary.empty:
        return None
    color_map = {"إيجابي": "#2166AC", "محايد": "#BDBDBD", "سلبي": "#B2182B"}
    labels = sent_summary["التصنيف"].tolist()
    name = name or f"sentiment_{column_name}"

    fig, axis = plt.subplots(figsize=(5.8, 4.8))
    axis.pie(sent_summary["النسبة %"], labels=[ar(l) for l in labels],
             colors=[color_map.get(l, "#888888") for l in labels],
             autopct="%1.1f%%", startangle=90, counterclock=False,
             wedgeprops={"edgecolor": "white", "linewidth": 1.5},
             textprops={"fontsize": 11})
    axis.set_title(ar(f"تحليل المشاعر للإجابات المفتوحة ({column_name})"),
                   fontsize=12, fontweight="bold", color=_NAVY)
    return _save(fig, out_dir, name)


# ----------------------------------------------------------------- plotly  --
def interactive_dimension_chart(dim_table, colorscale="Parula"):
    """Optional interactive plotly bar chart of dimension means."""
    import plotly.graph_objects as go
    from .colors import resolve_colorscale
    dims = dim_table["المحور"].tolist()
    means = dim_table["المتوسط الحسابي"].tolist()
    fig = go.Figure(go.Bar(
        x=dims, y=means,
        marker=dict(color=means, colorscale=resolve_colorscale(colorscale),
                    showscale=True),
        text=[f"{m:.2f}" for m in means], textposition="outside"))
    fig.update_layout(title="متوسطات محاور الاستبيان",
                      font=dict(family="Tahoma", size=14),
                      xaxis_title="المحور", yaxis_title="المتوسط الحسابي")
    return fig
