# -*- coding: utf-8 -*-
"""Automatic Arabic academic narrative for the analysis results."""

import pandas as pd

from .likert import agreement_level, response_direction


def dimension_paragraph(dim_table, scale_min=1, scale_max=5):
    """Results-and-discussion paragraph for the dimensions table."""
    if dim_table.empty:
        return ""
    best = dim_table.loc[dim_table["المتوسط الحسابي"].idxmax()]
    worst = dim_table.loc[dim_table["المتوسط الحسابي"].idxmin()]
    overall = dim_table["المتوسط الحسابي"].mean()
    parts = [
        "تشير النتائج إلى أن اتجاهات أفراد العينة نحو محاور الاستبيان جاءت "
        f"بمستوى ({agreement_level(overall, scale_min, scale_max)}) بشكل عام، "
        f"حيث بلغ المتوسط العام للمحاور {overall:.2f}، "
        f"وهو ما يعكس {response_direction(overall, scale_min, scale_max)}."
    ]
    parts.append(
        f"وقد جاء محور ({best['المحور']}) في المرتبة الأولى بمتوسط حسابي "
        f"{best['المتوسط الحسابي']:.2f} وانحراف معياري {best['الانحراف المعياري']:.2f} "
        f"وبمستوى ({best['المستوى']})، بينما جاء محور ({worst['المحور']}) في "
        f"المرتبة الأخيرة بمتوسط حسابي {worst['المتوسط الحسابي']:.2f} "
        f"وبمستوى ({worst['المستوى']}).")
    return " ".join(parts)


def reliability_paragraph(rel_table):
    if rel_table.empty:
        return ""
    overall = rel_table[rel_table["المحور"] == "الاستبيان ككل"]
    parts = []
    if not overall.empty:
        a = overall.iloc[0]["معامل كرونباخ ألفا"]
        parts.append(
            f"أظهرت نتائج الثبات أن قيمة معامل كرونباخ ألفا للاستبيان ككل بلغت "
            f"{a:.3f}، مما يشير إلى {overall.iloc[0]['التفسير']} لفقرات الأداة.")
    dims = rel_table[rel_table["المحور"] != "الاستبيان ككل"]
    if not dims.empty:
        lo, hi = dims["معامل كرونباخ ألفا"].min(), dims["معامل كرونباخ ألفا"].max()
        parts.append(
            f"وتراوحت قيم ألفا للمحاور بين {lo:.3f} و{hi:.3f}، "
            "وهي قيم تدعم في مجملها الاتساق الداخلي لأداة الدراسة. "
            "كما تم حساب معامل أوميغا (ماكدونالد) بوصفه مؤشراً حديثاً أقل "
            "تحفظاً من ألفا عند اختلاف تشبعات الفقرات.")
    return " ".join(parts)


def validity_paragraph(kmo_value, bartlett_p):
    msg = (f"بلغت قيمة اختبار KMO لكفاية العينة {kmo_value:.3f}")
    msg += ("، وهي قيمة مناسبة لإجراء التحليل العاملي"
            if kmo_value >= 0.6 else "، وهي قيمة منخفضة نسبياً")
    msg += (f"، كما جاء اختبار بارتليت دالاً إحصائياً (p = {bartlett_p:.4f})"
            if bartlett_p < 0.05 else
            f"، بينما لم يكن اختبار بارتليت دالاً (p = {bartlett_p:.4f})")
    msg += "، مما يدعم صلاحية مصفوفة الارتباط للتحليل العاملي الاستكشافي."
    return msg


def group_tests_paragraph(test_table, group_var):
    if test_table.empty:
        return ""
    sig = test_table[test_table["القيمة الاحتمالية p"] < 0.05]
    if sig.empty:
        return (f"لم تُظهر نتائج اختبارات الفروق وجود فروق دالة إحصائياً عند "
                f"مستوى 0.05 في أي من المحاور تُعزى لمتغير ({group_var}).")
    names = "، ".join(sig["المتغير التابع"].tolist())
    return (f"أظهرت نتائج اختبارات الفروق وجود فروق دالة إحصائياً عند مستوى "
            f"0.05 تُعزى لمتغير ({group_var}) في: {names}، بينما لم تكن الفروق "
            "دالة في بقية المحاور.")


def correlation_paragraph(r_mat, p_mat):
    dims = list(r_mat.columns)
    strong = []
    for i, a in enumerate(dims):
        for j in range(i + 1, len(dims)):
            b = dims[j]
            r, p = float(r_mat.loc[a, b]), float(p_mat.loc[a, b])
            if p < 0.05 and abs(r) >= 0.5:
                strong.append(f"({a}) و({b}) بمعامل {r:.2f}")
    if not strong:
        return ("أظهرت مصفوفة الارتباط علاقات متفاوتة بين المحاور دون "
                "ارتباطات قوية دالة إحصائياً.")
    return ("أظهرت مصفوفة الارتباط وجود علاقات ارتباطية موجبة قوية ودالة "
            "إحصائياً، أبرزها بين " + "، وبين ".join(strong) + ".")


def recommendations(dim_table, scale_min=1, scale_max=5):
    """Bullet-style Arabic research recommendations from dimension levels."""
    recs = []
    for _, row in dim_table.iterrows():
        if row["المستوى"] in ("منخفض", "متوسط"):
            recs.append(
                f"العمل على تحسين محور ({row['المحور']}) الذي جاء بمستوى "
                f"({row['المستوى']}) بمتوسط {row['المتوسط الحسابي']:.2f}، من خلال "
                "خطط تطويرية موجهة.")
        else:
            recs.append(
                f"المحافظة على نقاط القوة في محور ({row['المحور']}) الذي حقق "
                f"مستوى ({row['المستوى']}).")
    recs.append("إجراء دراسات مستقبلية بعينات أوسع للتحقق من تعميم النتائج.")
    recs.append("مراجعة المشاركين ذوي مؤشرات الجودة المنخفضة قبل أي حذف نهائي.")
    return recs
