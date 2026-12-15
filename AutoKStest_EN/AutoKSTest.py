#!/usr/bin/env python3
"""
AutoKSTest.py
=============
Filters an Excel table, groups the rows that share the same value in one
column and compares, with a Kolmogorov-Smirnov test, the distribution of
each group with that of the full data set (sigmoid curves + p-value).

Everything that depends on the data (sheet, columns, filters, groups, etc.)
is defined in config.ini, located next to this program.

Usage:
    python AutoKSTest.py -i data.xlsx [-o folder]
    python AutoKSTest.py -h
"""

import argparse
import configparser
import datetime
import re
import sys
import traceback
from pathlib import Path

import pandas as pd

TOL = 1e-9  # avoids floating-point issues when comparing percentages

LOG_LINES = []  # lines shown on the terminal; they also go to the log


def emit(text, error=False):
    """Shows a line on the terminal and keeps it for the log."""
    print(text, file=sys.stderr if error else sys.stdout)
    LOG_LINES.append(text)


# ----------------------------------------------------------------------
# Configuration utilities
# ----------------------------------------------------------------------
CONFIG = Path(__file__).resolve().parent / "config.ini"


def read_config(path=CONFIG):
    if not Path(path).exists():
        raise SystemExit(f"Configuration file not found: {path}")
    cfg = configparser.ConfigParser(
        interpolation=None,                      # allows '%' in values
        inline_comment_prefixes=(";", "#"),
    )
    cfg.optionxform = str                        # keeps the case of the keys
    cfg.read(path, encoding="utf-8")
    validate_config(cfg)
    return cfg


SECTIONS = {
    "file": {"sheet", "header_row"},
    "filters": None,          # free keys: one line per filter
    "representation": None,   # percentage and group_<name>
    "grouping": {"column", "min_rows", "up_to_column", "x_axis"},
}


def validate_config(cfg):
    """Prevents a misspelled section or key from being silently ignored."""
    for sec in cfg.sections():
        if sec not in SECTIONS:
            raise SystemExit(
                f"{CONFIG.name}: unknown section [{sec}]. "
                f"Valid sections: {', '.join('[' + s + ']' for s in SECTIONS)}. "
                f"Filters are written in [filters]: name = column operator value")
        allowed = SECTIONS[sec]
        for key in cfg.options(sec):
            if sec == "representation":
                ok = key == "percentage" or key.startswith("group_")
            else:
                ok = allowed is None or key in allowed
            if not ok:
                extra = {"output": " (the output folder is given with -o)",
                         "mode": " (representation is always applied to any of the groups)"}.get(key, "")
                raise SystemExit(f"{CONFIG.name}: unknown key \"{key}\" in [{sec}]{extra}")


def option_value(cfg, section, key):
    """Returns the text of an option, or None if it does not exist or is empty."""
    if not cfg.has_option(section, key):
        return None
    v = cfg.get(section, key).strip()
    return v or None


def to_number(text, section, key):
    try:
        return float(text.replace("%", "").replace(",", ".").strip())
    except ValueError:
        raise SystemExit(f"[{section}] {key}: \"{text}\" is not a number")


def parse_list(text):
    return [t.strip() for t in text.split(",") if t.strip()]


def check_columns(df, columns, section):
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SystemExit(
            f"[{section}] column(s) do not exist: {', '.join(missing)}\n"
            f"Available columns: {', '.join(df.columns)}"
        )


# ----------------------------------------------------------------------
# Reading the Excel file (without modifying the values)
# ----------------------------------------------------------------------
def read_excel(path, cfg):
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"Excel file not found: {path}")
    if path.suffix.lower() not in (".xlsx", ".xlsm"):
        raise SystemExit(f"-i: \"{path.name}\" is not an .xlsx or .xlsm file")
    try:
        xls = pd.ExcelFile(path)
    except Exception as e:  # damaged file or fake extension
        raise SystemExit(f"Cannot open \"{path.name}\" as an Excel file: {e}")

    sheets = xls.sheet_names
    sheet = option_value(cfg, "file", "sheet") or "1"
    if sheet.isdigit():
        if not 1 <= int(sheet) <= len(sheets):
            raise SystemExit(f"[file] sheet = {sheet}: the Excel file has {len(sheets)} sheet(s): {', '.join(sheets)}")
        sheet = int(sheet) - 1
    elif sheet not in sheets:
        raise SystemExit(f"[file] sheet = {sheet}: it does not exist. Sheets in the Excel file: {', '.join(sheets)}")
    row = option_value(cfg, "file", "header_row") or "1"
    return xls.parse(sheet, header=int(row) - 1)


