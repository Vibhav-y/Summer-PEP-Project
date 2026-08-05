"""
diagrams.py
-----------
The two drawings on the "How it works" page.

They are drawn with SVG, which is just text that a browser turns into
a picture. Instead of writing hundreds of SVG tags by hand, there are
three small helper functions - draw_box, draw_arrow and wrap_in_svg -
and the two diagrams are built by calling them in a loop.
"""

from . import colours

FONT = colours.SVG_FONT


def draw_box(x, y, width, height, title, lines, colour):
    """One rounded box with a coloured title bar and some text in it."""
    parts = []

    # the body of the box
    parts.append('<rect x="' + str(x) + '" y="' + str(y) + '" width="' + str(width) +
                 '" height="' + str(height) + '" rx="9" fill="' + colours.PANEL +
                 '" stroke="' + colour + '" stroke-width="1.5"/>')

    # the coloured strip along the top
    parts.append('<rect x="' + str(x) + '" y="' + str(y) + '" width="' + str(width) +
                 '" height="26" rx="9" fill="' + colour + '"/>')
    parts.append('<rect x="' + str(x) + '" y="' + str(y + 17) + '" width="' + str(width) +
                 '" height="9" fill="' + colour + '"/>')

    # the title
    parts.append('<text x="' + str(x + 12) + '" y="' + str(y + 18) +
                 '" fill="#ffffff" font-size="12.5" font-weight="700" font-family="' +
                 FONT + '">' + title + '</text>')

    # the lines of text underneath. enumerate() gives the position and
    # the line together, so the y position can be worked out in one go.
    parts = parts + ['<text x="' + str(x + 12) + '" y="' + str(y + 46 + position * 16) +
                     '" fill="' + colours.TEXT_SOFT + '" font-size="11" font-family="' +
                     FONT + '">' + line + '</text>'
                     for position, line in enumerate(lines)]

    return "".join(parts)


def draw_arrow(x1, y1, x2, y2, label=""):
    """A straight arrow from one point to another."""
    arrow = ('<line x1="' + str(x1) + '" y1="' + str(y1) + '" x2="' + str(x2) +
             '" y2="' + str(y2) + '" stroke="' + colours.AXIS_LINE +
             '" stroke-width="1.6" marker-end="url(#arrowhead)"/>')

    if label == "":
        return arrow

    middle_x = (x1 + x2) / 2
    middle_y = (y1 + y2) / 2
    text = ('<text x="' + str(middle_x) + '" y="' + str(middle_y - 6) + '" fill="' +
            colours.TEXT_FAINT + '" font-size="10.5" text-anchor="middle" ' +
            'font-family="' + FONT + '">' + label + '</text>')
    return arrow + text


def wrap_in_svg(width, height, contents):
    """Put everything inside one <svg> tag, with the arrowhead shape."""
    arrowhead = ('<defs><marker id="arrowhead" markerWidth="9" markerHeight="9" '
                 'refX="8" refY="3" orient="auto">'
                 '<path d="M0,0 L0,6 L9,3 z" fill="' + colours.AXIS_LINE +
                 '"/></marker></defs>')

    return ('<svg viewBox="0 0 ' + str(width) + ' ' + str(height) + '" width="100%" '
            'style="max-width:' + str(width) + 'px;height:auto">' +
            arrowhead + contents + '</svg>')


def journey_diagram():
    """The six steps a bag of blood goes through."""
    steps = [
        ("1. Donor", ["saved in donors", "18-65, 45 kg+, 90 day gap"], colours.SERIES[0]),
        ("2. Donation", ["saved in donations", "450 ml, haemoglobin checked"], colours.SERIES[2]),
        ("3. Bags made", ["saved in blood_units", "each one has its own expiry"], colours.SERIES[3]),
        ("4. Request", ["saved in blood_requests", "routine, urgent or emergency"], colours.SERIES[1]),
        ("5. Matching", ["joined to compatibility", "exact group first, then FEFO"], colours.SERIES[6]),
        ("6. Issued", ["saved in issued_units", "the triggers do the rest"], colours.SERIES[5]),
    ]

    boxes = [draw_box(position * 182, 20, 165, 78, title, lines, colour)
             for position, (title, lines, colour) in enumerate(steps)]

    # a small arrow between each pair of boxes
    arrows = [draw_arrow(position * 182 + 166, 59, position * 182 + 180, 59)
              for position in range(len(steps) - 1)]

    return wrap_in_svg(1100, 110, "".join(boxes) + "".join(arrows))


def tables_diagram():
    """The 9 tables and the foreign keys that join them together."""
    blue = colours.SERIES[0]
    aqua = colours.SERIES[2]
    yellow = colours.SERIES[3]
    orange = colours.SERIES[1]
    green = colours.SERIES[5]

    drawing = ""

    # the three lookup tables, down the left
    drawing += draw_box(20, 20, 190, 92, "blood_groups",
                        ["blood_group  PK", "antigens, antibodies",
                         "population_pct"], blue)
    drawing += draw_box(20, 170, 190, 92, "compatibility",
                        ["patient_group  FK", "donor_group  FK",
                         "component  FK"], blue)
    drawing += draw_box(20, 320, 190, 92, "components",
                        ["component  PK", "shelf_life_days",
                         "volume_ml"], blue)

    # the donor side, along the top
    drawing += draw_box(290, 20, 190, 92, "donors",
                        ["donor_id  PK", "blood_group  FK",
                         "last_donation_date"], aqua)
    drawing += draw_box(560, 20, 190, 92, "donations",
                        ["donation_id  PK", "donor_id  FK",
                         "donation_date, Hb"], aqua)
    drawing += draw_box(830, 20, 190, 92, "blood_units",
                        ["unit_id  PK", "donation_id  FK",
                         "component, expires_on"], yellow)

    # the patient side, along the bottom
    drawing += draw_box(290, 320, 190, 92, "patients",
                        ["patient_id  PK", "blood_group  FK",
                         "ward"], orange)
    drawing += draw_box(560, 320, 190, 92, "blood_requests",
                        ["request_id  PK", "patient_id  FK",
                         "units_required"], orange)
    drawing += draw_box(830, 175, 190, 92, "issued_units",
                        ["issue_id  PK", "request_id  FK",
                         "unit_id  FK  UNIQUE"], green)

    # the arrows. An arrow points from the table that owns the key
    # towards the table that refers to it.
    drawing += draw_arrow(115, 112, 115, 168)               # groups -> compatibility
    drawing += draw_arrow(115, 318, 115, 266)               # components -> compatibility
    drawing += draw_arrow(211, 66, 288, 66, "1 to many")    # groups -> donors
    drawing += draw_arrow(481, 66, 558, 66, "1 to many")    # donors -> donations
    drawing += draw_arrow(751, 66, 828, 66, "1 to many")    # donations -> units
    drawing += draw_arrow(925, 112, 925, 173, "1 to many")  # units -> issued
    drawing += draw_arrow(481, 366, 558, 366, "1 to many")  # patients -> requests
    drawing += draw_arrow(751, 366, 828, 270, "1 to many")  # requests -> issued

    # a note about the keys that would make the picture too busy to draw
    drawing += ('<text x="290" y="440" fill="' + colours.TEXT_FAINT +
                '" font-size="11" font-family="' + FONT + '">'
                'donors, patients and blood_units also have a blood_group foreign key '
                'back to blood_groups</text>')

    return wrap_in_svg(1050, 455, drawing)
