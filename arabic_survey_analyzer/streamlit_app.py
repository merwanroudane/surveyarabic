# -*- coding: utf-8 -*-
"""
Streamlit front-end:  streamlit run arabic_survey_analyzer/streamlit_app.py
"""

import os
import sys
import tempfile

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arabic_survey_analyzer import SurveyAnalyzer  # noqa: E402
from arabic_survey_analyzer.visualization import interactive_dimension_chart  # noqa: E402

st.set_page_config(page_title="محلل الاستبيانات العربية", page_icon="📊",
                   layout="wide")
st.markdown(
    """<style>
    .main * { direction: rtl; text-align: right; }
    .stDownloadButton button { width: 100%; }
    </style>""", unsafe_allow_html=True)

st.title("📊 محلل الاستبيانات العربية — ArabicSurveyAnalyzer")
st.caption("ارفع ملف الاستبيان، حدد المحاور، واحصل على تحليل وتقرير عربي كامل")

uploaded = st.file_uploader("ارفع ملف الاستبيان (Excel أو CSV)",
                            type=["xlsx", "xls", "csv"])
if not uploaded:
    st.info("⬆️ ابدأ برفع ملف البيانات")
    st.stop()

suffix = os.path.splitext(uploaded.name)[1]
with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
    tmp.write(uploaded.getbuffer())
    tmp_path = tmp.name

df = pd.read_excel(tmp_path) if suffix != ".csv" else pd.read_csv(tmp_path)
st.subheader("معاينة البيانات")
st.dataframe(df.head(10), use_container_width=True)

cols = list(df.columns)
with st.sidebar:
    st.header("⚙️ إعدادات التحليل")
    scale_type = st.selectbox("مقياس Likert", ["5-point", "3-point", "7-point"])
    demo_cols = st.multiselect("المتغيرات الديموغرافية", cols)
    text_cols = st.multiselect("الأسئلة المفتوحة", cols)
    group_vars = st.multiselect("متغيرات اختبارات الفروق", demo_cols or cols)
    st.markdown("---")
    st.subheader("المحاور")
    n_dims = st.number_input("عدد المحاور", 1, 10, 2)
    dimensions = {}
    used = set(demo_cols) | set(text_cols)
    for i in range(int(n_dims)):
        name = st.text_input(f"اسم المحور {i+1}", value=f"المحور {i+1}",
                             key=f"dim_name_{i}")
        items = st.multiselect(f"فقرات المحور {i+1}",
                               [c for c in cols if c not in used],
                               key=f"dim_items_{i}")
        if name and items:
            dimensions[name] = items

if not dimensions:
    st.warning("حدد محوراً واحداً على الأقل وفقراته من الشريط الجانبي")
    st.stop()

if st.button("🚀 تشغيل التحليل الشامل", type="primary", use_container_width=True):
    with st.spinner("جارٍ تنفيذ التحليل..."):
        analyzer = SurveyAnalyzer(df)
        analyzer.define_likert_scale(scale_type)
        analyzer.set_dimensions(dimensions)
        analyzer.set_demographics(demo_cols)
        analyzer.run_all(group_vars=group_vars, text_cols=text_cols)

        out_dir = tempfile.mkdtemp(prefix="survey_out_")
        paths = analyzer.export_all(out_dir)
        st.session_state["analyzer"] = analyzer
        st.session_state["paths"] = paths

if "analyzer" in st.session_state:
    analyzer = st.session_state["analyzer"]
    paths = st.session_state["paths"]
    desc = analyzer.results["descriptive"]

    tab_names = ["📋 الوصفي", "🎯 المحاور", "🛡️ الثبات والصدق",
                 "⚖️ الفروق", "💬 الإجابات المفتوحة", "🧹 جودة البيانات"]
    tabs = st.tabs(tab_names)

    with tabs[0]:
        st.subheader("نظرة عامة")
        st.dataframe(desc["overview"], use_container_width=True)
        st.subheader("إحصاءات الفقرات")
        st.dataframe(desc["items"], use_container_width=True)
        for name, table in desc.get("demographics", {}).items():
            st.subheader(f"توزيع {name}")
            st.dataframe(table, use_container_width=True)

    with tabs[1]:
        st.dataframe(desc["dimensions"], use_container_width=True)
        st.plotly_chart(interactive_dimension_chart(desc["dimensions"]),
                        use_container_width=True)
        st.info(analyzer.paragraphs.get("dimensions", ""))

    with tabs[2]:
        st.subheader("الثبات")
        st.dataframe(analyzer.results["reliability"]["summary"],
                     use_container_width=True)
        st.info(analyzer.paragraphs.get("reliability", ""))
        val = analyzer.results.get("validity", {})
        if "kmo_bartlett" in val:
            st.subheader("KMO وبارتليت")
            st.dataframe(val["kmo_bartlett"], use_container_width=True)
        if val.get("efa_loadings") is not None:
            st.subheader("التشبعات العاملية (EFA)")
            st.dataframe(val["efa_loadings"], use_container_width=True)

    with tabs[3]:
        for gv, table in analyzer.results.get("group_tests", {}).items():
            st.subheader(f"الفروق حسب {gv}")
            st.dataframe(table, use_container_width=True)
        for p in analyzer.paragraphs.get("groups", []):
            st.info(p)

    with tabs[4]:
        for col, block in analyzer.results.get("text", {}).items():
            st.subheader(col)
            st.write(block["paragraph"])
            c1, c2 = st.columns(2)
            c1.dataframe(block["keywords"], use_container_width=True)
            c2.dataframe(block["sentiment_summary"], use_container_width=True)
            if block["quotes"]:
                st.markdown("**اقتباسات تمثيلية:**")
                for q in block["quotes"][:3]:
                    st.markdown(f"> {q}")

    with tabs[5]:
        st.dataframe(analyzer.results["quality"]["summary"],
                     use_container_width=True)
        st.warning("⚠️ لا يُحذف أي مشارك تلقائياً — راجع الجدول التفصيلي في ملف Excel")

    st.markdown("---")
    st.subheader("⬇️ تحميل المخرجات")
    c1, c2, c3 = st.columns(3)
    with open(paths["word"], "rb") as fh:
        c1.download_button("📄 تقرير Word", fh.read(), "تقرير_الاستبيان.docx")
    with open(paths["excel"], "rb") as fh:
        c2.download_button("📊 جداول Excel", fh.read(), "نتائج_الاستبيان.xlsx")
    with open(paths["json"], "rb") as fh:
        c3.download_button("🗂️ نتائج JSON", fh.read(), "results.json")
