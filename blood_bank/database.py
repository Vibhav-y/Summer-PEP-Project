"""
database.py
-----------
Everything that talks to the SQLite file.

This is a MODULE OF FUNCTIONS, not a class. There is only ever one
database file in this project, so there is nothing an object would need
to remember - the file name is the constant DB_FILE below.

Four functions do all the work, and the rest of the project only ever
uses these:

    query(sql)         -> a table of results
    one_value(sql)     -> a single value, e.g. a COUNT
    command(sql)       -> INSERT / UPDATE / DELETE
    command_many(sql)  -> the same INSERT for a whole list of rows

Every one of them opens the connection, does its job, and closes the
connection again, so nothing is left open by accident.
"""

import os
import sqlite3

import pandas as pd

# The folder this project is in, worked out from where this file is, so
# the program works no matter which folder you start it from.
PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_FILE = os.path.join(PROJECT_FOLDER, "blood_bank.db")
SQL_FOLDER = os.path.join(PROJECT_FOLDER, "sql")


class DatabaseError(Exception):
    """Our own error type, so the dashboard can show a neat message.

    This is the one class in the file. Python needs errors to be
    classes, so there is no way around it here.
    """
    pass


# =====================================================================
#  Opening the database
# =====================================================================
def connect():
    """Open the database file and give back the connection."""
    connection = sqlite3.connect(DB_FILE)
    # Rows come back like dictionaries, so we can write row["name"]
    connection.row_factory = sqlite3.Row
    # SQLite only checks foreign keys if you switch this on
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def database_exists():
    """True if the database file has been made and has tables in it."""
    if not os.path.exists(DB_FILE):
        return False

    found = query("SELECT name FROM sqlite_master "
                  "WHERE type = 'table' AND name = 'blood_units'")
    return len(found) > 0


def delete_database_file():
    """Delete the file, so setup_database.py can start from scratch."""
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)


# =====================================================================
#  Reading
# =====================================================================
def query(sql, values=()):
    """Run a SELECT and give back the answer as a table (a DataFrame)."""
    connection = connect()
    try:
        cursor = connection.execute(sql, values)
        rows = cursor.fetchall()
        column_names = [column[0] for column in cursor.description]
    except sqlite3.Error as error:
        raise DatabaseError(friendly_message(error))
    finally:
        connection.close()

    return pd.DataFrame([dict(row) for row in rows], columns=column_names)


def one_value(sql, values=()):
    """Run a SELECT that gives back a single value, such as COUNT(*)."""
    connection = connect()
    try:
        row = connection.execute(sql, values).fetchone()
    except sqlite3.Error as error:
        raise DatabaseError(friendly_message(error))
    finally:
        connection.close()

    if row is None:
        return 0
    return row[0]


# =====================================================================
#  Writing
# =====================================================================
def command(sql, values=()):
    """Run an INSERT, UPDATE or DELETE.

    Gives back the id of the new row (after an INSERT) or how many rows
    were changed (after an UPDATE or DELETE).
    """
    connection = connect()
    try:
        cursor = connection.execute(sql, values)
        connection.commit()
        if cursor.lastrowid:
            return cursor.lastrowid
        return cursor.rowcount
    except sqlite3.Error as error:
        connection.rollback()          # undo it if anything went wrong
        raise DatabaseError(friendly_message(error))
    finally:
        connection.close()


def command_many(sql, list_of_values):
    """Run the same INSERT for a whole list of rows at once."""
    connection = connect()
    try:
        connection.executemany(sql, list_of_values)
        connection.commit()
    except sqlite3.Error as error:
        connection.rollback()
        raise DatabaseError(friendly_message(error))
    finally:
        connection.close()


def run_sql_file(file_name):
    """Run one of the scripts in the sql folder."""
    path = os.path.join(SQL_FOLDER, file_name)

    sql_file = open(path, "r", encoding="utf-8")
    script = sql_file.read()
    sql_file.close()

    connection = connect()
    try:
        connection.executescript(script)
        connection.commit()
    except sqlite3.Error as error:
        connection.rollback()
        raise DatabaseError(str(error) + "  (while running " + file_name + ")")
    finally:
        connection.close()


# =====================================================================
#  Turning SQLite's errors into plain English
# =====================================================================
# A dictionary is used instead of an if / elif chain: the key is a bit
# of the technical message, the value is what to show on screen.
FRIENDLY_MESSAGES = {
    "donors.phone": "A donor with that phone number is already registered.",
    "issued_units.unit_id": "That unit has already been issued to someone else.",
    "hemoglobin_gdl": "Haemoglobin must be at least 12.5 g/dL.",
    "weight_kg": "A donor must weigh at least 45 kg.",
}


def friendly_message(error):
    """Swap a technical SQLite message for a readable one.

    The messages our own triggers produce are already plain English, so
    those come through unchanged.
    """
    message = str(error)

    for technical_words in FRIENDLY_MESSAGES:
        if technical_words in message:
            return FRIENDLY_MESSAGES[technical_words]

    return message