# ----------------------------------------------------------------------
# Generic filters: one "name = column operator value" line per filter
# ----------------------------------------------------------------------
SYMBOL_OPS = ["==", "!=", ">=", "<=", "!~", ">", "<", "~"]
WORD_OPS = ["notin", "in", "between", "isnull", "notnull"]


def _find_column(df, text):
    """(column, rest): the longest column that `text` starts with."""
    text = text.strip()
    for col in sorted(df.columns, key=len, reverse=True):
        if text.lower().startswith(str(col).lower()):
            rest = text[len(str(col)):]
            if rest == "" or rest[0].isspace() or rest[0] in "=!<>~":
                return col, rest.strip()
    raise SystemExit(
        f"[filters] no column found at the start of \"{text}\".\n"
        f"Available columns: {', '.join(map(str, df.columns))}")


def _parse(df, expr):
    col, rest = _find_column(df, expr)
    for op in SYMBOL_OPS:
        if rest.startswith(op):
            return col, op, rest[len(op):].strip()
    for op in WORD_OPS:
        m = re.match(rf"^{op}(\s+|$)(.*)$", rest, flags=re.IGNORECASE)
        if m:
            return col, op, m.group(2).strip()
    raise SystemExit(f"[filters] unrecognized operator in \"{expr}\"")


def _num(text, expr):
    try:
        return float(text.replace(",", "."))
    except ValueError:
        raise SystemExit(f"[filters] \"{text}\" is not a number (in \"{expr}\")")


def filter_mask(df, expr):
    """Boolean mask for a "column operator value" filter.
    !=, !~ and notin keep empty cells; the other operators discard them."""
    col, op, v = _parse(df, expr)
    s = df[col]

    if op == "isnull":
        return s.isna()
    if op == "notnull":
        return s.notna()
    if op in ("~", "!~"):
        m = s.astype(str).str.contains(v, regex=False) & s.notna()
        return m if op == "~" else ~m
    if op in ("in", "notin"):
        items = [x.strip() for x in v.split(",") if x.strip()]
        if pd.api.types.is_numeric_dtype(s):
            items = [_num(x, expr) for x in items]
        m = s.isin(items)
        return m if op == "in" else ~m
    if op == "between":
        parts = [x.strip() for x in v.split(",")]
        if len(parts) != 2:
            raise SystemExit(f"[filters] between needs two values: \"{expr}\"")
        return s.between(_num(parts[0], expr), _num(parts[1], expr))

    # comparisons: numeric if the value is a number and the column is numeric
    # (or mixed, such as numbers and text: non-numeric text does not match)
    if pd.api.types.is_numeric_dtype(s):
        v = _num(v, expr)
    elif s.dtype == object:
        try:
            v = float(v.replace(",", "."))
            s = pd.to_numeric(s, errors="coerce")
        except ValueError:
            pass
    if op == "==":
        return s == v
    if op == "!=":
        return s != v
    if op == ">":
        return s > v
    if op == ">=":
        return s >= v
    if op == "<":
        return s < v
    return s <= v


def warn_if_empty(df_original, columns, context):
    """Warning (on stderr) if a column used in a filter is completely empty."""
    for c in columns:
        if df_original[c].isna().all():
            emit(f"Warning: column \"{c}\" is completely empty in the Excel file ({context}).", error=True)


def apply_filters(df, cfg):
    """Applies all the filters in [filters], in order."""
    if not cfg.has_section("filters"):
        return df
    original = df
    for key in cfg.options("filters"):
        expr = option_value(cfg, "filters", key)
        if expr is not None:
            warn_if_empty(original, [_parse(original, expr)[0]], f"filter \"{expr}\"")
            df = df[filter_mask(df, expr)]
    return df


