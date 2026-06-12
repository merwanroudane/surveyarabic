# -*- coding: utf-8 -*-
"""Core unit tests:  python -m pytest tests -q"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arabic_survey_analyzer import (SurveyAnalyzer, agreement_level,
                                    cronbach_alpha, mcdonald_omega,
                                    parula_colors, resolve_colorscale)
from arabic_survey_analyzer.likert import build_mapping, to_numeric
from arabic_survey_analyzer.textutils import normalize_ar
from arabic_survey_analyzer.text_analysis import sentiment_score


@pytest.fixture
def survey_df():
    rng = np.random.default_rng(7)
    labels = ["غير موافق بشدة", "غير موافق", "محايد", "موافق", "موافق بشدة"]
    base = rng.integers(2, 5, size=120)
    data = {}
    for q in ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]:
        noisy = np.clip(base + rng.integers(-1, 2, 120), 1, 5)
        data[q] = [labels[v - 1] for v in noisy]
    data["الجنس"] = rng.choice(["ذكر", "أنثى"], 120)
    return pd.DataFrame(data)


def test_normalize_ar():
    assert normalize_ar("إستبيان") == normalize_ar("استبيان")
    assert normalize_ar("جودة") == normalize_ar("جوده")


def test_likert_conversion(survey_df):
    mapping = build_mapping("5-point")
    num = to_numeric(survey_df, ["Q1", "Q2"], mapping)
    assert num["Q1"].between(1, 5).all()
    assert num["Q1"].dtype.kind in "if"


def test_agreement_levels():
    assert agreement_level(4.2) == "مرتفع"
    assert agreement_level(3.0) == "متوسط"
    assert agreement_level(1.5) == "منخفض"


def test_cronbach_alpha_correlated(survey_df):
    mapping = build_mapping("5-point")
    num = to_numeric(survey_df, [f"Q{i}" for i in range(1, 7)], mapping)
    a = cronbach_alpha(num[[f"Q{i}" for i in range(1, 7)]])
    assert 0.5 < a <= 1.0  # items share a common base -> decent alpha


def test_omega_close_to_alpha(survey_df):
    mapping = build_mapping("5-point")
    items = [f"Q{i}" for i in range(1, 7)]
    num = to_numeric(survey_df, items, mapping)
    w = mcdonald_omega(num[items])
    assert 0.4 < w <= 1.0


def test_sentiment_lexicon():
    assert sentiment_score("الخدمة ممتازة والموظفون متعاونون") > 0
    assert sentiment_score("الخدمة سيئة والتأخير مزعج") < 0


def test_parula():
    cols = parula_colors(5)
    assert len(cols) == 5 and all(c.startswith("#") for c in cols)
    scale = resolve_colorscale("Parula", n=8)
    assert scale[0][0] == 0.0 and scale[-1][0] == 1.0


def test_full_pipeline(survey_df, tmp_path):
    analyzer = SurveyAnalyzer(survey_df)
    analyzer.define_likert_scale("5-point")
    analyzer.set_dimensions({"محور أ": ["Q1", "Q2", "Q3"],
                             "محور ب": ["Q4", "Q5", "Q6"]})
    analyzer.set_demographics(["الجنس"])
    analyzer.run_all(group_vars=["الجنس"])
    paths = analyzer.export_all(str(tmp_path))
    assert os.path.exists(paths["word"])
    assert os.path.exists(paths["excel"])
    assert os.path.exists(paths["json"])
    assert len(os.listdir(paths["charts"])) >= 5
