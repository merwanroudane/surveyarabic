# -*- coding: utf-8 -*-
"""Build examples/full_example_ar.ipynb (full Arabic walkthrough notebook)."""

import os

import nbformat as nbf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "examples", "full_example_ar.ipynb")

nb = nbf.v4.new_notebook()
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s))
code = lambda s: cells.append(nbf.v4.new_code_cell(s))

# ---------------------------------------------------------------- intro ----
md("""# 📊 التطبيق الكامل لمكتبة ArabicSurveyAnalyzer

**مثال تطبيقي شامل بالعربية**: من ملف Excel خام إلى تقرير أكاديمي كامل — التحليل الوصفي، الثبات، الصدق، الاختبارات الاستدلالية، تحليل الإجابات المفتوحة، والرسوم البيانية.

**إعداد:** د. مروان رودان (Dr Merwan Roudane)

| | |
|---|---|
| 📦 PyPI | <https://pypi.org/project/arabic-survey-analyzer/> |
| 💻 GitHub | <https://github.com/merwanroudane/surveyarabic> |
| 📧 البريد | merwanroudane920@gmail.com |

**التثبيت:**
```bash
pip install arabic-survey-analyzer
```

**بيانات المثال:** استبيان افتراضي (n = 220) حول جودة الخدمة، بثلاثة محاور
(جودة الخدمة Q1–Q4، الرضا Q5–Q7، الثقة Q8–Q10)، بمقياس ليكرت خماسي،
وأربعة متغيرات ديموغرافية، وسؤال مفتوح (ملاحظات).""")

code("""# الاستيراد والتهيئة
import os, sys
import pandas as pd
from IPython.display import Image, display

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

# عند تشغيل الدفتر من داخل مستودع المصدر (وإلا يكفي: pip install arabic-survey-analyzer)
repo_root = os.path.dirname(os.getcwd()) if os.path.basename(os.getcwd()) == "examples" else os.getcwd()
if os.path.isdir(os.path.join(repo_root, "arabic_survey_analyzer")):
    sys.path.insert(0, repo_root)

import arabic_survey_analyzer as asa
from arabic_survey_analyzer import SurveyAnalyzer
from arabic_survey_analyzer import visualization as viz

print("إصدار المكتبة:", asa.__version__)

DATA = "survey.xlsx" if os.path.exists("survey.xlsx") else os.path.join("examples", "survey.xlsx")
CH = "notebook_charts"   # مجلد حفظ الرسوم
df = pd.read_excel(DATA)
print("حجم البيانات:", df.shape)
df.head()""")

# ---------------------------------------------------------------- setup ----
md("""## ١. تهيئة المحلل: مقياس ليكرت والمحاور

نعرّف **مقياس ليكرت الخماسي** (يمكن تمرير `mapping` مخصص لأي صياغة عربية)،
ثم نحدد **محاور الاستبيان** وفقراتها، والمتغيرات الديموغرافية، وعمود السؤال المفتوح.""")

code("""analyzer = SurveyAnalyzer(DATA,
                          title="تقرير تحليل استبيان جودة الخدمة والرضا",
                          researcher="د. مروان رودان")

analyzer.define_likert_scale("5-point", mapping={
    "غير موافق بشدة": 1, "غير موافق": 2, "محايد": 3,
    "موافق": 4, "موافق بشدة": 5,
})

analyzer.set_dimensions({
    "جودة الخدمة": ["Q1", "Q2", "Q3", "Q4"],
    "الرضا":       ["Q5", "Q6", "Q7"],
    "الثقة":       ["Q8", "Q9", "Q10"],
})

analyzer.set_demographics(["الجنس", "العمر", "المستوى التعليمي", "سنوات الخبرة"])
analyzer.set_text_columns(["ملاحظات"])
print("عدد الفقرات:", len(analyzer.items), "| عدد المحاور:", len(analyzer.dimensions))""")

# ---------------------------------------------------------- descriptive ----
md("""## ٢. التحليل الوصفي — Descriptive Analysis

يشمل: نظرة عامة على العينة، توزيع المتغيرات الديموغرافية، وإحصاءات كل
فقرة (المتوسط، الانحراف المعياري، الوسيط، المنوال، الترتيب) مع **تفسير
آلي لمستوى الموافقة** (منخفض / متوسط / مرتفع) وفق أثلاث مدى المقياس.""")

