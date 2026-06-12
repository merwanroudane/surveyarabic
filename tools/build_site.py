# -*- coding: utf-8 -*-
"""Build the GitHub Pages site (docs/) — sunny RTL Arabic theme."""

import os
import shutil
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
DOCS = os.path.join(ROOT, "docs")
CHARTS = os.path.join(DOCS, "assets", "charts")
DL = os.path.join(DOCS, "downloads")

from arabic_survey_analyzer import SurveyAnalyzer, __version__  # noqa: E402
from arabic_survey_analyzer import visualization as viz  # noqa: E402

# ---------------------------------------------------------------- analysis --
print("running analysis ...")
an = SurveyAnalyzer(os.path.join(ROOT, "examples", "survey.xlsx"),
                    title="تقرير تحليل استبيان جودة الخدمة والرضا",
                    researcher="د. مروان رودان")
an.define_likert_scale("5-point")
an.set_dimensions({"جودة الخدمة": ["Q1", "Q2", "Q3", "Q4"],
                   "الرضا": ["Q5", "Q6", "Q7"],
                   "الثقة": ["Q8", "Q9", "Q10"]})
an.set_demographics(["الجنس", "العمر", "المستوى التعليمي", "سنوات الخبرة"])
an.run_all(group_vars=["الجنس", "المستوى التعليمي"], text_cols=["ملاحظات"],
           regression_dependent="الرضا")

os.makedirs(CHARTS, exist_ok=True)
os.makedirs(DL, exist_ok=True)

desc = an.results["descriptive"]
rel = an.results["reliability"]["summary"]
val = an.results["validity"]
quality = an.results["quality"]["summary"]
gt = an.results["group_tests"]
corr_r = an.results["correlation"]["r"]
reg = an.results["regression"]
txt = an.results["text"]["ملاحظات"]
P = an.paragraphs

print("rendering charts ...")
DEMO_ASCII = {"الجنس": "demo_gender", "العمر": "demo_age",
              "المستوى التعليمي": "demo_edu", "سنوات الخبرة": "demo_exp"}
viz.likert_diverging_chart(desc["percentages"], CHARTS, name="likert_items")
viz.item_means_chart(desc["items"], CHARTS, name="item_means", scale_max=5)
viz.dimension_means_chart(desc["dimensions"], CHARTS, name="dimension_means", scale_max=5)
viz.dimensions_radar_chart(desc["dimensions"], CHARTS, name="dimensions_radar", scale_max=5)
viz.reliability_chart(rel, CHARTS, name="reliability")
viz.scree_plot(val["eigenvalues"], CHARTS, name="scree_plot")
viz.correlation_heatmap(corr_r, CHARTS, name="correlation_heatmap")
for var, ascii_name in DEMO_ASCII.items():
    viz.demographic_chart(desc["demographics"][var], var, CHARTS, name=ascii_name)
viz.group_boxplot(an.scores, an.df["الجنس"], "الرضا", CHARTS, name="box_gender",
                  title="توزيع درجات الرضا حسب الجنس")
viz.group_boxplot(an.scores, an.df["المستوى التعليمي"], "الرضا", CHARTS,
                  name="box_edu", title="توزيع درجات الرضا حسب المستوى التعليمي")
viz.keywords_chart(txt["keywords"], "ملاحظات", CHARTS, name="keywords_notes")
viz.sentiment_chart(txt["sentiment_summary"], "ملاحظات", CHARTS, name="sentiment_notes")

print("exporting downloads ...")
an.export_excel(os.path.join(DL, "results_ar.xlsx"))
an.charts = {}
an.export_report(os.path.join(DL, "report_ar.docx"),
                 charts_dir=os.path.join(ROOT, "examples", "output", "charts"))
an.export_json(os.path.join(DL, "results.json"))
shutil.copy(os.path.join(ROOT, "examples", "full_example_ar.ipynb"),
            os.path.join(DL, "full_example_ar.ipynb"))

# ------------------------------------------------------------ html helpers --
HEAD = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="ArabicSurveyAnalyzer — مكتبة بايثون لتحليل الاستبيانات العربية">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&family=Cairo:wght@600;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📊</text></svg>">
</head>
<body>
<nav class="topbar">
  <span class="brand">📊 Arabic<span>Survey</span>Analyzer</span>
  <a class="nl {a_index}" href="index.html">الرئيسية</a>
  <a class="nl {a_results}" href="results.html">النتائج والتفسير</a>
  <a class="nl {a_concepts}" href="concepts.html">المفاهيم الإحصائية</a>
  <a class="nl {a_notebook}" href="notebook.html">الدفتر التطبيقي</a>
  <a class="nl" href="https://pypi.org/project/arabic-survey-analyzer/" target="_blank">PyPI ⬇</a>
  <a class="nl" href="https://github.com/merwanroudane/surveyarabic" target="_blank">GitHub ⭐</a>
