"""
charts.py
---------
Every chart on the dashboard is made here.

Each function takes a table of data and gives back a finished plotly
chart, so app.py can just say:

    st.plotly_chart(charts.stock_bar_chart(data))

They all finish by calling apply_style(), which puts the dark colours
and the fonts on, so all the charts match without repeating the same
20 lines each time.
"""

import plotly.graph_objects as go

from . import colours
from . import tables
from .rules import BLOOD_GROUPS, COMPONENTS

CORNER = 4          # rounded corners on the bars


def in_group_order(data):
    """Sort a table into the normal blood group order.

    SQL gives the groups back in alphabetical order (A+, A-, AB+ ...),
    which is not how anybody reads them. This puts them back into the
    order used everywhere else: O-, O+, A-, A+, B-, B+, AB-, AB+.
    """
    position = {group: number for number, group in enumerate(BLOOD_GROUPS)}
    return data.sort_values("blood_group",
                            key=lambda column: column.map(position))


def apply_style(figure, height=300, show_legend=False):
    """Put the shared dark styling on any chart."""
    # leave room at the top for the legend, when there is one
    top_margin = 44 if show_legend else 26

    figure.update_layout(
        height=height,
        showlegend=show_legend,
        # see-through, so the panel behind the chart shows through
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=colours.FONT, size=13, color=colours.TEXT_SOFT),
        margin=dict(l=8, r=8, t=top_margin, b=8),
        hoverlabel=dict(bgcolor="#2c2c2a", bordercolor=colours.AXIS_LINE,
                        font_color=colours.TEXT),
        legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"),
    )
    figure.update_xaxes(showgrid=False, linecolor=colours.AXIS_LINE,
                        tickfont=dict(color=colours.TEXT_FAINT))
    figure.update_yaxes(gridcolor=colours.GRID_LINE, linecolor="rgba(0,0,0,0)",
                        ticks="", tickfont=dict(color=colours.TEXT_FAINT))
    return figure


def stock_bar_chart(data):
    """Bags in stock for each blood group."""
    # one colour per bar, looked up with a comprehension
    bar_colours = [colours.BLOOD_GROUP_COLOURS[group]
                   for group in data["blood_group"]]

    figure = go.Figure(go.Bar(
        x=data["blood_group"],
        y=data["units"],
        marker=dict(color=bar_colours, cornerradius=CORNER),
        text=data["units"],
        textposition="outside",
        textfont=dict(color=colours.TEXT_SOFT, size=12),
        hovertemplate="<b>%{x}</b><br>%{y} units in stock<extra></extra>",
        width=0.62,
    ))
    return apply_style(figure)


def component_pie_chart(data):
    """Ring chart showing the share of each component."""
    slice_colours = [colours.COMPONENT_COLOURS[component]
                     for component in data["component"]]

    figure = go.Figure(go.Pie(
        labels=data["component"],
        values=data["units"],
        hole=0.62,
        sort=False,
        marker=dict(colors=slice_colours, line=dict(color=colours.PANEL, width=2)),
        textinfo="percent",
        textposition="inside",
        insidetextorientation="horizontal",
        textfont=dict(size=12, color="#ffffff"),
        hovertemplate="<b>%{label}</b><br>%{value} units (%{percent})<extra></extra>",
    ))

    # tables.total() folds the list of numbers down into one with reduce()
    total = int(tables.total(data["units"]))
    figure.add_annotation(text="<b>" + str(total) + "</b><br>units",
                          showarrow=False, font=dict(size=17, color=colours.TEXT))

    # the legend names the slices, so no label can be cut off the edge
    apply_style(figure, height=310, show_legend=True)
    figure.update_layout(legend=dict(orientation="h", y=-0.02, x=0.5,
                                     xanchor="center", yanchor="top"),
                         margin=dict(l=8, r=8, t=8, b=34))
    return figure


