# -*- coding: utf-8 -*-
"""Reading survey files (Excel / CSV) with light cleaning on load."""

import os

import pandas as pd


def read_survey(path_or_df, sheet_name=0):
    """Load a survey from .xlsx / .xls / .csv or pass a DataFrame through.

    Column names are stripped of surrounding whitespace; fully empty rows
    and columns are dropped.
    """
    if isinstance(path_or_df, pd.DataFrame):
        df = path_or_df.copy()
    else:
        path = str(path_or_df)
        ext = os.path.splitext(path)[1].lower()
        if ext in (".xlsx", ".xls", ".xlsm"):
            df = pd.read_excel(path, sheet_name=sheet_name)
        elif ext == ".csv":
            try:
                df = pd.read_csv(path, encoding="utf-8-sig")
            except UnicodeDecodeError:
                df = pd.read_csv(path, encoding="cp1256")  # Arabic Windows
        else:
            raise ValueError(f"Unsupported file type: {ext} (use xlsx/csv)")

    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(axis=0, how="all").dropna(axis=1, how="all")
    df = df.reset_index(drop=True)

    # strip whitespace in object (text) columns
    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
            df[col] = df[col].replace("", pd.NA)
    return df
