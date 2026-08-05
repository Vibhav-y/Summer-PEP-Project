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

# The font. Each computer picks the first one it has: SF Pro on a Mac,
# Segoe UI on Windows, Inter or Roboto on Linux. They all look alike,
# and none of them is the font Streamlit uses by default.
FONT = ('-apple-system, BlinkMacSystemFont, "SF Pro Display", '
        '"Segoe UI Variable Display", "Segoe UI", Inter, Roboto, '
        'system-ui, sans-serif')

# The same list without any quoted names, so it can be dropped straight
# into an SVG attribute (see diagrams.py).
SVG_FONT = "-apple-system, BlinkMacSystemFont, Inter, Roboto, system-ui, sans-serif"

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
# The stylesheet for the dashboard. It is a plain string, so the colours
# above are written out again here in the same values.
#
# The first block hides the bits of furniture that Streamlit adds to
# every app (the coloured bar at the very top, the toolbar with the
# Deploy button, the hamburger menu and the footer), so the dashboard
# looks like its own program rather than a Streamlit demo.
PAGE_STYLE = """
<style>
  /* ---------- hide the standard Streamlit furniture ----------
     The bar at the top has to keep its height, because the button that
     opens the sidebar again lives inside it. So the bar itself is made
     see-through and only the things sitting on it are hidden. */
  header[data-testid="stHeader"] { background: transparent; }
  [data-testid="stDecoration"] { display: none; }
  [data-testid="stAppDeployButton"] { display: none; }
  [data-testid="stMainMenu"], #MainMenu { display: none; }
  [data-testid="stStatusWidget"] { display: none; }
  footer { display: none; }

  /* ---------- the font ----------
     Streamlit sets its own font on nearly everything, so this has to
     win with !important. Code blocks keep their monospace font. */
  html, body, .stApp, [data-testid="stAppViewContainer"],
  [data-testid="stSidebar"], h1, h2, h3, h4, h5, h6, p, span, div, li,
  button, input, select, textarea, label {
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display",
                   "Segoe UI Variable Display", "Segoe UI", Inter, Roboto,
                   system-ui, sans-serif !important;
  }
  code, pre, code span, pre span, [data-testid="stCode"] * {
      font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo,
                   Consolas, monospace !important;
  }
  /* Streamlit draws its small icons (the sidebar arrow, the expander
     chevrons) as words in an icon font, so those have to keep it.
     Without this rule the collapse arrow shows up as the text
     "keyboard_double_arrow_left". */
  [data-testid="stIconMaterial"], span[class*="material-symbols"],
  span[class*="material-icons"] {
      font-family: "Material Symbols Rounded", "Material Symbols Outlined",
                   "Material Icons" !important;
  }

  /* ---------- the page ---------- */

  .stApp {
      background:
          radial-gradient(1100px 520px at 68% -12%, rgba(57,135,229,.10), transparent 60%),
          radial-gradient(760px 420px at 8% 0%, rgba(208,59,59,.06), transparent 55%),
          #0b0b0a;
  }
  .block-container { padding-top: .2rem; padding-bottom: 4rem; max-width: 1520px; }

  /* ---------- the heading at the top of every page ---------- */
  .page-head {
      display: flex; align-items: flex-end; justify-content: space-between;
      gap: 1rem; flex-wrap: wrap;
      padding: 0 0 .85rem 0; margin-bottom: 1.15rem;
      border-bottom: 1px solid rgba(255,255,255,.07);
  }
  .page-head h1 {
      font-size: 1.65rem; margin: 0; color: #ffffff;
      font-weight: 700; letter-spacing: -.025em;
  }
  .page-head p { margin: .25rem 0 0 0; color: #8a8880; font-size: .88rem; }
  .page-chip {
      display: inline-flex; align-items: center; gap: .45rem;
      background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08);
      border-radius: 999px; padding: .3rem .75rem;
      color: #c3c2b7; font-size: .78rem; font-weight: 500;
  }
  .page-chip .dot {
      width: 7px; height: 7px; border-radius: 50%; background: #0ca30c;
      box-shadow: 0 0 0 3px rgba(12,163,12,.16);
  }

  /* ---------- the boxes with the big numbers ---------- */
  .kpi {
      position: relative; overflow: hidden; height: 100%; min-height: 128px;
      display: flex; flex-direction: column; justify-content: center;
      background: linear-gradient(180deg, rgba(255,255,255,.045), rgba(255,255,255,.015));
      border: 1px solid rgba(255,255,255,.075);
      border-radius: 14px; padding: .85rem 1rem .9rem 1.15rem;
      transition: border-color .15s ease, transform .15s ease;
  }
  .kpi:hover { border-color: rgba(255,255,255,.16); transform: translateY(-1px); }
  .kpi:before {
      content: ""; position: absolute; left: 0; top: 0; bottom: 0;
      width: 3px; background: #3987e5;
  }
  .kpi.good:before { background: #0ca30c; }
  .kpi.warn:before { background: #fab219; }
  .kpi.bad:before  { background: #d03b3b; }
  .kpi .label {
      color: #8a8880; font-size: .66rem; text-transform: uppercase;
      letter-spacing: .07em; font-weight: 600; margin-bottom: .2rem;
      line-height: 1.3;
  }
  .kpi .value {
      color: #ffffff; font-size: 2rem; font-weight: 700;
      line-height: 1.15; letter-spacing: -.035em;
      font-variant-numeric: tabular-nums;
  }
  .kpi .note { color: #8a8880; font-size: .78rem; margin-top: .15rem; }

  /* ---------- panels: a bordered container holding a chart ---------- */
  div[data-testid="stVerticalBlockBorderWrapper"] {
      background: linear-gradient(180deg, rgba(255,255,255,.035), rgba(255,255,255,.012));
      border-radius: 14px;
  }
  div[data-testid="stVerticalBlockBorderWrapper"] > div > div {
      border-color: rgba(255,255,255,.075) !important;
      border-radius: 14px;
  }
  .panel-head { margin-bottom: .15rem; }
  .panel-head h3 {
      font-size: 1rem; margin: 0; color: #ffffff;
      font-weight: 650; letter-spacing: -.015em;
  }
  .panel-head p { color: #8a8880; font-size: .8rem; margin: .2rem 0 0 0; }

  /* ---------- a paragraph written inside a panel ---------- */
  .panel-text { color: #c3c2b7; font-size: .9rem; line-height: 1.62;
                margin: .55rem 0 .15rem 0; }
  .panel-text code, .card code {
      color: #7fb2f0; background: rgba(57,135,229,.12);
      padding: .08rem .35rem; border-radius: 5px; font-size: .86em;
  }

  /* ---------- a note with a blue bar down the left ---------- */
  .note-box {
      border-left: 3px solid #3987e5;
      background: linear-gradient(90deg, rgba(57,135,229,.09), rgba(57,135,229,.02));
      padding: .8rem 1rem; border-radius: 0 12px 12px 0;
      margin: .5rem 0 1rem 0; color: #c3c2b7; font-size: .89rem; line-height: 1.55;
  }

  /* ---------- plain text cards ---------- */
  .card {
      background: linear-gradient(180deg, rgba(255,255,255,.035), rgba(255,255,255,.012));
      border: 1px solid rgba(255,255,255,.075);
      border-radius: 14px; padding: 1.05rem 1.2rem; margin-bottom: 1rem;
  }
  .card h3 { font-size: 1rem; margin: 0; color: #ffffff; font-weight: 650;
             letter-spacing: -.015em; }
  .card p { color: #c3c2b7; font-size: .9rem; margin: .45rem 0 0 0; line-height: 1.6; }
  .card p.small { color: #8a8880; font-size: .82rem; margin: .15rem 0 .6rem 0; }

  /* ---------- section headings between panels ---------- */
  h3.section {
      color: #ffffff; font-size: 1.05rem; font-weight: 650;
      letter-spacing: -.015em; margin: 1.7rem 0 .75rem 0;
      display: flex; align-items: center; gap: .6rem;
  }
  h3.section:after {
      content: ""; flex: 1; height: 1px; background: rgba(255,255,255,.07);
  }

  /* ---------- the sidebar ---------- */
  section[data-testid="stSidebar"] {
      background: #121211; border-right: 1px solid rgba(255,255,255,.06);
  }
  section[data-testid="stSidebar"] > div { padding-top: .9rem; }

  .brand { display: flex; align-items: center; gap: .65rem; padding: .1rem .25rem .9rem; }
  .brand .mark {
      width: 34px; height: 34px; border-radius: 10px;
      background: linear-gradient(145deg, #d03b3b, #8f1f1f);
      display: flex; align-items: center; justify-content: center;
      font-size: 1.05rem; box-shadow: 0 2px 10px rgba(208,59,59,.28);
  }
  .brand .name { color: #ffffff; font-weight: 700; font-size: 1.02rem;
                 letter-spacing: -.02em; line-height: 1.15; }
  .brand .sub { color: #77756e; font-size: .72rem; }

  .menu-label {
      color: #6f6d67; font-size: .66rem; font-weight: 600;
      text-transform: uppercase; letter-spacing: .12em;
      padding: .2rem .25rem .35rem;
  }

  .db-card {
      background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.07);
      border-radius: 10px; padding: .6rem .7rem; margin-top: .2rem;
      color: #8a8880; font-size: .74rem; line-height: 1.5;
  }
  .db-card .live { color: #c3c2b7; display: flex; align-items: center; gap: .4rem;
                   font-weight: 500; margin-bottom: .15rem; }
  .db-card .dot {
      width: 6px; height: 6px; border-radius: 50%; background: #0ca30c;
      box-shadow: 0 0 0 3px rgba(12,163,12,.15);
  }

  /* the menu itself: radio buttons drawn as a list of nav items */
  section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 3px; }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
      width: 100%; padding: .46rem .65rem; border-radius: 9px;
      margin: 0; transition: background .13s ease;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div,
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div {
      width: 100%;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"]
      > div > div > div:first-child { display: none; }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {
      background: rgba(255,255,255,.045);
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
      background: linear-gradient(90deg, rgba(57,135,229,.20), rgba(57,135,229,.06));
      box-shadow: inset 2px 0 0 #3987e5;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {
      font-size: .9rem; color: #a9a79f; font-weight: 500;
  }
  section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {
      color: #ffffff; font-weight: 600;
  }

  /* ---------- tables ----------
     These are the plain HTML tables built in ui.py, not Streamlit's
     spreadsheet widget. */
  .tbl-wrap {
      overflow: auto; border: 1px solid rgba(255,255,255,.07);
      border-radius: 12px; background: rgba(255,255,255,.012);
      margin-top: .55rem;
  }
  table.tbl {
      width: 100%; border-collapse: separate; border-spacing: 0;
      font-size: .85rem;
  }
  table.tbl thead th {
      position: sticky; top: 0; z-index: 2;
      background: #161615;
      color: #8a8880; font-weight: 600; font-size: .68rem;
      text-transform: uppercase; letter-spacing: .07em;
      text-align: left; padding: .6rem .85rem; white-space: nowrap;
      border-bottom: 1px solid rgba(255,255,255,.09);
  }
  table.tbl tbody td {
      padding: .55rem .85rem; color: #d5d4cc;
      border-bottom: 1px solid rgba(255,255,255,.045);
      white-space: nowrap; vertical-align: middle;
  }
  /* only the columns holding a whole sentence are allowed to wrap */
  table.tbl td.wrap, table.tbl th.wrap {
      white-space: normal; min-width: 15rem; line-height: 1.45;
  }
  table.tbl tbody tr:last-child td { border-bottom: none; }
  table.tbl tbody tr { transition: background .1s ease; }
  table.tbl tbody tr:hover td { background: rgba(255,255,255,.035); }
  table.tbl .num { text-align: right; font-variant-numeric: tabular-nums; }
  .tbl-note { color: #6f6d67; font-size: .76rem; margin-top: .4rem; }

  /* a pill inside a table cell */
  .badge {
      display: inline-block; padding: .12rem .55rem; border-radius: 999px;
      font-size: .76rem; font-weight: 600; border: 1px solid transparent;
      white-space: nowrap;
  }
  .badge.strong { color: #ffffff; }

  /* a bar inside a table cell */
  .bar-cell { display: flex; align-items: center; gap: .5rem; }
  .bar-track {
      flex: 1; min-width: 46px; height: 6px; border-radius: 999px;
      background: rgba(255,255,255,.08); overflow: hidden;
  }
  .bar-fill { height: 100%; border-radius: 999px; background: #3987e5; }
  .bar-value {
      font-variant-numeric: tabular-nums; color: #d5d4cc;
      font-size: .82rem; min-width: 2.2rem; text-align: right;
  }

  /* ---------- radio buttons in the page, drawn as a segmented control ---------- */
  [data-testid="stMain"] div[role="radiogroup"] {
      gap: .3rem; background: rgba(255,255,255,.03);
      border: 1px solid rgba(255,255,255,.07);
      padding: .28rem; border-radius: 11px;
      display: inline-flex; width: fit-content;
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"] {
      border-radius: 8px; padding: .3rem .55rem; margin: 0;
      transition: background .12s ease;
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"] p {
      white-space: nowrap;
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"] > div > div > div:first-child {
      display: none;
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"]:hover {
      background: rgba(255,255,255,.05);
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"][data-selected="true"] {
      background: rgba(57,135,229,.22);
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"] p {
      font-size: .85rem; color: #a9a79f; font-weight: 500;
  }
  [data-testid="stMain"] label[data-testid="stRadioOption"][data-selected="true"] p {
      color: #ffffff; font-weight: 600;
  }

  /* ---------- tabs, drawn as pills ----------
     Streamlit marks the strip with role="tablist" and each tab with
     data-testid="stTab", so those are what the rules below use. */
  div[role="tablist"] {
      gap: .3rem; background: rgba(255,255,255,.035);
      border: 1px solid rgba(255,255,255,.07);
      padding: .3rem; border-radius: 12px;
      display: inline-flex; width: fit-content;
  }
  div[role="tablist"]:after, div[role="tablist"]:before { display: none; }
  [data-testid="stTab"] {
      border-radius: 9px; padding: .4rem 1rem;
      background: transparent; transition: background .13s ease;
      border-bottom: none !important;
  }
  [data-testid="stTab"] p {
      font-size: .89rem; font-weight: 550; color: #a9a79f; margin: 0;
  }
  /* the blue underline Streamlit draws under the chosen tab is a thin
     div at the end of the tab, so it is hidden here */
  [data-testid="stTab"] > div:last-child:not([data-testid]) {
      display: none !important;
  }
  [data-testid="stTab"]:hover { background: rgba(255,255,255,.06); }
  [data-testid="stTab"][aria-selected="true"] { background: rgba(57,135,229,.22); }
  [data-testid="stTab"][aria-selected="true"] p { color: #ffffff; font-weight: 600; }
  [data-testid="stTabHighlight"], div[data-baseweb="tab-highlight"],
  div[data-baseweb="tab-border"] { display: none !important; }

  /* ---------- buttons ---------- */
  .stButton > button {
      border-radius: 9px; font-weight: 550; font-size: .88rem;
      border: 1px solid rgba(255,255,255,.10);
      background: rgba(255,255,255,.04); color: #e6e5df;
      transition: background .13s ease, border-color .13s ease;
  }
  .stButton > button:hover {
      background: rgba(255,255,255,.08); border-color: rgba(255,255,255,.18);
      color: #ffffff;
  }
  .stButton > button[kind="primary"] {
      background: #3987e5; border-color: #3987e5; color: #ffffff;
  }
  .stButton > button[kind="primary"]:hover { background: #2f76cd; border-color: #2f76cd; }

  /* ---------- inputs ---------- */
  div[data-baseweb="select"] > div,
  div[data-baseweb="input"], div[data-baseweb="base-input"] {
      background: rgba(255,255,255,.04) !important;
      border-color: rgba(255,255,255,.10) !important;
      border-radius: 9px !important;
  }
  div[data-baseweb="select"] > div:hover { border-color: rgba(255,255,255,.20) !important; }
  div[data-testid="stForm"] {
      background: rgba(255,255,255,.02); border: 1px solid rgba(255,255,255,.07);
      border-radius: 14px; padding: 1.1rem 1.2rem;
  }
  label[data-testid="stWidgetLabel"] p {
      font-size: .8rem; color: #8a8880; font-weight: 500;
  }

  /* ---------- a chip showing a blood group ---------- */
  .group-chip {
      display: inline-block; color: #fff; border-radius: 8px;
      padding: .2rem .62rem; margin: .18rem .15rem 0 0;
      font-size: .84rem; font-weight: 600; letter-spacing: -.01em;
  }

  /* ---------- scrollbars ---------- */
  ::-webkit-scrollbar { width: 9px; height: 9px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb {
      background: rgba(255,255,255,.12); border-radius: 8px;
  }
  ::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,.2); }
</style>
"""