def apply_representation(df, cfg, df_original=None):
    pct = option_value(cfg, "representation", "percentage")
    if pct is None:
        return None
    threshold = to_number(pct, "representation", "percentage") / 100
    if not 0 <= threshold <= 1:
        raise SystemExit("[representation] percentage must be between 0 and 100")

    groups = {
        k[len("group_"):]: parse_list(cfg.get("representation", k))
        for k in cfg.options("representation")
        if k.startswith("group_") and option_value(cfg, "representation", k)
    }
    if not groups:
        raise SystemExit("[representation] define at least one group: group_name = col1, col2...")

    meets = []
    for name, cols in groups.items():
        check_columns(df, cols, f"representation / group_{name}")
        warn_if_empty(df if df_original is None else df_original, cols, f"representation, group_{name}")
        meets.append(df[cols].notna().sum(axis=1) / len(cols) >= threshold - TOL)
    # The pdm is kept if it reaches the minimum in ANY of the groups. The % is
    # strict (no rounding): with 70%, 3 of 4 samples reach it, 2 of 3 do not.
    return df[pd.concat(meets, axis=1).any(axis=1)]


# ----------------------------------------------------------------------
# Step 2: groups of identical rows in one column -> side-by-side tables
# ----------------------------------------------------------------------
MAX_EXCEL_COLUMNS = 16384


def rank_table(df_original, n_cols):
    """First table of the Excel file: the non-null values of the `up_to_column`
    column of the UNfiltered Excel file, sorted from smallest to largest, with
    their rank (1..N, ordinal) and the ratio rank/N."""
    name = df_original.columns[n_cols - 1]
    try:
        values = df_original[name].dropna().sort_values(kind="stable").reset_index(drop=True)
    except TypeError:
        raise SystemExit(f"[grouping] column \"{name}\" mixes numbers and text and cannot be sorted")
    n = len(values)
    rank = pd.Series(range(1, n + 1))
    return pd.DataFrame({name: values, "rank": rank, "rank/N": rank / n})


def prepare_groups(df, cfg, df_original):
    """Returns None if the step is not configured; if it is, returns
    (rank_table, list_of_tables, column, minimum, last_column_name). Each table
    in the list holds the rows of one value repeated >= min_rows times, with the
    columns from A up to `up_to_column`. `df_original` is the unfiltered Excel."""
    col = option_value(cfg, "grouping", "column")
    if col is None:
        return None
    check_columns(df, [col], "grouping")

    minimum = to_number(option_value(cfg, "grouping", "min_rows") or "2", "grouping", "min_rows")
    if minimum != int(minimum) or minimum < 2:
        raise SystemExit("[grouping] min_rows must be an integer >= 2")
    minimum = int(minimum)

    name = option_value(cfg, "grouping", "up_to_column")
    if name is None:
        raise SystemExit("[grouping] up_to_column is missing (column name, e.g. H4noFA_8h.y)")
    check_columns(df, [name], "grouping / up_to_column")
    n_cols = list(df.columns).index(name) + 1  # position of that column (the 1st is A)

    rank = rank_table(df_original, n_cols)

    # Only pdms with a value in up_to_column count (and are copied): this way,
    # the number of rows in each group = number of values in the red sigmoid
    # = n of the KS test, and min_rows applies to that same number.
    # (value_counts ignores empty cells in `col`: two empty cells do not count
    # as identical.)
    with_value = df[df[name].notna()]
    counts = with_value[col].map(with_value[col].value_counts())
    repeated = with_value[counts >= minimum]
    # Each grouped table is sorted from smallest to largest by its last column
    # (up_to_column): the 1st row is rank 1, the 2nd rank 2, and so on.
    tables = [g.iloc[:, :n_cols].sort_values(by=name, kind="stable")
              for _, g in repeated.groupby(col, sort=False)]

    # Per group: n_cols of table + 2 of chart data + 2 empty columns
    total_width = rank.shape[1] + len(tables) * (n_cols + 4)
    if total_width > MAX_EXCEL_COLUMNS:
        raise SystemExit(
            f"With {len(tables)} groups of {n_cols} columns, the Excel file would need "
            f"{total_width} columns (maximum {MAX_EXCEL_COLUMNS}). "
            f"Increase min_rows or reduce up_to_column."
        )
    return rank, tables, col, minimum, name


