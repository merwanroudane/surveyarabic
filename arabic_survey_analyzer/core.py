# -*- coding: utf-8 -*-
"""
SurveyAnalyzer -- the one-stop pipeline:

    from arabic_survey_analyzer import SurveyAnalyzer

    analyzer = SurveyAnalyzer("survey.xlsx")
    analyzer.define_likert_scale("5-point")
    analyzer.set_dimensions({"جودة الخدمة": ["Q1", "Q2"], ...})
    analyzer.run_all(group_vars=["الجنس"], text_cols=["ملاحظات"])
    analyzer.export_excel("النتائج.xlsx")
    analyzer.export_report("تقرير_الاستبيان.docx")
"""

import json
import os

import numpy as np
import pandas as pd

from . import (data_quality, descriptive, inferential, interpret, likert,
               reliability, text_analysis, validity, visualization)
from .arabic_report import build_report
from .data_io import read_survey
from .tables import export_excel as _export_excel


class SurveyAnalyzer:
    """End-to-end Arabic survey analysis."""

    def __init__(self, source, sheet_name=0, title="تقرير تحليل الاستبيان",
                 researcher=""):
        self.df = read_survey(source, sheet_name=sheet_name)
        self.title = title
        self.researcher = researcher
        self.dimensions = {}
        self.demographics = []
        self.text_columns = []
        self.mapping = likert.build_mapping("5-point")
        self.scale_min, self.scale_max = 1, 5
        self.scale_labels = likert.SCALE_LABELS[5]
        self.num_df = None
        self.scores = None
        self.results = {}      # tables / values per analysis step
        self.tables = {}       # flat {name: DataFrame} for Excel export
        self.charts = {}       # {section: [png paths]}
        self.paragraphs = {}   # generated Arabic narrative

    # ------------------------------------------------------------- set-up --
    def define_likert_scale(self, scale_type="5-point", mapping=None):
        self.mapping = likert.build_mapping(scale_type, mapping)
        points = int(scale_type.split("-")[0]) if "-" in scale_type else 5
        self.scale_min, self.scale_max = 1, points
        self.scale_labels = likert.SCALE_LABELS.get(points, likert.SCALE_LABELS[5])
        return self

    def set_dimensions(self, dimensions):
        missing = [it for items in dimensions.values() for it in items
                   if it not in self.df.columns]
        if missing:
            raise KeyError(f"أعمدة غير موجودة في البيانات: {missing}")
        self.dimensions = dict(dimensions)
        return self

    def set_demographics(self, columns):
        self.demographics = [c for c in columns if c in self.df.columns]
        return self

    def set_text_columns(self, columns):
        self.text_columns = [c for c in columns if c in self.df.columns]
        return self

    @property
    def items(self):
        return [it for items in self.dimensions.values() for it in items]

    def _ensure_numeric(self):
        if self.num_df is None:
            if not self.dimensions:
                raise RuntimeError("حدد المحاور أولاً عبر set_dimensions().")
            self.num_df = likert.to_numeric(self.df, self.items, self.mapping)
            self.scores = descriptive.dimension_scores(self.num_df, self.dimensions)
        return self.num_df

    # ------------------------------------------------------------- stages --
    def run_descriptive(self):
        num = self._ensure_numeric()
        overview = descriptive.sample_overview(self.df)
        demo = descriptive.demographics_tables(self.df, self.demographics)
        items_t = descriptive.item_statistics(num, self.items,
                                              scale_min=self.scale_min,
                                              scale_max=self.scale_max)
        dims_t = descriptive.dimension_statistics(num, self.dimensions,
                                                  scale_min=self.scale_min,
                                                  scale_max=self.scale_max)
        pct = descriptive.likert_percentages(num, self.items, self.scale_labels)

        self.results["descriptive"] = {"overview": overview, "demographics": demo,
                                       "items": items_t, "dimensions": dims_t,
                                       "percentages": pct}
        self.tables["نظرة عامة"] = overview
        for name, table in demo.items():
            self.tables[f"توزيع {name}"] = table
        self.tables["إحصاءات الفقرات"] = items_t
        self.tables["إحصاءات المحاور"] = dims_t
        self.paragraphs["dimensions"] = interpret.dimension_paragraph(
            dims_t, self.scale_min, self.scale_max)
        return items_t, dims_t

    def run_reliability(self):
        num = self._ensure_numeric()
        rel = reliability.reliability_table(num, self.dimensions)
        item_total = {dim: reliability.item_total_statistics(num[items])
                      for dim, items in self.dimensions.items()}
        self.results["reliability"] = {"summary": rel, "item_total": item_total}
        self.tables["الثبات"] = rel
        for dim, table in item_total.items():
            self.tables[f"ارتباط الفقرات {dim}"] = table
        self.paragraphs["reliability"] = interpret.reliability_paragraph(rel)
        return rel

    def run_validity(self, n_factors=None):
        num = self._ensure_numeric()
        out = {}
        out["item_dimension"] = validity.item_dimension_correlations(num, self.dimensions)
        try:
            kmo_table, kmo_value, bart_p = validity.kmo_bartlett(num, self.items)
            out["kmo_bartlett"] = kmo_table
            self.paragraphs["validity"] = interpret.validity_paragraph(kmo_value, bart_p)
            loadings, variance, eigenvalues = validity.efa(num, self.items,
                                                           n_factors=n_factors)
            out["efa_loadings"], out["efa_variance"] = loadings, variance
            out["eigenvalues"] = eigenvalues
        except Exception as exc:
            out["efa_error"] = str(exc)
        out["fornell_larcker"] = validity.fornell_larcker(num, self.dimensions)
        out["htmt"] = validity.htmt_matrix(num, self.dimensions)

        self.results["validity"] = out
        self.tables["صدق الاتساق الداخلي"] = out["item_dimension"]
        if "kmo_bartlett" in out:
            self.tables["KMO وبارتليت"] = out["kmo_bartlett"]
        if out.get("efa_loadings") is not None:
            self.tables["التشبعات العاملية"] = out["efa_loadings"]
            self.tables["التباين المفسر"] = out["efa_variance"]
        self.tables["فورنيل-لاركر"] = out["fornell_larcker"]
        self.tables["HTMT"] = out["htmt"]
        return out

    def run_group_tests(self, group_var, force=None):
        self._ensure_numeric()
        table = inferential.compare_groups(self.num_df, self.df[group_var],
                                           self.scores, force=force)
        self.results.setdefault("group_tests", {})[group_var] = table
        self.tables[f"الفروق حسب {group_var}"] = table
        self.paragraphs.setdefault("groups", []).append(
            interpret.group_tests_paragraph(table, group_var))
        return table

    def run_correlations(self, method="pearson"):
        self._ensure_numeric()
        r_mat, p_mat = inferential.correlation_matrix(self.scores, method=method)
        self.results["correlation"] = {"r": r_mat, "p": p_mat}
        shown = r_mat.copy()
        shown.insert(0, "المحور", shown.index)
        self.tables["مصفوفة الارتباط"] = shown.reset_index(drop=True)
        self.paragraphs["correlation"] = interpret.correlation_paragraph(r_mat, p_mat)
        return r_mat

    def run_regression(self, dependent, predictors=None):
        self._ensure_numeric()
        predictors = predictors or [d for d in self.dimensions if d != dependent]
        coef, summary = inferential.linear_regression(self.scores, dependent, predictors)
        self.results["regression"] = {"coefficients": coef, "summary": summary}
        self.tables["الانحدار - النموذج"] = summary
        self.tables["الانحدار - المعاملات"] = coef
        return coef, summary

    def run_data_quality(self):
        num = self._ensure_numeric()
        detail, summary = data_quality.quality_report(self.df, num, self.items,
                                                      self.text_columns)
        self.results["quality"] = {"detail": detail, "summary": summary}
        self.tables["جودة البيانات - ملخص"] = summary
        self.tables["جودة البيانات - تفصيلي"] = detail
        return summary

    def run_text_analysis(self, columns=None, llm_callable=None):
        cols = columns or self.text_columns
        out = text_analysis.analyze_open_text(self.df, cols, llm_callable=llm_callable)
        self.results["text"] = out
        for col, block in out.items():
            self.tables[f"كلمات مفتاحية {col}"] = block["keywords"]
            self.tables[f"مشاعر {col}"] = block["sentiment_summary"]
        return out

    # alias matching the original proposal API
    run_ai_open_text_analysis = run_text_analysis

    def run_all(self, group_vars=None, text_cols=None, regression_dependent=None):
        """Execute the complete pipeline in the right order."""
        if text_cols:
            self.set_text_columns(text_cols)
        self.run_descriptive()
        self.run_data_quality()
        self.run_reliability()
        self.run_validity()
        for gv in (group_vars or []):
            if gv in self.df.columns:
                self.run_group_tests(gv)
        self.run_correlations()
        if regression_dependent:
            self.run_regression(regression_dependent)
        if self.text_columns:
            self.run_text_analysis()
        return self.results

    # ------------------------------------------------------------- charts --
    def export_charts(self, out_dir="charts"):
        """Render every available chart to PNG; returns {section: [paths]}."""
        self._ensure_numeric()
        ch = {}
        desc = self.results.get("descriptive", {})
        if desc:
            ch["items"] = [
                visualization.likert_diverging_chart(desc["percentages"], out_dir),
                visualization.item_means_chart(desc["items"], out_dir,
                                               scale_max=self.scale_max),
            ]
            ch["dimensions"] = [
                visualization.dimension_means_chart(desc["dimensions"], out_dir,
                                                    scale_max=self.scale_max)]
            radar = visualization.dimensions_radar_chart(desc["dimensions"], out_dir,
                                                         scale_max=self.scale_max)
            if radar:
                ch["dimensions"].append(radar)
            ch["demographics"] = [
                visualization.demographic_chart(table, name, out_dir)
                for name, table in desc.get("demographics", {}).items()]
        if "reliability" in self.results:
            ch["reliability"] = [visualization.reliability_chart(
                self.results["reliability"]["summary"], out_dir)]
        val = self.results.get("validity", {})
        if val.get("eigenvalues"):
            ch["validity"] = [visualization.scree_plot(val["eigenvalues"], out_dir)]
        if "correlation" in self.results:
            ch["correlation"] = [visualization.correlation_heatmap(
                self.results["correlation"]["r"], out_dir)]
        for gv, table in self.results.get("group_tests", {}).items():
            if not table.empty:
                first_dim = table.iloc[0]["المتغير التابع"]
                ch.setdefault("groups", []).append(visualization.group_boxplot(
                    self.scores, self.df[gv], first_dim, out_dir,
                    name=f"box_{gv}", title=f"توزيع ({first_dim}) حسب {gv}"))
        for col, block in self.results.get("text", {}).items():
            kw = visualization.keywords_chart(block["keywords"], col, out_dir)
            sent = visualization.sentiment_chart(block["sentiment_summary"], col, out_dir)
            ch.setdefault("text", []).extend(p for p in (kw, sent) if p)
        self.charts = ch
        return ch

    # ------------------------------------------------------------ exports --
    def export_excel(self, path="نتائج_الاستبيان.xlsx"):
        return _export_excel(self.tables, path)

    def export_json(self, path="results.json"):
        def encode(obj):
            if isinstance(obj, pd.DataFrame):
                return obj.replace({np.nan: None}).to_dict(orient="records")
            if isinstance(obj, (np.integer,)):
                return int(obj)
            if isinstance(obj, (np.floating,)):
                return None if np.isnan(obj) else float(obj)
            if isinstance(obj, dict):
                return {str(k): encode(v) for k, v in obj.items()}
            if isinstance(obj, (list, tuple)):
                return [encode(v) for v in obj]
            return obj
        payload = encode(self.results)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2, default=str)
        return path

    def _report_blocks(self):
        """Translate results into the section blocks the Word builder expects."""
        r = self.results
        blocks = {}
        desc = r.get("descriptive", {})

        blocks["intro"] = [("p",
            "يعرض هذا التقرير نتائج التحليل الإحصائي لبيانات الاستبيان، وقد "
            "أُعد آلياً بواسطة مكتبة ArabicSurveyAnalyzer. يغطي التقرير وصف "
            "العينة، وفحص جودة البيانات، والتحليل الوصفي للفقرات والمحاور، "
            "ومؤشرات الثبات والصدق، والاختبارات الاستدلالية، إضافة إلى تحليل "
            "الإجابات المفتوحة.")]

        if desc:
            blocks["sample"] = [("t", desc["overview"])]
            for name, table in desc.get("demographics", {}).items():
                blocks["sample"] += [("h", f"توزيع أفراد العينة حسب {name}"),
                                     ("t", table)]
        if "quality" in r:
            blocks["quality"] = [
                ("p", "تم فحص جودة الاستجابات (الأنماط الثابتة، التباين المنخفض، "
                      "القيم المفقودة، القيم الشاذة متعددة المتغيرات، والإجابات "
                      "النصية الضعيفة). الجدول التالي يلخص النتائج، مع التأكيد "
                      "على عدم حذف أي مشارك آلياً قبل مراجعة الباحث."),
                ("t", r["quality"]["summary"])]
        if desc:
            blocks["descriptive"] = [("t", desc["items"])]
            blocks["dimensions"] = [("t", desc["dimensions"]),
                                    ("p", self.paragraphs.get("dimensions", ""))]
        if "reliability" in r:
            blocks["reliability"] = [("t", r["reliability"]["summary"]),
                                     ("p", self.paragraphs.get("reliability", ""))]
        val = r.get("validity", {})
        if val:
            blocks["validity"] = []
            if "kmo_bartlett" in val:
                blocks["validity"] += [("t", val["kmo_bartlett"]),
                                       ("p", self.paragraphs.get("validity", ""))]
            if val.get("efa_loadings") is not None:
                blocks["validity"] += [("h", "التحليل العاملي الاستكشافي"),
                                       ("t", val["efa_loadings"]),
                                       ("t", val["efa_variance"])]
            blocks["validity"] += [("h", "الصدق التمييزي (فورنيل-لاركر)"),
                                   ("t", val["fornell_larcker"]),
                                   ("h", "مؤشر HTMT"), ("t", val["htmt"])]
        gt = r.get("group_tests", {})
        if gt:
            blocks["inferential"] = []
            for i, (gv, table) in enumerate(gt.items()):
                blocks["inferential"] += [("h", f"الفروق حسب متغير ({gv})"),
                                          ("t", table)]
                paras = self.paragraphs.get("groups", [])
                if i < len(paras):
                    blocks["inferential"].append(("p", paras[i]))
        if "correlation" in r:
            shown = r["correlation"]["r"].copy()
            shown.insert(0, "المحور", shown.index)
            blocks["correlation"] = [("t", shown.reset_index(drop=True)),
                                     ("p", self.paragraphs.get("correlation", ""))]
        if "regression" in r:
            blocks.setdefault("correlation", []).extend([
                ("h", "نتائج الانحدار الخطي"),
                ("t", r["regression"]["summary"]),
                ("t", r["regression"]["coefficients"])])
        txt = r.get("text", {})
        if txt:
            blocks["text"] = []
            for col, block in txt.items():
                blocks["text"] += [("h", f"السؤال المفتوح: {col}"),
                                   ("p", block["paragraph"]),
                                   ("t", block["keywords"])]
                if block["quotes"]:
                    blocks["text"].append(("p", "اقتباسات تمثيلية: " + " | ".join(
                        f"«{q}»" for q in block["quotes"][:3])))
                if block.get("llm_analysis"):
                    blocks["text"] += [("h", "تحليل الذكاء الاصطناعي"),
                                       ("p", block["llm_analysis"])]

        if desc:
            recs = interpret.recommendations(desc["dimensions"],
                                             self.scale_min, self.scale_max)
            blocks["summary"] = [("p", self.paragraphs.get("dimensions", "")),
                                 ("h", "التوصيات")]
            blocks["summary"] += [("p", f"{i}. {rec}") for i, rec in enumerate(recs, 1)]
        return blocks

    def export_report(self, path="تقرير_الاستبيان.docx", charts_dir="charts"):
        """Generate the full Arabic Word report (charts rendered if needed)."""
        if not self.charts:
            self.export_charts(charts_dir)
        return build_report(self._report_blocks(), path, title=self.title,
                            researcher=self.researcher, charts=self.charts)

    def export_all(self, out_dir="output"):
        """Excel + Word + JSON + charts into ``out_dir``; returns paths."""
        os.makedirs(out_dir, exist_ok=True)
        charts_dir = os.path.join(out_dir, "charts")
        self.export_charts(charts_dir)
        paths = {
            "excel": self.export_excel(os.path.join(out_dir, "نتائج_الاستبيان.xlsx")),
            "word": self.export_report(os.path.join(out_dir, "تقرير_الاستبيان.docx"),
                                       charts_dir),
            "json": self.export_json(os.path.join(out_dir, "results.json")),
            "charts": charts_dir,
        }
        return paths