</nav>
"""

FOOTER = """
<footer>
  صُممت وطُورت بواسطة <strong>د. مروان رودان</strong> · مكتبة
  <a href="https://pypi.org/project/arabic-survey-analyzer/">arabic-survey-analyzer</a>
  v{ver} · رخصة MIT · <a href="https://github.com/merwanroudane/surveyarabic">المستودع على GitHub</a>
  · <a href="mailto:merwanroudane920@gmail.com">merwanroudane920@gmail.com</a>
</footer>
</body></html>"""


def page(fname, title, body, active):
    actives = {f"a_{k}": ("active" if k == active else "")
               for k in ("index", "results", "concepts", "notebook")}
    html = HEAD.format(title=title, **actives) + body + FOOTER.format(ver=__version__)
    with open(os.path.join(DOCS, fname), "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote", fname)


def T(df, max_rows=40):
    """DataFrame -> styled scrollable HTML table."""
    shown = df.head(max_rows).copy()
    html = shown.to_html(index=False, border=0, classes="tbl", justify="center",
                         na_rep="", float_format=lambda v: f"{v:,.3f}".rstrip("0").rstrip("."))
    return f'<div class="tblwrap">{html}</div>'


def FIG(name, caption):
    return (f'<figure class="fig"><img src="assets/charts/{name}.png" '
            f'alt="{caption}" loading="lazy"><figcaption>{caption}</figcaption></figure>')


def INTERP(text):
    return f'<div class="interp"><strong class="lbl">📌 التفسير:</strong> {text}</div>'


# =================================================================== index ==
overall_alpha = rel[rel["المحور"] == "الاستبيان ككل"].iloc[0]["معامل كرونباخ ألفا"]
best_dim = desc["dimensions"].loc[desc["dimensions"]["المتوسط الحسابي"].idxmax()]

index_body = f"""
<header class="hero">
  <h1>☀️ محلل الاستبيانات العربية <span class="latin">ArabicSurveyAnalyzer</span></h1>
  <p class="tag">مكتبة Python ذكية تحوّل ملف الاستبيان الخام (Excel / CSV) إلى تقرير عربي
  أكاديمي كامل: تحليل وصفي، ثبات وصدق، اختبارات استدلالية، تحليل الإجابات المفتوحة،
  ورسوم بيانية أنيقة — كل ذلك بأوامر قليلة.</p>
  <div class="btnrow">
    <a class="btn primary" href="https://pypi.org/project/arabic-survey-analyzer/">📦 pip install arabic-survey-analyzer</a>
    <a class="btn ghost" href="results.html">🔎 شاهد النتائج الكاملة</a>
    <a class="btn ghost" href="notebook.html">📓 الدفتر التطبيقي</a>
  </div>
</header>
<main>