def save_side_by_side(tables, path, sheet="sigmoids", start_row=0):
    """Writes each table in the same sheet, side by side, all starting at row
    `start_row` (0 = Excel row 1) and with two empty columns between them."""
    start = 0
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="overlay") as w:
        for table in tables:
            table.to_excel(w, sheet_name=sheet, index=False, startrow=start_row, startcol=start)
            start += table.shape[1] + 2


# ----------------------------------------------------------------------
# Step 3: one native Excel chart per grouped table, above its table
# ----------------------------------------------------------------------
# The chart occupies Excel rows 1-21; row 22 holds the title of each table and
# the Step 2 tables start at row 23 when there are charts.
# No new sheet is created: the data for the red line (its rank and its own
# rank/N) go immediately after the last column of each table, in the next two
# columns. A separate sorted up_to_column column is not needed: the table is
# already sorted, so it is the same column.
# Traditional format: white background, no gridlines inside the chart, axes
# with their values (more intermediate tick marks, with clean steps), Y axis
# fully on the left and X axis at the bottom, smoothed lines, title with just
# the group name above the chart, legend outside on the right, and axis names
# well separated from the axis values. X axes determined by the group, not by
# the overall data.
# As these are native charts, the format can be changed in Excel, but running
# the program again regenerates the file and those manual changes are lost.
TABLE_START_ROW_WITH_CHARTS = 22  # 0 = row 1; 22 -> Excel row 23

# Chart size in cm (it fits in rows 1-21: about 11 cm tall)
CHART_WIDTH_CM = 18
CHART_HEIGHT_CM = 9.5


def _nice_step(span, target=4):
    """Clean step (1, 2, 5 or 10 times a power of 10) for the tick marks
    of an axis, with about `target` intermediate tick marks."""
    import math

    if span <= 0:
        return 1
    raw = span / target
    magnitude = 10 ** math.floor(math.log10(raw))
    normalized = raw / magnitude
    if normalized < 1.5:
        step = 1
    elif normalized < 3.5:
        step = 2
    elif normalized < 7.5:
        step = 5
    else:
        step = 10
    return step * magnitude


def _xy_series(ws, col_x, col_y, first_row, last_row, title, color):
    """One XY (scatter) series of a native Excel chart, with no markers
    and a smoothed line."""
    from openpyxl.chart import Reference, Series

    series = Series(
        Reference(ws, min_col=col_y, min_row=first_row, max_row=last_row),
        Reference(ws, min_col=col_x, min_row=first_row, max_row=last_row),
        title=title,
    )
    series.graphicalProperties.line.solidFill = color
    series.smooth = True
    series.marker.symbol = "none"
    return series


def _manual(x, y, w=None, h=None, inner=False):
    """Manual position (fractions of the chart size, from its top-left
    corner) of a chart element."""
    from openpyxl.chart.layout import Layout, ManualLayout

    return Layout(manualLayout=ManualLayout(
        layoutTarget="inner" if inner else None,
        xMode="edge", yMode="edge", x=x, y=y, w=w, h=h))