code("""items_table, dims_table = analyzer.run_descriptive()
print("— نظرة عامة على العينة —")
display(analyzer.results["descriptive"]["overview"])""")

code("""print("— توزيع أفراد العينة (مثال: الجنس والمستوى التعليمي) —")
display(analyzer.results["descriptive"]["demographics"]["الجنس"])
display(analyzer.results["descriptive"]["demographics"]["المستوى التعليمي"])""")

code("""print("— إحصاءات الفقرات مع مستوى الموافقة —")
items_table""")

code("""# الرسوم الوصفية
display(Image(viz.likert_diverging_chart(analyzer.results["descriptive"]["percentages"], CH)))
display(Image(viz.item_means_chart(items_table, CH, scale_max=5)))""")

code("""for var, table in analyzer.results["descriptive"]["demographics"].items():
    display(Image(viz.demographic_chart(table, var, CH)))""")

# ------------------------------------------------------------ dimensions --
md("""## ٣. تحليل المحاور — Dimensions

متوسط كل محور هو متوسط درجات الأفراد على فقراته. يولّد التحليل **فقرة
نتائج عربية جاهزة** يمكن نقلها مباشرة إلى فصل النتائج والمناقشة.""")

code("""display(dims_table)
display(Image(viz.dimension_means_chart(dims_table, CH, scale_max=5)))
display(Image(viz.dimensions_radar_chart(dims_table, CH, scale_max=5)))
print(analyzer.paragraphs["dimensions"])""")

# ---------------------------------------------------------------- quality --
md("""## ٤. جودة البيانات — Data Quality

فحص: الأنماط الثابتة (Straightlining)، التباين المنخفض، القيم المفقودة،
القيم الشاذة متعددة المتغيرات (مسافة ماهالانوبس)، والإجابات النصية
الضعيفة/المكررة. **لا يُحذف أي مشارك آلياً** — جدول مراجعة فقط.""")

code("""quality_summary = analyzer.run_data_quality()
quality_summary""")

# ------------------------------------------------------------ reliability --
md("""## ٥. الثبات — Reliability

- **كرونباخ ألفا (α):** مقبول ≥ 0.70، جيد ≥ 0.80.
- **أوميغا ماكدونالد (ω):** بديل حديث أدق عند اختلاف تشبعات الفقرات.
- **CR و AVE:** الثبات المركب ومتوسط التباين المستخرج لنماذج القياس.""")

code("""rel_table = analyzer.run_reliability()
display(rel_table)
display(Image(viz.reliability_chart(rel_table, CH)))
print(analyzer.paragraphs["reliability"])""")

code("""print("— ارتباط الفقرة بالمجموع المصحح وألفا عند الحذف (محور جودة الخدمة) —")
analyzer.results["reliability"]["item_total"]["جودة الخدمة"]""")

# ---------------------------------------------------------------- validity --
md("""## ٦. الصدق — Validity

- **KMO** لكفاية العينة (≥ 0.60 مقبول) و**اختبار بارتليت** للكروية (p < 0.05).
- **التحليل العاملي الاستكشافي EFA** بتدوير Varimax ومحك كايزر.
- **فورنيل-لاركر** و**HTMT** للصدق التمييزي بين المحاور.""")

code("""val = analyzer.run_validity()
display(val["kmo_bartlett"])
print(analyzer.paragraphs["validity"])""")

code("""print("— التشبعات العاملية والشيوع —")
display(val["efa_loadings"])
display(val["efa_variance"])
display(Image(viz.scree_plot(val["eigenvalues"], CH)))""")

code("""print("— مصفوفة فورنيل-لاركر (الجذر التربيعي لـ AVE على القطر) —")
display(val["fornell_larcker"])
print("— مصفوفة HTMT (يفضل < 0.85) —")
display(val["htmt"])""")

# -------------------------------------------------------------- inference --
md("""## ٧. الاختبارات الاستدلالية — Inferential Tests

تختار المكتبة آلياً بين الاختبار المعلمي واللامعلمي وفق شابيرو-ويلك داخل
كل مجموعة: مجموعتان → t أو مان-ويتني؛ ثلاث فأكثر → ANOVA أو
كروسكال-واليس، مع **حجم الأثر** المناسب لكل اختبار.""")