<section class="card">
  <h2><span class="chip">١</span> لماذا هذه المكتبة؟</h2>
  <p>يقضي الباحث العربي ساعات في تحليل استبيانه يدوياً عبر SPSS أو Excel ثم إعادة كتابة
  الجداول والفقرات بالعربية. تختصر <code class="inline">arabic-survey-analyzer</code>
  هذا المسار بالكامل: <strong>اقرأ البيانات → حلّل → فسّر → صدّر تقريراً عربياً جاهزاً</strong>
  بصيغة Word وExcel وJSON مع رسوم PNG بجودة النشر، وبدعم كامل لاتجاه الكتابة من اليمين إلى اليسار.</p>
  <div class="grid">
    <div class="feat"><div class="ic">📋</div><h4>تحليل وصفي شامل</h4><p>تكرارات ونسب ومتوسطات وانحرافات وترتيب الفقرات مع تفسير آلي لمستوى الموافقة.</p></div>
    <div class="feat"><div class="ic">🎚️</div><h4>مقاييس ليكرت</h4><p>ثلاثي وخماسي وسباعي، بتحويل تلقائي للنص العربي إلى أرقام مهما اختلفت الصياغة.</p></div>
    <div class="feat"><div class="ic">🛡️</div><h4>الثبات والصدق</h4><p>ألفا كرونباخ، أوميغا ماكدونالد، CR وAVE، KMO وبارتليت، EFA، فورنيل-لاركر، HTMT.</p></div>
    <div class="feat"><div class="ic">⚖️</div><h4>اختبارات ذكية</h4><p>اختيار آلي بين المعلمي واللامعلمي وفق التوزيع الطبيعي، مع حجم الأثر لكل اختبار.</p></div>
    <div class="feat"><div class="ic">🧹</div><h4>جودة الاستجابات</h4><p>كشف الأنماط الثابتة والقيم الشاذة والإجابات الضعيفة — دون حذف آلي لأي مشارك.</p></div>
    <div class="feat"><div class="ic">💬</div><h4>الإجابات المفتوحة</h4><p>كلمات مفتاحية، تحليل مشاعر عربي معجمي، اقتباسات تمثيلية، وربط اختياري بأي نموذج ذكاء اصطناعي.</p></div>
    <div class="feat"><div class="ic">🎨</div><h4>رسوم بألوان Parula</h4><p>مخططات ليكرت المتباعدة، الرادار، الخرائط الحرارية — بألوان MATLAB الأصلية ودعم عربي كامل.</p></div>
    <div class="feat"><div class="ic">📄</div><h4>تقرير Word عربي RTL</h4><p>صفحة عنوان، جداول منسقة، رسوم مدمجة، فقرات نتائج ومناقشة وتوصيات مولدة آلياً.</p></div>
  </div>
</section>

<section class="card alt">
  <h2><span class="chip">٢</span> البدء في 60 ثانية</h2>
<pre class="code"><span class="kw">pip install</span> arabic-survey-analyzer</pre>
<pre class="code"><span class="kw">from</span> arabic_survey_analyzer <span class="kw">import</span> SurveyAnalyzer

analyzer = SurveyAnalyzer(<span class="st">"survey.xlsx"</span>, researcher=<span class="st">"د. مروان رودان"</span>)
analyzer.define_likert_scale(<span class="st">"5-point"</span>)
analyzer.set_dimensions({{
    <span class="st">"جودة الخدمة"</span>: [<span class="st">"Q1"</span>, <span class="st">"Q2"</span>, <span class="st">"Q3"</span>, <span class="st">"Q4"</span>],
    <span class="st">"الرضا"</span>:       [<span class="st">"Q5"</span>, <span class="st">"Q6"</span>, <span class="st">"Q7"</span>],
    <span class="st">"الثقة"</span>:       [<span class="st">"Q8"</span>, <span class="st">"Q9"</span>, <span class="st">"Q10"</span>],
}})
analyzer.set_demographics([<span class="st">"الجنس"</span>, <span class="st">"العمر"</span>])
analyzer.run_all(group_vars=[<span class="st">"الجنس"</span>], text_cols=[<span class="st">"ملاحظات"</span>])
analyzer.export_all(<span class="st">"output"</span>)   <span style="color:#999"># Word + Excel + JSON + رسوم</span></pre>
  <p>📓 المسار الكامل خطوة بخطوة مع كل المخرجات في <a href="notebook.html">الدفتر التطبيقي</a>،
  والتوثيق التفصيلي في <a href="https://github.com/merwanroudane/surveyarabic#readme">README</a>.</p>
</section>

<section class="card alt2">
  <h2><span class="chip">٣</span> لمحة من النتائج (بيانات تجريبية، n = 220)</h2>
  <div class="figgrid">
    {FIG("likert_items", "توزيع الإجابات على الفقرات — مخطط الشرائط المتباعد")}
    {FIG("dimensions_radar", "الملف الإشعاعي لمحاور الاستبيان")}
    {FIG("reliability", "معاملات الثبات (ألفا وأوميغا) مقابل حد 0.70")}
    {FIG("correlation_heatmap", "مصفوفة الارتباط بين المحاور بألوان Parula")}
  </div>
  <div class="interp"><strong class="lbl">📌 خلاصة المثال:</strong>
  جاء محور ({best_dim["المحور"]}) أولاً بمتوسط {best_dim["المتوسط الحسابي"]:.2f} وبمستوى
  ({best_dim["المستوى"]})، وبلغ ثبات الأداة ككل (ألفا = {overall_alpha:.2f}).
  <a href="results.html">جميع الجداول والرسوم مع التفسير الكامل ↩</a></div>
</section>