def _style_chart(chart, x_text="", y_text="rank/N"):
    """Traditional format: white background, no gridlines, black axes
    with outward tick marks.
    Note: openpyxl puts both axes at axPos "l" by default; in Excel the
    X axis must be at "b" (bottom) and the Y axis at "l" (left),
    otherwise Excel does not draw the axes or their values. The correct
    attribute for the axis line is spPr, not graphical_properties.

    Chart layout (fractions of the width and height):
      - title: centered, in the top strip (0 - 0.12), outside the plot
        area (overlay=False);
      - plot area (INNER, only the curve zone): x 0.13-0.65,
        y 0.19-0.77; its axis values stay outside that rectangle;
      - X axis name: bottom band (y = 0.88), well below the axis values
        (which end around y = 0.83);
      - Y axis name: left band (x = 0.01), to the left of the axis values
        (which occupy x = 0.07-0.13);
      - legend: outside, on the right (x 0.68-0.99), not touching the
        plot area."""
    from openpyxl.chart.shapes import GraphicalProperties
    from openpyxl.drawing.line import LineProperties
    from openpyxl.drawing.text import CharacterProperties

    chart.scatterStyle = "smoothMarker"

    # Plot area: the INNER part (without axis values or names) fixed;
    # around it there is room for the title, values and axis names.
    chart.layout = _manual(0.13, 0.19, 0.52, 0.58, inner=True)

    # Title above the chart, never on top of the curves
    chart.title.overlay = False
    # Highlighted title: black box with a light grey background and large bold text
    chart.title.spPr = GraphicalProperties(
        solidFill="F2F2F2", ln=LineProperties(solidFill="000000", w=19050))
    for paragraph in chart.title.tx.rich.p:
        for run in paragraph.r:
            run.rPr = CharacterProperties(sz=1600, b=True, solidFill="000000")

    # Legend outside, on the right
    chart.legend.position = "r"
    chart.legend.overlay = False
    chart.legend.layout = _manual(0.68, 0.34, 0.31, 0.20)

    # Axis names: manual position, far from the axis values.
    # Approximate position of the centered text relative to the plot area
    # (approx. 0.014 of the width per character; approx. 0.03 of the height
    # per character vertically).
    x_width = len(x_text) * 0.0145
    x_centre = 0.13 + 0.52 / 2
    chart.x_axis.title.overlay = False
    chart.x_axis.title.layout = _manual(max(0.0, x_centre - x_width / 2), 0.88)

    y_height = len(y_text) * 0.034
    y_centre = 0.19 + 0.58 / 2
    chart.y_axis.title.overlay = False
    chart.y_axis.title.layout = _manual(0.01, max(0.0, y_centre - y_height / 2))

    chart.x_axis.axPos = "b"
    chart.y_axis.axPos = "l"
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.crosses = "min"
    chart.y_axis.crosses = "min"
    for axis in (chart.x_axis, chart.y_axis):
        axis.spPr = GraphicalProperties(
            ln=LineProperties(solidFill="000000", w=12700))
        axis.majorTickMark = "out"
        axis.minorTickMark = "none"
        axis.tickLblPos = "nextTo"
        axis.majorGridlines = None