def collected_vs_issued_chart(data):
    """Two lines: bags collected and bags issued, day by day."""
    figure = go.Figure()

    figure.add_trace(go.Scatter(
        x=data["day"], y=data["collected"], name="Collected", mode="lines",
        line=dict(color=colours.SERIES[0], width=2),
        hovertemplate="Collected: %{y}<extra></extra>",
    ))
    figure.add_trace(go.Scatter(
        x=data["day"], y=data["issued"], name="Issued", mode="lines",
        line=dict(color=colours.SERIES[1], width=2),
        hovertemplate="Issued: %{y}<extra></extra>",
    ))

    figure.update_layout(hovermode="x unified")
    return apply_style(figure, show_legend=True)


def stock_heatmap(data):
    """Blood group across, component down, number of bags in each square."""
    grid = data.pivot(index="component", columns="blood_group",
                      values="units_available")
    grid = grid.reindex(index=COMPONENTS, columns=BLOOD_GROUPS).fillna(0)

    figure = go.Figure(go.Heatmap(
        z=grid.values,
        x=grid.columns,
        y=grid.index,
        colorscale=colours.BLUE_SCALE,
        xgap=2, ygap=2,
        text=grid.values.astype(int),
        texttemplate="%{text}",
        textfont=dict(size=12),
        colorbar=dict(thickness=10, outlinewidth=0,
                      tickfont=dict(color=colours.TEXT_FAINT, size=11)),
        hovertemplate="<b>%{x} %{y}</b><br>%{z} units available<extra></extra>",
    ))
    return apply_style(figure, height=280)


def compatibility_chart(grid, component, highlight_group=None):
    """The safety grid: patients down the side, donors across the top.

    A tick means that pairing is safe. The red box marks the row of the
    patient we are looking at.
    """
    # The grid is turned into two grids: 1 / 0 for the colour, and a
    # tick / nothing for the label. Both are built with comprehensions.
    values = [[1 if grid[patient_group][donor_group] else 0
               for donor_group in BLOOD_GROUPS]
              for patient_group in BLOOD_GROUPS]

    ticks = [["✓" if grid[patient_group][donor_group] else ""
              for donor_group in BLOOD_GROUPS]
             for patient_group in BLOOD_GROUPS]

    figure = go.Figure(go.Heatmap(
        z=values,
        x=BLOOD_GROUPS,
        y=BLOOD_GROUPS,
        colorscale=[[0, colours.EMPTY_CELL], [1, colours.SERIES[0]]],
        showscale=False, xgap=2, ygap=2,
        text=ticks, texttemplate="%{text}",
        textfont=dict(size=15, color="#ffffff"),
        hovertemplate="Donor %{x} to patient %{y}<extra></extra>",
    ))

    figure.update_xaxes(title=dict(text="DONOR blood group",
                                   font=dict(size=11, color=colours.TEXT_FAINT)),
                        side="top", tickangle=0)
    figure.update_yaxes(title=dict(text="PATIENT blood group",
                                   font=dict(size=11, color=colours.TEXT_FAINT)),
                        autorange="reversed", gridcolor="rgba(0,0,0,0)")

    if highlight_group in BLOOD_GROUPS:
        row_number = BLOOD_GROUPS.index(highlight_group)
        figure.add_shape(type="rect",
                         x0=-0.5, x1=len(BLOOD_GROUPS) - 0.5,
                         y0=row_number - 0.5, y1=row_number + 0.5,
                         line=dict(color=colours.CRITICAL, width=2))

    # no chart title here - the panel around the chart carries it
    return apply_style(figure, height=360)


