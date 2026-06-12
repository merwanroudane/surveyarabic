# -*- coding: utf-8 -*-
"""Generate a realistic synthetic Arabic survey (n=220) for the demo."""

import os

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 220

LIKERT = ["غير موافق بشدة", "غير موافق", "محايد", "موافق", "موافق بشدة"]


# person-level latent trait per dimension -> realistic Cronbach's alpha
trait_quality = rng.normal(0, 0.8, N)
trait_satisf = rng.normal(0, 0.8, N)
trait_trust = rng.normal(0, 0.8, N)


def likert_col(center, trait, noise=0.6):
    vals = np.clip(np.round(center + trait + rng.normal(0, noise, N)), 1, 5)
    return [LIKERT[int(v) - 1] for v in vals]


data = {
    "الجنس": rng.choice(["ذكر", "أنثى"], N, p=[0.55, 0.45]),
    "العمر": rng.choice(["أقل من 25", "25-35", "36-45", "أكثر من 45"], N,
                        p=[0.2, 0.4, 0.25, 0.15]),
    "المستوى التعليمي": rng.choice(["ثانوي", "بكالوريوس", "ماجستير", "دكتوراه"],
                                   N, p=[0.15, 0.5, 0.25, 0.1]),
    "سنوات الخبرة": rng.choice(["أقل من 5", "5-10", "أكثر من 10"], N,
                               p=[0.35, 0.4, 0.25]),
    # محور جودة الخدمة (Q1-Q4) — مرتفع
    "Q1": likert_col(4.1, trait_quality), "Q2": likert_col(4.0, trait_quality),
    "Q3": likert_col(4.2, trait_quality), "Q4": likert_col(3.9, trait_quality),
    # محور الرضا (Q5-Q7) — متوسط
    "Q5": likert_col(3.3, trait_satisf), "Q6": likert_col(3.4, trait_satisf),
    "Q7": likert_col(3.2, trait_satisf),
    # محور الثقة (Q8-Q10) — مرتفع نسبياً
    "Q8": likert_col(3.8, trait_trust), "Q9": likert_col(3.7, trait_trust),
    "Q10": likert_col(3.9, trait_trust),
}

comments = [
    "الخدمة ممتازة والموظفون متعاونون جداً وأشكرهم على سرعة الإنجاز",
    "أعاني من بطء الاستجابة عند تقديم الطلبات وأتمنى تحسين سرعة الخدمة",
    "التطبيق سهل الاستخدام لكن يحتاج إلى تحسين في وضوح الإجراءات",
    "تجربة رائعة بشكل عام والتواصل واضح ومريح",
    "هناك صعوبة في الوصول إلى المعلومات المطلوبة والموقع معقد",
    "أقترح إضافة قنوات تواصل أكثر لأن الانتظار طويل ومزعج",
    "كل شيء جيد ولا توجد ملاحظات تذكر والخدمة سريعة",
    "الموظفون محترمون لكن الإجراءات الروتينية متعبة وتحتاج تبسيط",
    "خدمة سيئة وتأخير مستمر في الرد على الاستفسارات",
    "أشكر الفريق على الاهتمام والمتابعة المستمرة والتطوير الواضح",
    "لا شيء",
    "جيد",
    "أتمنى تخفيض الرسوم لأنها مكلفة مقارنة بالخدمات المقدمة",
    "النظام الإلكتروني متطور ويوفر الوقت والجهد بشكل ممتاز",
    "تجربتي محبطة بسبب الأخطاء المتكررة في البيانات",
]
data["ملاحظات"] = [comments[i % len(comments)] if rng.random() > 0.15 else None
                    for i in range(N)]

df = pd.DataFrame(data)

# inject some missing values + a few straightliners
for col in ["Q2", "Q5", "Q9"]:
    idx = rng.choice(N, 6, replace=False)
    df.loc[idx, col] = None
for i in rng.choice(N, 5, replace=False):
    df.loc[i, [f"Q{k}" for k in range(1, 11)]] = "موافق بشدة"

out = os.path.join(os.path.dirname(__file__), "survey.xlsx")
df.to_excel(out, index=False)
print(f"Saved {out}  ({len(df)} rows, {df.shape[1]} columns)")