def save_side_by_side_with_charts(rank, tables, col, up_to, path, sheet="sigmoids", global_x_axis=True):
    """Like save_side_by_side, but with one native Excel chart above each
    grouped table (the 1st table, the rank table, has no chart: it is the
    black reference). Immediately after the last column of each table
    (up_to_column, the one the chart uses) there are two columns with the
    red-line data: its rank and its own rank/N, with the header in the same
    format as the other headers. No new sheet is created.
    Returns (n_charts, without_value)."""
    import pandas as pd
    from copy import copy
    from openpyxl import load_workbook
    from openpyxl.chart import ScatterChart
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Alignment, Font
    from scipy.stats import ks_2samp

    table_row = TABLE_START_ROW_WITH_CHARTS  # 0 = row 1; 22 -> row 23
    data_row = table_row + 1  # Excel row 24
    n_cols = tables[0].shape[1] if tables else rank.shape[1]

    # Write the tables leaving room for the 2 chart columns:
    # per group, n_cols of table + 2 of data + 2 empty (25 columns).
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="overlay") as w:
        rank.to_excel(w, sheet_name=sheet, index=False, startrow=table_row, startcol=0)
        start_col = rank.shape[1] + 2  # 0 = column A; 1st grouped table in F
        for table in tables:
            table.to_excel(w, sheet_name=sheet, index=False, startrow=table_row, startcol=start_col)
            start_col += n_cols + 4
    wb = load_workbook(path)
    ws = wb[sheet]

    # Header format of the tables (the one pandas applies): copied as is
    # to the last two columns, so that they are all identical.
    header = ws.cell(row=table_row + 1, column=1)

    # Common X axis: range of ALL the values (rank table) with a 10% margin
    import math
    gmin, gmax = float(rank[up_to].min()), float(rank[up_to].max())
    g_margin = 0.1 * (gmax - gmin) if gmax > gmin else 1.0
    global_axis = (math.floor(gmin - g_margin), math.ceil(gmax + g_margin))

    start_col = rank.shape[1] + 2
    without_value = []
    for table in tables:
        q_val = table[col].iloc[0]
        values = table[up_to].dropna().sort_values(kind="stable").reset_index(drop=True)
        n = len(values)
        if n == 0:
            without_value.append(q_val)

        # Red-line data, immediately after the last column of the table
        # (up_to_column), in the same header row. The table is already
        # sorted, so its last column IS the sorted column: the X of the
        # red line is that column, not a copy.
        aux_r_col = start_col + n_cols      # 0 = column A
        aux_y_col = aux_r_col + 1
        for column, text in ((aux_r_col + 1, "rank"), (aux_y_col + 1, "rank/N group")):
            cell = ws.cell(row=table_row + 1, column=column, value=text)
            cell.font = copy(header.font)
            cell.fill = copy(header.fill)
            cell.alignment = copy(header.alignment)
            cell.border = copy(header.border)
        for i, v in enumerate(values):
            ws.cell(row=data_row + 1 + i, column=aux_r_col + 1, value=i + 1)
            ws.cell(row=data_row + 1 + i, column=aux_y_col + 1, value=(i + 1) / n)

        # Table title in Excel row 22 (immediately above the header),
        # merged across the whole table + its 2 columns. It ends with the
        # p-value of the two-sample Kolmogorov-Smirnov test between the
        # two chart curves (black = all, red = the group). The cell holds
        # the p-value as a NUMBER; the title text is provided by its number
        # format, so it looks integrated but can be used in formulas
        # (=F22 returns the p-value).
        ws.merge_cells(start_row=table_row, start_column=start_col + 1,
                       end_row=table_row, end_column=start_col + n_cols + 2)
        title_text = f"{col} = {q_val} · n = {len(table)}"
        cell = ws.cell(row=table_row, column=start_col + 1)
        if n >= 1:
            p_ks = float(ks_2samp(rank[up_to].to_numpy(), values.to_numpy()).pvalue)
            prefix = (title_text + " · KS p-value = ").replace('"', "'")
            cell.value = p_ks
            # p < 0.0001 in scientific notation; otherwise 4 decimal places
            cell.number_format = f'[<0.0001]"{prefix}"0.00E+00;"{prefix}"0.0000'
        else:
            cell.value = title_text  # with no values there is no test
        cell.font = Font(bold=True, size=12)
        cell.alignment = Alignment(horizontal="center", vertical="center")

        chart = ScatterChart()
        chart.title = f"{col} = {q_val}"
        chart.x_axis.title = up_to
        chart.y_axis.title = "rank/N"
        # X axes determined by the red line (the group), not by the black
        # one: its minimum and maximum, with a 10% margin on each side,
        # rounded to integers so the tick marks are clean.
        if global_x_axis:
            chart.x_axis.scaling.min, chart.x_axis.scaling.max = global_axis
        elif n >= 2:
            vmin, vmax = float(values.min()), float(values.max())
            margin = 0.1 * (vmax - vmin) if vmax > vmin else 1.0
            chart.x_axis.scaling.min = math.floor(vmin - margin)
            chart.x_axis.scaling.max = math.ceil(vmax + margin)
        elif n == 1:
            v = float(values.iloc[0])
            chart.x_axis.scaling.min = math.floor(v - 1.0)
            chart.x_axis.scaling.max = math.ceil(v + 1.0)
        else:
            chart.x_axis.scaling.min = math.floor(float(rank[up_to].min()))
            chart.x_axis.scaling.max = math.ceil(float(rank[up_to].max()))
        chart.x_axis.majorUnit = _nice_step(
            chart.x_axis.scaling.max - chart.x_axis.scaling.min)
        chart.y_axis.scaling.min = 0
        chart.y_axis.scaling.max = 1
        chart.y_axis.majorUnit = _nice_step(1)
        chart.width = CHART_WIDTH_CM
        chart.height = CHART_HEIGHT_CM
        _style_chart(chart, x_text=up_to, y_text="rank/N")
        # Line for all values: rank table (column A vs column C), in black
        chart.series.append(_xy_series(
            ws, 1, 3, data_row + 1, data_row + len(rank),
            f"All (N={len(rank)})", "000000"))
        # Red line: X = last column of the table, Y = rank/N of the group
        if n >= 1:
            chart.series.append(_xy_series(
                ws, start_col + n_cols, aux_y_col + 1, data_row + 1, data_row + n,
                f"{col} = {q_val} (n={n})", "C00000"))
        # Chart centered over its table, in the same rows (1-21): the table
        # plus its 2 chart columns are 23 columns wide and the chart is
        # 18 cm wide (about 10-11 columns), so it is shifted 6 columns to
        # the right of the start of the table.
        anchor_col = start_col + 6
        ws.add_chart(chart, f"{get_column_letter(anchor_col + 1)}1")
        start_col += n_cols + 4
    wb.save(path)
    return len(tables), without_value


