# -*- coding: utf-8 -*-
"""
Likert-scale handling: Arabic label presets (3/5/7-point), automatic
detection of textual answers, numeric conversion and verbal interpretation.
"""

import numpy as np
import pandas as pd

from .textutils import normalize_ar

# ---------------------------------------------------------------- presets --
SCALE_PRESETS = {
    "3-point": {"غير موافق": 1, "محايد": 2, "موافق": 3},
    "5-point": {
        "غير موافق بشدة": 1, "غير موافق جداً": 1, "غير موافق جدا": 1,
        "غير موافق": 2, "محايد": 3, "موافق": 4,
        "موافق بشدة": 5, "موافق جداً": 5, "موافق جدا": 5,
    },
    "7-point": {
        "غير موافق بشدة": 1, "غير موافق": 2, "غير موافق إلى حد ما": 3,
        "محايد": 4, "موافق إلى حد ما": 5, "موافق": 6, "موافق بشدة": 7,
    },
}

# canonical label per numeric value (used in charts / reports)
SCALE_LABELS = {
    3: {1: "غير موافق", 2: "محايد", 3: "موافق"},
    5: {1: "غير موافق بشدة", 2: "غير موافق", 3: "محايد",
        4: "موافق", 5: "موافق بشدة"},
    7: {1: "غير موافق بشدة", 2: "غير موافق", 3: "غير موافق إلى حد ما",
        4: "محايد", 5: "موافق إلى حد ما", 6: "موافق", 7: "موافق بشدة"},
}

LEVEL_NAMES = ["منخفض", "متوسط", "مرتفع"]


def build_mapping(scale_type="5-point", mapping=None):
    """Return a normalized-text -> number mapping for a Likert scale."""
    base = dict(mapping) if mapping else dict(SCALE_PRESETS[scale_type])
    return {normalize_ar(k): v for k, v in base.items()}


def detect_scale_points(series_or_df):
    """Guess the number of scale points (max observed integer value)."""
    vals = pd.unique(pd.DataFrame(series_or_df).to_numpy().ravel())
    nums = [v for v in vals if isinstance(v, (int, float, np.integer, np.floating))
            and not pd.isna(v)]
    if not nums:
        return 5
    hi = int(round(max(nums)))
    return hi if hi in (3, 5, 7) else (7 if hi > 5 else 5)


def to_numeric(df, items, mapping):
    """Convert Likert item columns to numeric using ``mapping`` (normalized).

    Numeric columns pass through unchanged; unmapped text becomes NaN.
    """
    out = df.copy()
    for col in items:
        s = out[col]
        if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
            converted = s.map(
                lambda v: mapping.get(normalize_ar(v)) if isinstance(v, str) else v)
            out[col] = pd.to_numeric(converted, errors="coerce")
        else:
            out[col] = pd.to_numeric(s, errors="coerce")
    return out


def agreement_level(mean, scale_min=1, scale_max=5, n_levels=3):
    """Map a mean score to an Arabic agreement level (default 3 levels)."""
    if pd.isna(mean):
        return ""
    width = (scale_max - scale_min) / n_levels
    idx = min(int((mean - scale_min) / width), n_levels - 1)
    if n_levels == 3:
        return LEVEL_NAMES[idx]
    names5 = ["منخفض جداً", "منخفض", "متوسط", "مرتفع", "مرتفع جداً"]
    return names5[idx] if n_levels == 5 else LEVEL_NAMES[min(idx, 2)]


def response_direction(mean, scale_min=1, scale_max=5):
    """Overall response direction: موافقة / حياد / عدم موافقة."""
    mid = (scale_min + scale_max) / 2
    third = (scale_max - scale_min) / 6
    if mean > mid + third / 2:
        return "اتجاه نحو الموافقة"
    if mean < mid - third / 2:
        return "اتجاه نحو عدم الموافقة"
    return "اتجاه محايد"
