# -*- coding: utf-8 -*-
"""Full pipeline demo: survey.xlsx -> Word + Excel + JSON + charts."""

import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arabic_survey_analyzer import SurveyAnalyzer

HERE = os.path.dirname(os.path.abspath(__file__))

analyzer = SurveyAnalyzer(
    os.path.join(HERE, "survey.xlsx"),
    title="تقرير تحليل استبيان جودة الخدمة والرضا",
    researcher="د. مروان رودان",
)

analyzer.define_likert_scale(
    scale_type="5-point",
    mapping={
        "غير موافق بشدة": 1, "غير موافق": 2, "محايد": 3,
        "موافق": 4, "موافق بشدة": 5,
    },
)

analyzer.set_dimensions({
    "جودة الخدمة": ["Q1", "Q2", "Q3", "Q4"],
    "الرضا": ["Q5", "Q6", "Q7"],
    "الثقة": ["Q8", "Q9", "Q10"],
})

analyzer.set_demographics(["الجنس", "العمر", "المستوى التعليمي", "سنوات الخبرة"])

analyzer.run_all(
    group_vars=["الجنس", "المستوى التعليمي"],
    text_cols=["ملاحظات"],
    regression_dependent="الرضا",
)

paths = analyzer.export_all(os.path.join(HERE, "output"))

print("== Done ==")
for kind, p in paths.items():
    print(f"{kind:8s} -> {p}")
print(f"charts: {len(os.listdir(paths['charts']))} PNG files")