<section class="card">
  <h2><span class="chip">٤</span> المؤلف</h2>
  <div class="author">
    <div class="avatar">👨‍🏫</div>
    <div>
      <h3>د. مروان رودان — Dr Merwan Roudane</h3>
      <p style="margin:.2rem 0">باحث ومطور حزم إحصائية في الاقتصاد القياسي وتحليل البيانات؛
      مؤلف حزم R على CRAN منها <code class="inline">QuantileOnQuantile</code>،
      <code class="inline">mqqr</code>، <code class="inline">qqkrls</code>،
      <code class="inline">mqqcause</code>.</p>
      <div class="links">
        <a href="https://github.com/merwanroudane">💻 GitHub</a>
        <a href="https://github.com/merwanroudane/surveyarabic">📂 مستودع المكتبة</a>
        <a href="https://pypi.org/project/arabic-survey-analyzer/">📦 PyPI</a>
        <a href="mailto:merwanroudane920@gmail.com">📧 merwanroudane920@gmail.com</a>
      </div>
    </div>
  </div>
</section>

<section class="card alt">
  <h2><span class="chip">٥</span> التحميلات</h2>
  <div class="toc">
    <a href="downloads/report_ar.docx">📄 تقرير Word الكامل</a>
    <a href="downloads/results_ar.xlsx">📊 جداول Excel</a>
    <a href="downloads/results.json">🗂️ النتائج JSON</a>
    <a href="downloads/full_example_ar.ipynb">📓 دفتر Jupyter</a>
  </div>
  <div class="note">⚠️ <strong>تنبيه منهجي:</strong> التفسيرات الآلية ومخرجات الذكاء الاصطناعي
  احتمالية وليست حكماً نهائياً، ولا تغني عن الحكم العلمي للباحث. لا تُحذف أي استجابة آلياً،
  ولا تُرسل بيانات حساسة لأي خدمة خارجية دون موافقة.</div>
</section>
</main>
"""
page("index.html", "ArabicSurveyAnalyzer — محلل الاستبيانات العربية", index_body, "index")

# ================================================================= results ==
kmo_val = val["kmo_bartlett"].iloc[0]["القيمة"]
sig_gender = (gt["الجنس"]["القيمة الاحتمالية p"] < 0.05).sum()
r2 = reg["summary"].iloc[2]["القيمة"]

results_body = f"""
<header class="hero" style="padding:2.6rem 6vw 3rem">
  <h1>🔎 النتائج الكاملة مع التفسير</h1>
  <p class="tag">كل جداول ورسوم المثال التطبيقي (استبيان جودة الخدمة، n = 220) كما تنتجها
  المكتبة آلياً، مع التفسير الأكاديمي العربي لكل خطوة.</p>
</header>
<main>
<div class="toc">
  <a href="#sample">العينة</a><a href="#desc">الوصفي</a><a href="#dims">المحاور</a>
  <a href="#quality">جودة البيانات</a><a href="#rel">الثبات</a><a href="#valid">الصدق</a>
  <a href="#tests">الفروق</a><a href="#corr">الارتباط والانحدار</a><a href="#text">الإجابات المفتوحة</a>
</div>

<section class="card" id="sample">
  <h2><span class="chip">١</span> وصف العينة</h2>
  {T(desc["overview"])}
  <div class="figgrid">
    {FIG("demo_gender", "توزيع أفراد العينة حسب الجنس")}
    {FIG("demo_age", "توزيع أفراد العينة حسب العمر")}
    {FIG("demo_edu", "توزيع أفراد العينة حسب المستوى التعليمي")}
    {FIG("demo_exp", "توزيع أفراد العينة حسب سنوات الخبرة")}
  </div>
  {INTERP("تكوّنت عينة الدراسة من 220 مشاركاً بنسبة اكتمال مرتفعة؛ يغلب الذكور قليلاً، "
          "وتتركز الأعمار في الفئة 25–35 سنة، ويحمل نصف المشاركين تقريباً درجة البكالوريوس، "
          "وهو توزيع مناسب لتعميم نتائج استبيانات الخدمات.")}
</section>