def filtered_sheet_name(input_path):
    """Name of the 1st sheet: the input file name + _filtered (Excel limits
    sheet names to 31 characters and forbids []:*?/\\)."""
    suffix = "_filtered"
    base = re.sub(r"[\[\]:*?/\\]", "_", Path(input_path).stem)
    return base[:31 - len(suffix)] + suffix


def save_filtered(df, path, sheet):
    """Creates the output Excel file with the filtered rows in its 1st sheet."""
    df.to_excel(path, sheet_name=sheet, index=False)


HELP_TEXT = f"""\
Configuration: {CONFIG}
(always the config.ini located next to the program). A section or line is only
applied if it has a value; to disable it, delete it or comment it out with ; or #.

  [file]            sheet = sheet number (1 = the first) or its name
                    header_row = row with the column names (default 1)

  [filters]         one line per filter:   name = column operator value
                    Operators:
                      ==  !=  >  >=  <  <=   comparison (number or text)
                      ~   !~                 contains / does not contain (case-sensitive)
                      in  notin              is / is not in a list "a,b,c"
                      between                inclusive range: "x between 1,5"
                      isnull  notnull        empty / non-empty cell
                    !=, !~ and notin keep empty cells; the rest discard them.
                    Column names may contain spaces.

  [representation]  minimum percentage representation of a pdm in the sample groups:
                    in each group, the % of its samples (columns) in which the pdm
                    has a value. The pdm is kept if it reaches the minimum in ANY of
                    the groups (fixed). The % is strict, with no rounding: with 70%,
                    3 of 4 samples (75%) reach it, but 2 of 3 (66.7%) do not.
                      percentage = 0-100 (70 or 70% are both accepted)
                      group_<name> = columns (samples) of the group, comma-separated

  [grouping]        (optional) generates the "sigmoids" sheet
                      column = column in which identical values are looked for
                      min_rows = minimum number of pdms with the same value in `column`
                                 AND with a value in up_to_column (integer >= 2). Only
                                 those pdms form the group: number of rows in the group
                                 = number of sigmoid values = n of the test
                      up_to_column = NAME of the column (as in the header): the columns
                                     from the first one up to it are copied
                      x_axis = global (default): all charts with the same X axis, the
                               range of all the values, and the black line looks
                               identical in all of them |
                               group: the X axis of each chart is adjusted to the
                               range of its group

"sigmoids" sheet: 1st table = non-null values of up_to_column from the UNfiltered
Excel file, sorted, with rank (1..N) and rank/N. Then one table per group (pdms
with the same value in `column`), sorted by up_to_column, with its chart above it:
black line = all values, red line = the group. With x_axis = global (the default)
all charts share the same X axis and the black line is identical in all of them.
The title of each table ends with the KS p-value (two-sample Kolmogorov-Smirnov
test between the two curves).

Output (always): ONE Excel file, <input>_filtered.xlsx, in the current folder
(the folder from which the program is run, which is not necessarily the program
folder) or in the one given with -o (created if it does not exist), with the
<input>_filtered sheet (rows that pass the filters) and, if there is a [grouping]
section, the sigmoids sheet.
Log: <input>_filtered.log, in the same folder; each run is appended with its date,
the full path of the output file, the configuration used and what was shown on
the terminal (including errors).
"""


