"""
colours.py
----------
Every colour used in the project is written down here, and nowhere else.
If you want to change how the dashboard looks, this is the only file
you have to edit.

The dashboard uses a dark theme. The eight series colours were picked
so that they still look different to somebody who is colour blind, and
so that they are bright enough to read on a dark background.
"""

# The eight colours, always used in this order
SERIES = [
    "#3987e5",   # 1 blue
    "#d95926",   # 2 orange
    "#199e70",   # 3 aqua
    "#c98500",   # 4 yellow
    "#d55181",   # 5 magenta
    "#008300",   # 6 green
    "#9085e9",   # 7 violet
    "#e66767",   # 8 red
]

# Colours that mean something. These are never used for a chart series,
# so a red bar never gets confused with a red warning.
GOOD = "#0ca30c"
WARNING = "#fab219"
CRITICAL = "#d03b3b"

# Background and text colours
PANEL = "#1a1a19"          # the cards and the chart backgrounds
BACKGROUND = "#0d0d0d"     # the page behind them
TEXT = "#ffffff"
TEXT_SOFT = "#c3c2b7"
TEXT_FAINT = "#898781"
GRID_LINE = "#2c2c2a"
AXIS_LINE = "#383835"
EMPTY_CELL = "#262624"     # an empty square in a grid

FONT = "system-ui, -apple-system, sans-serif"

# One fixed colour for each blood group, so O+ is always the same
# colour on every chart of the dashboard.
BLOOD_GROUP_COLOURS = {
    "O-": SERIES[0],
    "O+": SERIES[1],
    "A-": SERIES[2],
    "A+": SERIES[3],
    "B-": SERIES[4],
    "B+": SERIES[5],
    "AB-": SERIES[6],
    "AB+": SERIES[7],
}

# One fixed colour for each component
COMPONENT_COLOURS = {
    "Whole Blood": SERIES[0],
    "Red Cells": SERIES[1],
    "Plasma": SERIES[2],
    "Platelets": SERIES[3],
}

# A single-colour scale, dark to bright, for the "how many" heat map
BLUE_SCALE = [
    [0.0, "#232322"],
    [0.2, "#184f95"],
    [0.4, "#256abf"],
    [0.6, "#3987e5"],
    [0.8, "#6da7ec"],
    [1.0, "#b7d3f6"],
]


def stock_level(units):
    """Turn a number of bags into (word, colour, icon).

    The word and the icon carry the meaning as well as the colour, so
    the message still works for somebody who cannot see the colour.
    """
    if units <= 2:
        return "Critical", CRITICAL, "🔴"
    if units <= 5:
        return "Low", WARNING, "🟠"
    return "Healthy", GOOD, "🟢"