<section class="card alt" id="desc">
  <h2><span class="chip">٢</span> التحليل الوصفي للفقرات</h2>
  <p>لكل فقرة: المتوسط الحسابي والانحراف المعياري والوسيط والمنوال، مع ترتيب الفقرات
  وتفسير مستوى الموافقة وفق أثلاث مدى المقياس (منخفض ≤ 2.33، متوسط ≤ 3.67، مرتفع &gt; 3.67).</p>
  {T(desc["items"])}
  {FIG("likert_items", "مخطط الشرائط المتباعد: نسب الاستجابة لكل فقرة (العتبة عند الصفر تفصل الموافقة عن عدمها)")}
  {FIG("item_means", "المتوسطات الحسابية للفقرات مع أشرطة الخطأ (الانحراف المعياري)")}
  {INTERP("معظم فقرات محوري جودة الخدمة والثقة جاءت بمستوى مرتفع (يمين خط الصفر في مخطط "
          "الشرائط)، بينما تمركزت فقرات الرضا حول الحياد، ما يكشف فجوة بين تقييم الخدمة "
          "ذاتها ومستوى الرضا العام عنها.")}
</section>

<section class="card alt2" id="dims">
  <h2><span class="chip">٣</span> تحليل المحاور</h2>
  {T(desc["dimensions"])}
  <div class="figgrid">
    {FIG("dimension_means", "مقارنة متوسطات المحاور")}
    {FIG("dimensions_radar", "الملف الإشعاعي للمحاور")}
  </div>
  {INTERP(P.get("dimensions", ""))}
</section>

<section class="card" id="quality">
  <h2><span class="chip">٤</span> جودة البيانات</h2>
  <p>فحص آلي للاستجابات منخفضة الجودة قبل الوثوق بالنتائج: الأنماط الثابتة
  (Straightlining)، التباين المنخفض، النقص المرتفع، القيم الشاذة متعددة المتغيرات
  (مسافة ماهالانوبس)، والإجابات النصية الضعيفة أو المكررة.</p>
  {T(quality)}
  {INTERP("رُصدت حالات قليلة من الأنماط الثابتة والقيم الشاذة (أقل من 5% من العينة). "
          "توصي المكتبة بمراجعتها يدوياً عبر الجدول التفصيلي في ملف Excel قبل اتخاذ أي "
          "قرار بالاستبعاد — فلا يُحذف أي مشارك آلياً.")}
</section>

<section class="card alt" id="rel">
  <h2><span class="chip">٥</span> الثبات Reliability</h2>
  {T(rel)}
  {FIG("reliability", "ألفا كرونباخ وأوميغا ماكدونالد لكل محور مقابل الحد الأدنى 0.70")}
  <h3>ارتباط الفقرة بالمجموع المصحح (محور جودة الخدمة)</h3>
  {T(an.results["reliability"]["item_total"]["جودة الخدمة"])}
  {INTERP(P.get("reliability", "") + " ويلاحظ أن حذف أي فقرة لا يرفع ألفا بشكل جوهري، "
          "ما يدعم الإبقاء على جميع الفقرات.")}
</section>

<section class="card alt2" id="valid">
  <h2><span class="chip">٦</span> الصدق Validity</h2>
  <h3>كفاية العينة وكروية المصفوفة</h3>
  {T(val["kmo_bartlett"])}
  {INTERP(P.get("validity", ""))}
  <h3>التحليل العاملي الاستكشافي (Varimax)</h3>
  {T(val["efa_loadings"])}
  {T(val["efa_variance"])}
  {FIG("scree_plot", "مخطط الجذور الكامنة مع محك كايزر (جذر كامن = 1)")}
  <h3>الصدق التمييزي</h3>
  <p>مصفوفة <strong>فورنيل-لاركر</strong> (الجذر التربيعي لـ AVE على القطر يجب أن يفوق
  ارتباطات المحور بغيره) ومؤشر <strong>HTMT</strong> (يفضل أن يقل عن 0.85):</p>
  {T(val["fornell_larcker"])}
  {T(val["htmt"])}
  {INTERP("تشبعت فقرات كل محور على عاملها النظري، وجاءت قيم HTMT أدنى بكثير من 0.85، "
          "كما فاق الجذر التربيعي لـ AVE الارتباطات البينية — وكلها أدلة متقاطعة على "
          "تمايز المحاور الثلاثة وصلاحية بنية الأداة.")}
</section>

