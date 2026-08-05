"""
ui.py
-----
The pieces the dashboard is drawn with.

Streamlit's own table widget is a spreadsheet drawn on a canvas, which
looks like every other Streamlit app and cannot be styled. So the
tables here are written as plain HTML instead, which means they can be
made to look like the rest of the dashboard: a sticky header, hover on
the rows, numbers lined up on the right, and coloured badges for things
like the status of a bag.

Everything in this file is a function that BUILDS a piece of HTML and
gives the text back. app.py hands that text to st.markdown to put it on
the screen.
"""

from . import colours

# Columns whose name is in this list are lined up on the right, the way
# numbers should be.
NUMBER_COLUMNS = ["Rows", "Units left", "Needed", "Issued", "Still needed",
                  "Days",
                  "Waiting (h)", "Age", "Donations", "ID", "Req #", "ml",
                  "Days left", "Volume (ml)", "Keeps", "Bags", "Wasted",
                  "Requests", "Fulfilled", "Receives from", "Donates to",
                  "units_available", "Total bags"]

# Columns that hold a sentence rather than a word. Only these are
# allowed to wrap on to a second line; everything else stays on one.
TEXT_COLUMNS = ["What it means", "Why it matters", "What it does", "What it holds",
                "The rule", "Rule", "Answers", "What it is used for", "Enforced by",
                "description"]

# How a badge is coloured, by the word inside it
BADGE_COLOURS = {
    "Available": colours.GOOD,
    "Issued": "#6f6d67",
    "Expired": colours.CRITICAL,
    "Discarded": "#4a4945",
    "Emergency": colours.CRITICAL,
    "Urgent": colours.WARNING,
    "Routine": colours.GOOD,
    "Critical": colours.CRITICAL,
    "Low": colours.WARNING,
    "Healthy": colours.GOOD,
    "Pending": colours.WARNING,
    "Partly Done": colours.SERIES[0],
    "Fulfilled": colours.GOOD,
    "Cancelled": "#6f6d67",
    "exact": colours.SERIES[0],
    "compatible": "#6f6d67",
    "Yes": colours.GOOD,
    "No": "#6f6d67",
    "Not yet": "#6f6d67",
}


def escape(value):
    """Make a value safe to drop into HTML."""
    text = str(value)
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def badge(text):
    """A small coloured pill, used for a status or an urgency."""
    colour = BADGE_COLOURS.get(str(text), "#6f6d67")
    return ('<span class="badge" style="color:' + colour + ';border-color:' + colour
            + '33;background:' + colour + '1a">' + escape(text) + '</span>')


def group_badge(blood_group):
    """A pill in that blood group's own colour."""
    colour = colours.BLOOD_GROUP_COLOURS.get(str(blood_group))
    if colour is None:
        return escape(blood_group)
    return ('<span class="badge strong" style="background:' + colour
            + ';border-color:' + colour + '">' + escape(blood_group) + '</span>')


def bar(value, biggest, suffix=""):
    """A little bar with the number written next to it."""
    if biggest <= 0:
        width = 0
    else:
        width = int(100 * float(value) / float(biggest))
        width = max(0, min(100, width))

    return ('<div class="bar-cell"><div class="bar-track">'
            '<div class="bar-fill" style="width:' + str(width) + '%"></div></div>'
            '<span class="bar-value">' + escape(value) + suffix + '</span></div>')


def table(data, columns=None, badge_columns=(), group_columns=(),
          bar_columns=None, height=None, limit=400):
    """Turn a table of data into styled HTML.

    data           the DataFrame to draw
    columns        which columns to show, in order (all of them by default)
    badge_columns  columns drawn as coloured pills
    group_columns  columns drawn as blood group pills
    bar_columns    {"column name": biggest value} for columns drawn as bars
    height         a pixel height, which makes the table scroll inside it
    limit          stop after this many rows, to keep the page quick
    """
    if bar_columns is None:
        bar_columns = {}

    if columns is None:
        columns = list(data.columns)

    rows = data.head(limit)

    # ---- the header ----
    def css_class_for(name):
        if name in NUMBER_COLUMNS:
            return "num"
        if name in TEXT_COLUMNS:
            return "wrap"
        return ""

    head_cells = []
    for name in columns:
        head_cells.append('<th class="' + css_class_for(name) + '">'
                          + escape(name) + '</th>')

    # ---- the body ----
    body_rows = []
    for position in range(len(rows)):
        row = rows.iloc[position]
        cells = []

        for name in columns:
            value = row[name]
            css_class = css_class_for(name)

            if name in bar_columns:
                inside = bar(value, bar_columns[name])
            elif name in group_columns:
                inside = group_badge(value)
            elif name in badge_columns:
                inside = badge(value)
            else:
                inside = escape(value)

            cells.append('<td class="' + css_class + '">' + inside + '</td>')

        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    style = ""
    if height is not None:
        style = ' style="max-height:' + str(height) + 'px"'

    note = ""
    if len(data) > limit:
        note = ('<div class="tbl-note">Showing the first ' + str(limit) + ' of '
                + str(len(data)) + ' rows</div>')

    return ('<div class="tbl-wrap"' + style + '><table class="tbl"><thead><tr>'
            + "".join(head_cells) + '</tr></thead><tbody>'
            + "".join(body_rows) + '</tbody></table></div>' + note)


def rows_table(list_of_dicts, **settings):
    """The same thing, but starting from a plain list of dictionaries."""
    import pandas as pd
    return table(pd.DataFrame(list_of_dicts), **settings)