code("""gender_tests = analyzer.run_group_tests("الجنس")
display(gender_tests)
print(analyzer.paragraphs["groups"][0])""")

code("""edu_tests = analyzer.run_group_tests("المستوى التعليمي")
display(edu_tests)
display(Image(viz.group_boxplot(analyzer.scores, analyzer.df["المستوى التعليمي"],
                                "الرضا", CH, name="box_edu",
                                title="توزيع درجات الرضا حسب المستوى التعليمي")))""")

# ------------------------------------------------------------ correlation --
md("""## ٨. الارتباط والانحدار — Correlation & Regression

مصفوفة ارتباط بيرسون بين درجات المحاور، ثم **انحدار خطي متعدد** يتنبأ
بالرضا من جودة الخدمة والثقة.""")

code("""r = analyzer.run_correlations()
display(r)
display(Image(viz.correlation_heatmap(r, CH)))
print(analyzer.paragraphs["correlation"])""")

code("""coef, model_summary = analyzer.run_regression("الرضا")
display(model_summary)
coef""")

# ------------------------------------------------------------------ text --
md("""## ٩. تحليل الإجابات المفتوحة — Open-Text Analysis

تنظيف النص العربي وتطبيعه، استخراج **الكلمات المفتاحية**، **تحليل
المشاعر** المعجمي (مع معالجة النفي)، **اقتباسات تمثيلية**، وفقرة تلخيص
عربية آلية. يمكن تمرير `llm_callable` لأي نموذج ذكاء اصطناعي لتحليل
موضوعي أعمق (محلي أو سحابي).""")

code("""text_out = analyzer.run_text_analysis(["ملاحظات"])
block = text_out["ملاحظات"]
display(block["keywords"].head(10))
display(block["sentiment_summary"])""")

code("""display(Image(viz.keywords_chart(block["keywords"], "ملاحظات", CH)))
display(Image(viz.sentiment_chart(block["sentiment_summary"], "ملاحظات", CH)))
print(block["paragraph"])
print()
print("اقتباسات تمثيلية:")
for q in block["quotes"][:3]:
    print(" •", q)""")

# ---------------------------------------------------------------- export --
md("""## ١٠. تصدير المخرجات — Exports

أربعة ملفات بنقرة واحدة: تقرير **Word** عربي كامل (RTL) بالجداول والرسوم
والفقرات التفسيرية، ملف **Excel** منسق (ورقة لكل جدول)، **JSON** كسجل
تدقيق، ومجلد **PNG** لكل الرسوم.""")

code("""paths = analyzer.export_all("output_notebook")
for kind, p in paths.items():
    print(f"{kind:8s} -> {p}")""")

md("""## الخلاصة

- جاء محور **جودة الخدمة** في المرتبة الأولى بمستوى مرتفع، يليه **الثقة**، ثم **الرضا** بمستوى متوسط — وهو ما يوجه أولويات التحسين نحو محور الرضا.
- معاملات الثبات (α و ω) تجاوزت 0.80 لجميع المحاور، وKMO واختبار بارتليت يدعمان صلاحية البيانات للتحليل العاملي.
- تحليل المشاعر أظهر غلبة الطابع الإيجابي مع ملاحظات سلبية تتركز في بطء الاستجابة وتعقيد الإجراءات.

> ⚠️ **تنبيه منهجي:** مخرجات الذكاء الاصطناعي والتفسيرات الآلية احتمالية
> وليست حكماً نهائياً، ولا تغني عن مراجعة الباحث وحكمه العلمي.

---
**د. مروان رودان** — [GitHub](https://github.com/merwanroudane) ·
[المستودع](https://github.com/merwanroudane/surveyarabic) ·
[PyPI](https://pypi.org/project/arabic-survey-analyzer/) ·
merwanroudane920@gmail.com""")

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python",
                                "name": "python3"}
nb["metadata"]["language_info"] = {"name": "python"}

with open(OUT, "w", encoding="utf-8") as fh:
    nbf.write(nb, fh)
print("notebook written:", os.path.abspath(OUT), "| cells:", len(cells))
