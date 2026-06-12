# -*- coding: utf-8 -*-
"""
ArabicSurveyAnalyzer
====================
مكتبة Python ذكية لتحليل الاستبيانات باللغة العربية: تنظيف البيانات،
تحليل مقاييس Likert، الثبات والصدق، الاختبارات الاستدلالية، تحليل
الإجابات المفتوحة، رسوم بيانية بألوان Parula، وتقرير عربي أكاديمي كامل
بصيغة Word/Excel/JSON.

A smart Python library for analysing Arabic-language surveys: cleaning,
Likert analysis, reliability & validity, inferential tests, open-text
analysis, Parula-themed charts and a complete academic Arabic report.
"""

__version__ = "0.1.0"
__author__ = "Dr Merwan Roudane"

from .colors import (bluered_colors, matlab_jet_colors, parula_colors,
                     resolve_colorscale, sinha_colors, turbo_colors)
from .core import SurveyAnalyzer
from .data_io import read_survey
from .likert import SCALE_LABELS, SCALE_PRESETS, agreement_level
from .reliability import cronbach_alpha, mcdonald_omega

__all__ = [
    "SurveyAnalyzer", "read_survey", "cronbach_alpha", "mcdonald_omega",
    "agreement_level", "SCALE_PRESETS", "SCALE_LABELS",
    "parula_colors", "matlab_jet_colors", "turbo_colors", "bluered_colors",
    "sinha_colors", "resolve_colorscale",
]