def filters_summary(cfg):
    """The filters used, in a single line, to show them on the terminal."""
    used = []
    if cfg.has_section("filters"):
        used += [option_value(cfg, "filters", k) for k in cfg.options("filters") if option_value(cfg, "filters", k)]
    pct = option_value(cfg, "representation", "percentage")
    if pct:
        used.append(f"representation {pct.replace('%', '')}%")
    return " | ".join(used) or "none"


def main():
    ap = argparse.ArgumentParser(
        prog="AutoKSTest.py",
        description="Filters an Excel file, groups rows by one column and compares each\n"
                    "group with the full data set using a Kolmogorov-Smirnov test.",
        epilog=HELP_TEXT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("-i", "--input", required=True, metavar="EXCEL",
                    help="input Excel file (.xlsx or .xlsm)")
    ap.add_argument("-o", "--output", metavar="FOLDER", default=".",
                    help="folder where the output Excel file is saved "
                         "(optional; by default, the current folder)")
    args = ap.parse_args()

    folder = Path(args.output)
    if folder.exists() and not folder.is_dir():
        raise SystemExit(f"-o: \"{folder}\" exists and is not a folder")
    destination = folder / f"{Path(args.input).stem}_filtered.xlsx"

    start = datetime.datetime.now()
    status = "OK"
    try:
        run(args, folder, destination)
    except SystemExit as e:
        if e.code not in (None, 0):
            status = f"ERROR: {e.code}"
        raise
    except Exception:
        status = "Unexpected ERROR:\n" + traceback.format_exc()
        raise
    finally:
        write_log(folder, destination, args, start, status)


def write_log(folder, destination, args, start, status):
    """Appends this run to the log (<input>_filtered.log, next to the output
    Excel file): date, files, configuration used and what was shown on the
    terminal."""
    try:
        config = [line.strip() for line in CONFIG.read_text(encoding="utf-8").splitlines()
                  if line.strip() and not line.strip().startswith((";", "#"))]
        lines = [f"===== {start:%Y-%m-%d %H:%M:%S} =====",
                 f"Input: {args.input}",
                 f"Output: {Path(destination).resolve()}",
                 f"Configuration ({CONFIG}):"]
        lines += [f"  {line}" for line in config]
        lines += ["Terminal:"] + [f"  {line}" for line in LOG_LINES]
        lines += [f"Status: {status}", ""]
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / f"{Path(args.input).stem}_filtered.log", "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        pass  # the log must never hide the real error


def run(args, folder, destination):
    cfg = read_config()
    df_original = read_excel(args.input, cfg)

    df = apply_filters(df_original, cfg)
    filtered = apply_representation(df, cfg, df_original)
    if filtered is not None:
        df = filtered

    rep = prepare_groups(df, cfg, df_original)  # validates [grouping] before writing anything
    x_axis = (option_value(cfg, "grouping", "x_axis") or "global").lower()
    if rep is not None and x_axis not in ("global", "group"):
        raise SystemExit("[grouping] x_axis must be \"global\" or \"group\"")

    try:
        folder.mkdir(parents=True, exist_ok=True)
        save_filtered(df, destination, filtered_sheet_name(args.input))
        if rep is not None:
            rank, tables, col, minimum, up_to = rep
            if tables:
                save_side_by_side_with_charts(rank, tables, col, up_to, destination, global_x_axis=(x_axis == "global"))
            else:
                save_side_by_side([rank], destination)
    except PermissionError:
        raise SystemExit(f"Cannot write to \"{destination}\": it is open in another program "
                         f"(for example Excel) or there is no permission. Close it and try again.")

    emit(f"Filters: {filters_summary(cfg)}")
    emit(f"Filtered pdms: {len(df)}")
    emit(f"Discarded pdms: {len(df_original) - len(df)}")
    if rep is not None:
        emit(f"Groups: {len(rep[1])}")


if __name__ == "__main__":
    main()