# The stylesheet for the dashboard. It is a plain string, so the colours
# above are written out again here in the same values.
PAGE_STYLE = """
<style>
  /* ---------- the page ---------- */
  .stApp { background: #0d0d0d; }
  .block-container { padding-top: 1.7rem; padding-bottom: 4rem; max-width: 1500px; }

  /* ---------- the heading at the top of every page ---------- */
  .page-title {
      display: flex; align-items: baseline; gap: .75rem; flex-wrap: wrap;
      border-bottom: 1px solid #2c2c2a;
      padding-bottom: .7rem; margin-bottom: 1.1rem;
  }
  .page-title h1 {
      font-size: 1.55rem; margin: 0; color: #ffffff;
      font-weight: 650; letter-spacing: -.01em;
  }
  .page-title span { color: #898781; font-size: .88rem; }

  /* ---------- the boxes with the big numbers ---------- */
  .kpi {
      position: relative; overflow: hidden; height: 100%;
      background: #1a1a19; border: 1px solid rgba(255,255,255,.08);
      border-radius: 12px; padding: .8rem 1rem .85rem 1.1rem;
  }
  /* a coloured stripe down the left hand edge */
  .kpi:before {
      content: ""; position: absolute; left: 0; top: 0; bottom: 0;
      width: 3px; background: #3987e5;
  }
  .kpi.good:before { background: #0ca30c; }
  .kpi.warn:before { background: #fab219; }
  .kpi.bad:before  { background: #d03b3b; }
  .kpi .label {
      color: #898781; font-size: .7rem; text-transform: uppercase;
      letter-spacing: .07em; font-weight: 600; margin-bottom: .1rem;
  }
  .kpi .value {
      color: #ffffff; font-size: 1.85rem; font-weight: 640;
      line-height: 1.2; letter-spacing: -.02em;
  }
  .kpi .note { color: #898781; font-size: .78rem; margin-top: .1rem; }

  /* ---------- panels: a bordered container with a chart inside ---------- */
  div[data-testid="stVerticalBlockBorderWrapper"] {
      background: #1a1a19; border-radius: 12px;
  }
  div[data-testid="stVerticalBlockBorderWrapper"] > div > div {
      border-color: rgba(255,255,255,.08) !important;
      border-radius: 12px;
  }
  .panel-head { margin-bottom: .1rem; }
  .panel-head h3 {
      font-size: .98rem; margin: 0; color: #ffffff; font-weight: 620;
  }
  .panel-head p { color: #898781; font-size: .8rem; margin: .15rem 0 0 0; }

  /* ---------- a paragraph written inside a panel ---------- */
  .panel-text {
      color: #c3c2b7; font-size: .9rem; line-height: 1.62;
      margin: .55rem 0 .15rem 0;
  }
  .panel-text code {
      color: #6da7ec; background: rgba(57,135,229,.10);
      padding: .05rem .3rem; border-radius: 4px;
  }

  /* ---------- a note with a blue bar down the left ---------- */
  .note-box {
      border-left: 3px solid #3987e5; background: #1a1a19;
      padding: .75rem .95rem; border-radius: 0 10px 10px 0;
      margin: .5rem 0 1rem 0; color: #c3c2b7; font-size: .89rem;
      line-height: 1.55;
  }

  /* ---------- plain text cards ---------- */
  .card {
      background: #1a1a19; border: 1px solid rgba(255,255,255,.08);
      border-radius: 12px; padding: 1rem 1.15rem; margin-bottom: 1rem;
  }
  .card h3 { font-size: 1rem; margin: 0 0 .15rem 0; color: #ffffff; font-weight: 620; }
  .card p { color: #c3c2b7; font-size: .9rem; margin: .4rem 0 0 0; line-height: 1.6; }
  .card p.small { color: #898781; font-size: .82rem; margin: 0 0 .6rem 0; }
  .card code { color: #6da7ec; background: rgba(57,135,229,.10);
               padding: .05rem .3rem; border-radius: 4px; }

  /* ---------- section headings between panels ---------- */
  h3.section {
      color: #ffffff; font-size: 1.1rem; font-weight: 640;
      margin: 1.6rem 0 .7rem 0;
  }

  /* ---------- the sidebar ---------- */
  section[data-testid="stSidebar"] {
      background: #151514; border-right: 1px solid #2c2c2a;
  }
  section[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }
  .sidebar-logo {
      display: flex; align-items: center; gap: .55rem;
      padding: 0 0 .2rem .25rem;
  }
  .sidebar-logo .mark { font-size: 1.35rem; }
  .sidebar-logo .name {
      color: #ffffff; font-weight: 650; font-size: 1.05rem; line-height: 1.1;
  }
  .sidebar-note {
      color: #898781; font-size: .74rem; padding: .1rem .25rem 0 .25rem;
      line-height: 1.5;
  }
  /* the menu: the radio buttons are drawn as a list of nav items */
  section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 2px; }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
      width: 100%; padding: .42rem .6rem; border-radius: 8px;
      margin: 0; transition: background .12s ease;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div,
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div {
      width: 100%;
  }
  /* hide the little circle - the highlight shows which page you are on */
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"]
      > div > div > div:first-child { display: none; }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {
      background: rgba(255,255,255,.05);
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
      background: rgba(57,135,229,.16);
      box-shadow: inset 2px 0 0 #3987e5;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {
      font-size: .92rem; color: #c3c2b7;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {
      color: #ffffff; font-weight: 600;
  }

  /* ---------- tables ---------- */
  div[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }

  /* ---------- tabs ---------- */
  button[data-baseweb="tab"] {
      font-size: .92rem; padding: .35rem .1rem;
  }
  button[data-baseweb="tab"] p { font-weight: 550; }
  div[data-baseweb="tab-border"] { background: #2c2c2a; }
  div[data-baseweb="tab-highlight"] { background: #3987e5; }

  /* ---------- buttons and inputs ---------- */
  .stButton > button { border-radius: 8px; font-weight: 550; }
  div[data-testid="stForm"] {
      background: #161615; border: 1px solid rgba(255,255,255,.07);
      border-radius: 12px; padding: 1rem 1.1rem;
  }

  /* a chip showing a blood group */
  .group-chip {
      display: inline-block; color: #fff; border-radius: 7px;
      padding: .18rem .6rem; margin: .15rem .12rem 0 0;
      font-size: .85rem; font-weight: 600;
  }
</style>
"""
