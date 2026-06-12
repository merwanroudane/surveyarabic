# -*- coding: utf-8 -*-
"""
Styled Excel export: navy headers, zebra striping, borders, auto column
widths and right-to-left sheet view for Arabic tables.
"""

import numpy as np
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

_HEADER_FILL = PatternFill("solid", fgColor="1F3864")
_ZEBRA_FILL = PatternFill("solid", fgColor="EDF2FA")
_HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF", size=11)
_BODY_FONT = Font(name="Arial", size=10)
_THIN = Side(style="thin", color="B0B7C3")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _style_sheet(ws, df, rtl=True):
    ws.sheet_view.rightToLeft = rtl
    for j, col in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=j)
        cell.fill, cell.font = _HEADER_FILL, _HEADER_FONT
        cell.alignment, cell.border = _CENTER, _BORDER
        width = max(len(str(col)),
                    *(len(str(v)) for v in df[col].head(80))) if len(df) else len(str(col))
        ws.column_dimensions[get_column_letter(j)].width = min(max(width + 4, 12), 55)
    for i in range(2, len(df) + 2):
        for j in range(1, len(df.columns) + 1):
            cell = ws.cell(row=i, column=j)
            cell.font, cell.alignment, cell.border = _BODY_FONT, _CENTER, _BORDER
            if i % 2 == 0:
                cell.fill = _ZEBRA_FILL
            if isinstance(cell.value, float):
                cell.number_format = "0.000"
    ws.freeze_panes = "A2"


def export_excel(tables, path, rtl=True):
    """Write ``{sheet_name: DataFrame}`` to a styled .xlsx file.

    Sheet names are truncated to Excel's 31-character limit; NaN cells are
    left blank.
    """
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        used = set()
        for raw_name, df in tables.items():
            if df is None or (hasattr(df, "empty") and df.empty):
                continue
            name = str(raw_name)[:31] or "Sheet"
            base, k = name, 1
            while name in used:
                k += 1
                name = f"{base[:28]}_{k}"
            used.add(name)
            clean = df.replace({np.nan: None})
            clean.to_excel(writer, sheet_name=name, index=False)
            _style_sheet(writer.sheets[name], clean, rtl=rtl)
    return path