def supply_demand_chart(data):
    """Bags we have next to bags that were asked for."""
    data = in_group_order(data)
    figure = go.Figure()

    figure.add_trace(go.Bar(
        x=data["blood_group"], y=data["units_available"], name="In stock",
        marker=dict(color=colours.SERIES[0], cornerradius=CORNER),
        hovertemplate="In stock: %{y}<extra></extra>",
    ))
    figure.add_trace(go.Bar(
        x=data["blood_group"], y=data["units_demanded"], name="Asked for (90 days)",
        marker=dict(color=colours.SERIES[1], cornerradius=CORNER),
        hovertemplate="Asked for: %{y}<extra></extra>",
    ))

    figure.update_layout(barmode="group", bargap=0.28, bargroupgap=0.06)
    return apply_style(figure, height=320, show_legend=True)


def monthly_donations_chart(data):
    """How many donations came in each month."""
    figure = go.Figure(go.Scatter(
        x=data["month"], y=data["donations"], mode="lines+markers",
        line=dict(color=colours.SERIES[0], width=2),
        marker=dict(size=8, color=colours.SERIES[0],
                    line=dict(color=colours.PANEL, width=2)),
        fill="tozeroy", fillcolor="rgba(57,135,229,0.14)",
        hovertemplate="<b>%{x}</b><br>%{y} donations<extra></extra>",
    ))
    return apply_style(figure)


def sideways_bar_chart(data, label_column, value_column, height=300):
    """A simple bar chart lying on its side, used for cities and wards."""
    data = data.sort_values(value_column)

    figure = go.Figure(go.Bar(
        x=data[value_column], y=data[label_column], orientation="h",
        marker=dict(color=colours.SERIES[0], cornerradius=CORNER),
        text=data[value_column], textposition="outside",
        textfont=dict(color=colours.TEXT_SOFT, size=12),
        hovertemplate="<b>%{y}</b><br>%{x}<extra></extra>",
    ))

    figure.update_xaxes(showgrid=True, gridcolor=colours.GRID_LINE,
                        linecolor="rgba(0,0,0,0)")
    figure.update_yaxes(gridcolor="rgba(0,0,0,0)")
    # cliponaxis and the wider right margin keep the number at the end
    # of the longest bar from being cut off
    figure.update_traces(cliponaxis=False)
    apply_style(figure, height=height)
    figure.update_layout(margin=dict(l=8, r=46, t=20, b=8))
    return figure


def donors_vs_population_chart(data):
    """Our donors' blood groups against the real population figures."""
    data = in_group_order(data)
    total_donors = data["donors"].sum()
    if total_donors > 0:
        donor_percent = (100 * data["donors"] / total_donors).round(1)
    else:
        donor_percent = data["donors"]

    figure = go.Figure()
    figure.add_trace(go.Bar(
        x=data["blood_group"], y=donor_percent, name="Our donors (%)",
        marker=dict(color=colours.SERIES[0], cornerradius=CORNER),
        hovertemplate="Our donors: %{y}%<extra></extra>",
    ))
    figure.add_trace(go.Bar(
        x=data["blood_group"], y=data["population_pct"], name="Indian population (%)",
        marker=dict(color=colours.SERIES[2], cornerradius=CORNER),
        hovertemplate="Population: %{y}%<extra></extra>",
    ))

    figure.update_layout(barmode="group", bargap=0.28, bargroupgap=0.06)
    return apply_style(figure, height=320, show_legend=True)


def expiry_chart(data):
    """How many bags go out of date on each of the next 7 days."""
    days = range(0, 8)
    counts = [int((data["days_to_expiry"] == day).sum()) for day in days]
    labels = [str(day) + "d" for day in days]

    # red for the next 3 days, orange after that
    bar_colours = [colours.CRITICAL if day <= 2 else colours.WARNING
                   for day in days]

    figure = go.Figure(go.Bar(
        x=labels, y=counts,
        marker=dict(color=bar_colours, cornerradius=CORNER),
        text=counts, textposition="outside",
        textfont=dict(color=colours.TEXT_SOFT, size=12),
        hovertemplate="%{y} units expire in %{x}<extra></extra>",
    ))
    return apply_style(figure, height=260)