<section class="card" id="tests">
  <h2><span class="chip">٧</span> الاختبارات الاستدلالية</h2>
  <p>تختار المكتبة الاختبار آلياً وفق فحص شابيرو-ويلك داخل كل مجموعة، وتُرفق
  <strong>حجم الأثر</strong> المناسب (Cohen's d، η²، ε²، rank-biserial r).</p>
  <h3>الفروق حسب الجنس</h3>
  {T(gt["الجنس"])}
  {FIG("box_gender", "توزيع درجات الرضا حسب الجنس")}
  {INTERP(P["groups"][0] if P.get("groups") else "")}
  <h3>الفروق حسب المستوى التعليمي</h3>
  {T(gt["المستوى التعليمي"])}
  {FIG("box_edu", "توزيع درجات الرضا حسب المستوى التعليمي")}
  {INTERP((P["groups"][1] if len(P.get("groups", [])) > 1 else "") +
          " وحيثما غابت الدلالة، تبقى أحجام الأثر الصغيرة مؤشراً على تجانس التقييم بين الفئات.")}
</section>

<section class="card alt" id="corr">
  <h2><span class="chip">٨</span> الارتباط والانحدار</h2>
  {FIG("correlation_heatmap", "مصفوفة ارتباط بيرسون بين درجات المحاور (ألوان Parula)")}
  {INTERP(P.get("correlation", ""))}
  <h3>الانحدار الخطي: التنبؤ بالرضا</h3>
  {T(reg["summary"])}
  {T(reg["coefficients"])}
  {INTERP(f"فسّر النموذج نحو {float(r2)*100:.0f}% من تباين الرضا (R² = {r2}). في هذه البيانات "
          "التجريبية المستقلة المحاور تبقى القدرة التفسيرية محدودة بطبيعة التوليد العشوائي؛ "
          "وفي البيانات الحقيقية يُتوقع أن تكون جودة الخدمة منبئاً قوياً بالرضا.")}
</section>

<section class="card alt2" id="text">
  <h2><span class="chip">٩</span> تحليل الإجابات المفتوحة</h2>
  <h3>أكثر الكلمات المفتاحية تكراراً</h3>
  {T(txt["keywords"].head(12))}
  <div class="figgrid">
    {FIG("keywords_notes", "الكلمات المفتاحية الأكثر تكراراً في الملاحظات")}
    {FIG("sentiment_notes", "توزيع المشاعر في الإجابات المفتوحة")}
  </div>
  <h3>توزيع المشاعر</h3>
  {T(txt["sentiment_summary"])}
  <h3>اقتباسات تمثيلية</h3>
  {"".join(f'<div class="note">«{q}»</div>' for q in txt["quotes"][:3])}
  {INTERP(txt["paragraph"] + " ويمكن تعميق هذا التحليل عبر تمرير دالة llm_callable لأي "
          "نموذج ذكاء اصطناعي (محلي للخصوصية أو سحابي) لاستخراج المواضيع وتكويد الإجابات.")}
</section>

<section class="card">
  <h2><span class="chip">١٠</span> حمّل المخرجات كاملة</h2>
  <div class="toc">
    <a href="downloads/report_ar.docx">📄 تقرير Word</a>
    <a href="downloads/results_ar.xlsx">📊 جداول Excel</a>
    <a href="downloads/results.json">🗂️ JSON</a>
    <a href="downloads/full_example_ar.ipynb">📓 الدفتر التطبيقي</a>
  </div>
</section>
</main>
"""
page("results.html", "النتائج الكاملة — ArabicSurveyAnalyzer", results_body, "results")

# ================================================================ concepts ==
CONCEPTS = [
    ("🎚️", "مقياس ليكرت Likert Scale",
     "سلم استجابة متدرج (ثلاثي/خماسي/سباعي) يقيس شدة الاتجاه نحو عبارة. تُحوَّل الإجابات "
     "النصية إلى أرقام، ويُفسَّر المتوسط وفق أثلاث المدى: منخفض، متوسط، مرتفع. القاعدة "
     "للخماسي: منخفض ≤ 2.33، متوسط ≤ 3.67، مرتفع أكبر من ذلك."),
    ("📏", "المتوسط والانحراف المعياري",
     "المتوسط يلخص اتجاه الاستجابة العام، والانحراف المعياري يقيس تشتتها حوله؛ انحراف "
     "صغير يعني إجماعاً، وكبير يعني تبايناً في الآراء يستحق تحليل الفروق بين الفئات."),
    ("🧮", "كرونباخ ألفا Cronbach's α",
     "أشهر مؤشرات الاتساق الداخلي: هل تقيس فقرات المحور الشيء نفسه؟ مقبول ≥ 0.70، "
     "جيد ≥ 0.80؛ وقيم تفوق 0.95 قد تشير إلى تكرار زائد بين الفقرات لا إلى جودة."),
    ("Ω", "أوميغا ماكدونالد McDonald's ω",
     "بديل حديث لألفا يُحسب من تشبعات نموذج عاملي أحادي، ولا يفترض تساوي تشبعات الفقرات "
     "(tau-equivalence)؛ لذا يوصى بإيراده بجانب ألفا في الدراسات المحكمة."),
    ("🧱", "الثبات المركب CR ومتوسط التباين المستخرج AVE",
     "مؤشرا نماذج القياس: CR ≥ 0.70 يدعم ثبات البناء، وAVE ≥ 0.50 يعني أن العامل يفسر "
     "نصف تباين فقراته على الأقل (الصدق التقاربي)."),
    ("🎯", "الصدق Validity",
     "هل تقيس الأداة ما صُممت لقياسه؟ يشمل صدق الاتساق الداخلي (ارتباط الفقرة بمحورها)، "
     "والصدق البنائي عبر التحليل العاملي، والتقاربي (AVE) والتمييزي (فورنيل-لاركر وHTMT)."),
    ("📐", "اختبار KMO",
     "مؤشر كفاية العينة للتحليل العاملي: قيمته بين 0 و1، ويُقبل من 0.60، ويُعد جيداً من "
     "0.70 وممتازاً من 0.90. القيم المنخفضة تعني أن الارتباطات الجزئية تفسد البنية العاملية."),
    ("⚪", "اختبار بارتليت للكروية",
     "يختبر فرضية أن مصفوفة الارتباط مصفوفة وحدة (لا علاقات بين الفقرات). دلالته "
     "(p < 0.05) شرط لازم قبل إجراء التحليل العاملي."),
    ("🧭", "التحليل العاملي الاستكشافي EFA",
     "يكشف الأبعاد الكامنة وراء الفقرات عبر التشبعات Loadings. يُحدد عدد العوامل بمحك "
     "كايزر (جذر كامن > 1) أو بمخطط Scree، ويُدوَّر الحل (Varimax) لتسهيل التفسير. "
     "التشبع المقبول عادة ≥ 0.40."),
    ("🔀", "فورنيل-لاركر وHTMT",
     "معياران للصدق التمييزي: في فورنيل-لاركر يجب أن يفوق جذر AVE للمحور ارتباطاته "
     "بالمحاور الأخرى؛ وفي HTMT تُقارن ارتباطات ما بين المحاور بما داخلها، ويُشترط < 0.85 "
     "(أو 0.90 بتساهل)."),
    ("⚖️", "المعلمي مقابل اللامعلمي",
     "الاختبارات المعلمية (t، ANOVA) تفترض اعتدالية التوزيع؛ عند انتهاكها (شابيرو-ويلك "
     "p < 0.05) تُستبدل بنظيراتها الرتبية: مان-ويتني وكروسكال-واليس. المكتبة تجري هذا "
     "الفحص والاختيار آلياً."),
    ("📊", "حجم الأثر Effect Size",
     "الدلالة الإحصائية لا تكفي؛ حجم الأثر يقيس أهمية الفرق عملياً: Cohen's d (صغير 0.2، "
     "متوسط 0.5، كبير 0.8)، وη² وε² لنسب التباين المفسر، وrank-biserial للاختبارات الرتبية."),
    ("🔗", "معاملات الارتباط",
     "بيرسون للعلاقات الخطية بين متغيرات كمية، سبيرمان وكندال للرتب أو عند انتهاك "
     "الاعتدالية. الإشارة تحدد الاتجاه والقيمة المطلقة تحدد القوة (قوي ≥ 0.5 عرفاً)."),
    ("📈", "الانحدار الخطي",
     "نمذجة متغير تابع (كالرضا) بدلالة منبئات (كجودة الخدمة والثقة): R² نسبة التباين "
     "المفسر، ومعاملات B تقيس أثر كل منبئ مع ثبات البقية، وتُختبر دلالتها بقيم t وp."),
    ("🧹", "الاستجابة غير الجادة Careless Responding",
     "أنماط تهدد صدق البيانات: التسطير الثابت Straightlining (إجابة واحدة لكل الفقرات)، "
     "تباين شبه معدوم، سرعة إجابة غير منطقية، وتناقضات منطقية. تُرصد كمؤشرات للمراجعة "
     "لا للحذف الآلي."),
    ("🛰️", "مسافة ماهالانوبس",
     "مقياس للشذوذ متعدد المتغيرات يراعي الارتباطات بين الفقرات؛ تُقارن بقاطع توزيع "
     "كاي تربيع (p < 0.001) لرصد المشاركين ذوي الأنماط الاستثنائية."),
    ("💬", "تحليل المشاعر المعجمي",
     "تصنيف النص اعتماداً على معجم كلمات موجبة وسالبة مع معالجة أدوات النفي (لا، لم، غير "
     "تقلب القطبية). سريع وشفاف ولا يحتاج إنترنت — ويُكمَّل بنماذج لغوية كبيرة عند الحاجة."),
    ("🤖", "الذكاء الاصطناعي في الاستبيانات",
     "يُستخدم قبل الجمع (تحسين الصياغة وكشف الأسئلة المزدوجة)، وأثناءه (رصد الإجابات "
     "الآلية)، وبعده (تكويد الإجابات المفتوحة وتلخيصها). مخرجاته احتمالية وتظل خاضعة "
     "لمراجعة الباحث، ويُفضل نموذج محلي للبيانات الحساسة."),
]

concepts_body = """
<header class="hero" style="padding:2.6rem 6vw 3rem">
  <h1>🎓 المفاهيم الإحصائية بلغة بسيطة</h1>
  <p class="tag">كل مفهوم تستخدمه المكتبة — ما معناه؟ ومتى يُقبل؟ وكيف يُفسَّر في تقريرك؟</p>
</header>
<main><section class="card"><div class="grid">
""" + "".join(
    f'<div class="feat"><div class="ic">{ic}</div><h4>{t}</h4><p>{d}</p></div>'
    for ic, t, d in CONCEPTS
) + """
</div></section>
<section class="card alt">
  <h2><span class="chip">📚</span> قراءات موصى بها</h2>
  <ul>
    <li>Flora, D. B. (2020). <em>Your Coefficient Alpha Is Probably Wrong…</em> — لماذا أوميغا؟</li>
    <li>Heiberger &amp; Robbins (2014). <em>Design of Diverging Stacked Bar Charts for Likert Scales</em> — أفضل تمثيل بصري لليكرت.</li>
    <li>Henseler, Ringle &amp; Sarstedt (2015) — مؤشر HTMT للصدق التمييزي.</li>
    <li>Schroeders et al. (2021) — كشف الاستجابات غير الجادة في بيانات الاستبيان.</li>
    <li>AAPOR (2024) — <em>LLMs and Survey Research</em>: الفرص والمحاذير.</li>
  </ul>
</section></main>
"""
page("concepts.html", "المفاهيم الإحصائية — ArabicSurveyAnalyzer", concepts_body, "concepts")

# ================================================================ notebook ==
nb_html_src = os.path.join(ROOT, "examples", "full_example_ar.html")
with open(nb_html_src, encoding="utf-8") as fh:
    nb_html = fh.read()

inject = """
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;700;800&display=swap" rel="stylesheet">
<style>
body { background: #FFFDF6 !important; }
.jp-RenderedMarkdown, .jp-RenderedMarkdown p, .jp-RenderedMarkdown li
  { direction: rtl; text-align: right; font-family: 'Tajawal', Tahoma, sans-serif !important; font-size: 1.04rem; }
.jp-RenderedMarkdown h1, .jp-RenderedMarkdown h2, .jp-RenderedMarkdown h3
  { direction: rtl; text-align: right; font-family: 'Tajawal', Tahoma, sans-serif !important; color: #1F3864; }
.jp-OutputArea-output pre { direction: rtl; text-align: right; font-family: 'Tajawal', Tahoma, sans-serif; }
.jp-Notebook { background: #FFFDF6 !important; }
#asa-back { position: fixed; bottom: 18px; left: 18px; z-index: 999;
  background: linear-gradient(135deg,#FFD54F,#FFB300); color: #fff; font-weight: 800;
  font-family: 'Tajawal', sans-serif; padding: .5rem 1.2rem; border-radius: 999px;
  box-shadow: 0 4px 14px rgba(0,0,0,.2); text-decoration: none; }
</style>
"""
nb_html = nb_html.replace("</head>", inject + "</head>")
nb_html = nb_html.replace("<body ", '<body data-asa="1" ', 1).replace(
    "</body>", '<a id="asa-back" href="index.html">⬅ العودة للموقع</a></body>')
with open(os.path.join(DOCS, "notebook.html"), "w", encoding="utf-8") as fh:
    fh.write(nb_html)
print("wrote notebook.html")

open(os.path.join(DOCS, ".nojekyll"), "w").close()
print("site build complete ->", DOCS)
