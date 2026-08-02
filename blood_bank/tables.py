"""
tables.py
---------
Small helpers for working with the tables of data that come back from
the database.

These are HIGHER ORDER FUNCTIONS: functions that take another function
as one of their arguments. That is the main idea of functional
programming, and it saves writing the same for-loop over and over.

For example, instead of writing this in app.py:

    new_column = []
    for value in table["urgency"]:
        new_column.append(ICONS[value] + " " + value)
    table["Urgency"] = new_column

you write one line, and pass in the function that does the work:

    table = tables.label_column(table, "urgency", "Urgency",
                                lambda value: ICONS[value] + " " + value)

Every function here makes a COPY and gives the copy back. None of them
change the table you passed in, which is the other big idea of
functional programming - nothing is modified behind your back.
"""

from functools import reduce


def add_column(table, new_name, make_value):
    """Add a column worked out from each whole row.

    `make_value` is a function that is given one row and returns the
    value for that row.
    """
    copy = table.copy()
    copy[new_name] = [make_value(row) for index, row in table.iterrows()]
    return copy


def label_column(table, old_name, new_name, make_label):
    """Add a column made by running a function on one existing column.

    map() runs the function on every value and gives back the results.
    """
    copy = table.copy()
    copy[new_name] = list(map(make_label, table[old_name]))
    return copy


def keep_rows(table, test):
    """Keep only the rows that a test function says True for."""
    keep = [test(row) for index, row in table.iterrows()]
    return table[keep]


def count_where(table, test):
    """How many rows pass the test.

    filter() drops everything the test says False for, and len() counts
    what is left.
    """
    passed = filter(test, [row for index, row in table.iterrows()])
    return len(list(passed))


def total(numbers):
    """Add up a list of numbers using reduce().

    reduce() takes a function of two values and folds a whole list down
    into one value: ((0 + a) + b) + c ...
    """
    return reduce(lambda running_total, value: running_total + value, numbers, 0)


def rename(table, new_names):
    """Give the columns nicer names for the screen."""
    return table.rename(columns=new_names)


def as_rows(table):
    """Turn a table into a plain list of dictionaries.

    Useful when you want to loop over the rows with map or filter.
    """
    return [dict(row) for index, row in table.iterrows()]
