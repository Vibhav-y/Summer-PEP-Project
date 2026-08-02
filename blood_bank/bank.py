"""
bank.py
-------
Every job the blood bank does, written as a function.

This used to be one big class. It is now a module of functions, because
none of these jobs need to remember anything between calls - each one
asks the database a question and gives the answer back. That is the
functional way of doing it: data goes in, an answer comes out.

app.py calls them straight from the module:

    bank.stock_by_group()
    bank.find_matching_units("O+", "Red Cells")
    bank.issue_unit(request_id, unit_id, "Nurse Kadam")

The functions are grouped in the same order as the pages of the
dashboard, so a function is easy to find.
"""

import datetime

import pandas as pd

from . import database as db
from . import rules

# Used in a lot of the queries below. SQLite works out today's date.
TODAY = "date('now','localtime')"


# =====================================================================
#  1. OVERVIEW PAGE
# =====================================================================
# Each summary number is just a counting query, so they are kept
# together in a dictionary and run in one go by summary_numbers().
SUMMARY_QUERIES = {
    "units_in_stock":
        "SELECT COUNT(*) FROM v_available_units",
    "expiring_soon":
        "SELECT COUNT(*) FROM v_expiring_soon",
    "pending_requests":
        "SELECT COUNT(*) FROM blood_requests "
        "WHERE status IN ('Pending', 'Partly Done')",
    "emergency_requests":
        "SELECT COUNT(*) FROM blood_requests "
        "WHERE status IN ('Pending', 'Partly Done') AND urgency = 'Emergency'",
    "active_donors":
        "SELECT COUNT(*) FROM donors WHERE is_active = 1",
    "eligible_donors":
        "SELECT COUNT(*) FROM v_eligible_donors",
    "donations_30_days":
        "SELECT COUNT(*) FROM donations "
        "WHERE donation_date >= date(" + TODAY + ", '-30 day')",
    "issued_30_days":
        "SELECT COUNT(*) FROM issued_units "
        "WHERE date(issued_on) >= date(" + TODAY + ", '-30 day')",
    "wasted_units":
        "SELECT COUNT(*) FROM blood_units WHERE status IN ('Expired', 'Discarded')",
    "total_units_ever":
        "SELECT COUNT(*) FROM blood_units",
}


def summary_numbers():
    """The big numbers at the top of the dashboard.

    A dictionary comprehension runs every query in SUMMARY_QUERIES and
    builds a dictionary of the answers.
    """
    return {name: db.one_value(sql) for name, sql in SUMMARY_QUERIES.items()}


def stock_by_group():
    """How many bags of each blood group are in stock."""
    return db.query(
        "SELECT s.blood_group, s.units_available AS units, g.population_pct "
        "FROM v_stock_by_group s "
        "JOIN blood_groups g ON g.blood_group = s.blood_group "
        "ORDER BY units DESC")


def stock_by_component():
    """How many bags of each component are in stock."""
    return db.query(
        "SELECT component, COUNT(*) AS units "
        "FROM v_available_units "
        "GROUP BY component "
        "ORDER BY units DESC")


def stock_table():
    """The 8 x 4 grid of blood group against component."""
    return db.query("SELECT * FROM v_stock_summary")


def units_expiring_soon():
    return db.query("SELECT * FROM v_expiring_soon ORDER BY days_to_expiry")


def daily_collected_and_issued(days=30):
    """How many bags came in and went out on each of the last N days.

    The two queries only give back the days something actually
    happened, so a dictionary is built from each of them and then every
    date is looked up in turn - .get(day, 0) gives 0 for a quiet day.
    """
    collected = db.query("SELECT collected_on AS day, COUNT(*) AS total "
                         "FROM blood_units GROUP BY collected_on")
    issued = db.query("SELECT date(issued_on) AS day, COUNT(*) AS total "
                      "FROM issued_units GROUP BY date(issued_on)")

    collected_by_day = dict(zip(collected["day"], collected["total"]))
    issued_by_day = dict(zip(issued["day"], issued["total"]))

    today = datetime.date.today()
    every_day = [str(today - datetime.timedelta(days=step))
                 for step in range(days, -1, -1)]        # oldest day first

    return pd.DataFrame([{"day": day,
                          "collected": collected_by_day.get(day, 0),
                          "issued": issued_by_day.get(day, 0)}
                         for day in every_day])


# =====================================================================
#  2. INVENTORY PAGE
# =====================================================================
UNIT_COLUMNS = (
    "SELECT u.unit_id, u.unit_code, u.blood_group, u.component, u.volume_ml, "
    "       u.collected_on, u.expires_on, "
    "       CAST(julianday(u.expires_on) - julianday(" + TODAY + ") AS INTEGER) "
    "           AS days_to_expiry, "
    "       u.status, u.storage_location, d.full_name AS donor_name "
    "FROM blood_units u "
    "JOIN donations dn ON dn.donation_id = u.donation_id "
    "JOIN donors    d  ON d.donor_id     = dn.donor_id ")


def find_units(status="Available", blood_group="All", component="All"):
    """Search the bags. 'All' means do not filter on that column.

    The three filters are put in a list of (SQL, value) pairs, and the
    ones set to 'All' are dropped with a comprehension. Then the pieces
    are joined together with AND. This is shorter and safer than
    building the string with a chain of if statements.
    """
    possible_filters = [
        ("u.status = ?", status),
        ("u.blood_group = ?", blood_group),
        ("u.component = ?", component),
    ]
    chosen = [(condition, value) for condition, value in possible_filters
              if value != "All"]

    conditions = [condition for condition, value in chosen]
    values = tuple(value for condition, value in chosen)

    where = ""
    if len(conditions) > 0:
        where = "WHERE " + " AND ".join(conditions) + " "

    return db.query(UNIT_COLUMNS + where + "ORDER BY u.expires_on", values)


def expire_old_units():
    """Mark every out of date bag as Expired. Gives back how many."""
    return db.command(
        "UPDATE blood_units SET status = 'Expired' "
        "WHERE status = 'Available' AND expires_on < " + TODAY)


# =====================================================================
#  3. COMPATIBILITY AND MATCHING PAGE
# =====================================================================
def find_matching_units(patient_group, component):
    """All the bags this patient could safely be given.

    The database does the matching: the stock is joined onto the
    `compatibility` table. Bags of the patient's exact blood group come
    first, then the ones that expire soonest, which is called FEFO -
    First Expiry, First Out.
    """
    return db.query(
        "SELECT u.unit_id, u.unit_code, u.blood_group, u.component, u.volume_ml, "
        "       u.expires_on, u.days_to_expiry, u.storage_location, u.donor_name, "
        "       CASE WHEN u.blood_group = ? THEN 1 ELSE 0 END AS exact_match "
        "FROM v_available_units u "
        "JOIN compatibility c ON c.donor_group = u.blood_group "
        "                    AND c.component   = u.component "
        "WHERE c.patient_group = ? "
        "  AND u.component     = ? "
        "ORDER BY exact_match DESC, u.expires_on",
        (patient_group, patient_group, component))


def issue_unit(request_id, unit_id, issued_by):
    """Hand one bag over for one request.

    Nothing is checked here in Python. The three triggers on the
    issued_units table refuse the insert if the bag is already used,
    has expired, or is not compatible with the patient - and then they
    mark the bag as Issued and update the request.
    """
    db.command(
        "INSERT INTO issued_units (request_id, unit_id, issued_on, issued_by) "
        "VALUES (?, ?, datetime('now','localtime'), ?)",
        (request_id, unit_id, issued_by))


def compatibility_rows(component):
    """Read the saved rules back out of the database."""
    return db.query(
        "SELECT patient_group, donor_group FROM compatibility "
        "WHERE component = ? ORDER BY patient_group",
        (component,))


# =====================================================================
#  4. REQUESTS PAGE
# =====================================================================
def request_queue():
    """Requests still waiting, most urgent first."""
    return db.query("SELECT * FROM v_request_queue")


def all_requests(limit=200):
    return db.query(
        "SELECT r.request_id, p.full_name AS patient_name, p.blood_group, p.ward, "
        "       r.component, r.units_required, "
        "       (SELECT COUNT(*) FROM issued_units i "
        "         WHERE i.request_id = r.request_id) AS units_issued, "
        "       r.urgency, r.requested_on, r.required_by, "
        "       r.requesting_doctor, r.status "
        "FROM blood_requests r "
        "JOIN patients p ON p.patient_id = r.patient_id "
        "ORDER BY r.requested_on DESC LIMIT ?",
        (limit,))


def all_patients():
    return db.query(
        "SELECT patient_id, full_name, gender, age, blood_group, ward, admitted_on "
        "FROM patients ORDER BY admitted_on DESC")


def add_patient(patient):
    """Save a Patient object into the database."""
    return db.command(
        "INSERT INTO patients (full_name, gender, age, blood_group, ward, admitted_on) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (patient.full_name, patient.gender, patient.age, patient.blood_group,
         patient.ward, str(patient.admitted_on)))


def create_request(patient_id, component, units_required, urgency,
                   required_by, doctor):
    return db.command(
        "INSERT INTO blood_requests (patient_id, component, units_required, urgency, "
        "                            requested_on, required_by, requesting_doctor) "
        "VALUES (?, ?, ?, ?, datetime('now','localtime'), ?, ?)",
        (patient_id, component, units_required, urgency, str(required_by), doctor))


def cancel_request(request_id):
    db.command("UPDATE blood_requests SET status = 'Cancelled' WHERE request_id = ?",
               (request_id,))


def fulfilment_numbers():
    """How well the blood bank is keeping up with the wards."""
    total = db.one_value("SELECT COUNT(*) FROM blood_requests")
    done = db.one_value(
        "SELECT COUNT(*) FROM blood_requests WHERE status = 'Fulfilled'")

    average_hours = db.one_value(
        "SELECT ROUND(AVG((julianday(first_issue) - julianday(requested_on)) * 24), 1) "
        "FROM blood_requests r "
        "JOIN (SELECT request_id, MIN(issued_on) AS first_issue "
        "        FROM issued_units GROUP BY request_id) i "
        "  ON i.request_id = r.request_id")

    rate = 0
    if total > 0:
        rate = round(100 * done / total, 1)

    return {"total": total, "fulfilled": done, "rate": rate,
            "average_hours": average_hours}


# =====================================================================
#  5. DONORS PAGE
# =====================================================================
DONOR_COLUMNS = (
    "SELECT donor_id, full_name, blood_group, gender, age, city, phone, email, "
    "       weight_kg, last_donation_date, total_donations, is_active, "
    "       eligible_now, days_since_last "
    "FROM v_donor_status ")


def find_donors(search="", blood_group="All", only_eligible=False):
    """Search the donor register. Built the same way as find_units()."""
    possible_filters = [
        ("(full_name LIKE ? OR phone LIKE ? OR city LIKE ?)", search),
        ("blood_group = ?", blood_group),
        ("eligible_now = 1", only_eligible),
    ]
    skip = ["", "All", False]
    chosen = [(condition, value) for condition, value in possible_filters
              if value not in skip]

    conditions = [condition for condition, value in chosen]

    # the search box fills three ? marks, and "only eligible" fills none
    values = []
    if search != "":
        values = values + ["%" + search + "%"] * 3
    if blood_group != "All":
        values.append(blood_group)

    where = ""
    if len(conditions) > 0:
        where = "WHERE " + " AND ".join(conditions) + " "

    return db.query(DONOR_COLUMNS + where + "ORDER BY full_name", tuple(values))


def get_donor(donor_id):
    """Read one donor out of the database as a Donor object."""
    from .models import Donor            # imported here to avoid a loop

    found = db.query("SELECT * FROM donors WHERE donor_id = ?", (donor_id,))
    if len(found) == 0:
        return None

    row = found.iloc[0]
    return Donor(row["full_name"], row["gender"], row["blood_group"],
                 row["date_of_birth"], row["phone"], row["city"],
                 row["weight_kg"], row["email"], row["last_donation_date"],
                 int(row["total_donations"]), row["is_active"] == 1,
                 donor_id=int(row["donor_id"]))


def register_donor(donor):
    """Save a Donor object into the database."""
    return db.command(
        "INSERT INTO donors (full_name, gender, date_of_birth, blood_group, phone, "
        "                    email, city, weight_kg, registered_on) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, " + TODAY + ")",
        (donor.full_name, donor.gender, str(donor.date_of_birth), donor.blood_group,
         donor.phone, donor.email, donor.city, donor.weight_kg))


def record_donation(donor_id, donation_date, hemoglobin, components,
                    collected_by, camp_name=""):
    """Save a donation and make one bag for each component chosen.

    The expiry date of each bag comes from rules.expiry_date(), so the
    shelf life rule is written down in only one place.
    The donor's own record is brought up to date by a trigger.
    """
    donation_id = db.command(
        "INSERT INTO donations (donor_id, donation_date, volume_ml, hemoglobin_gdl, "
        "                       camp_name, collected_by) "
        "VALUES (?, ?, 450, ?, ?, ?)",
        (donor_id, str(donation_date), hemoglobin, camp_name, collected_by))

    blood_group = db.one_value(
        "SELECT blood_group FROM donors WHERE donor_id = ?", (donor_id,))

    shelf = "FRIDGE-A / R" + str((donation_id % 6) + 1)

    # one row per component, numbered from 1, built in a comprehension
    new_bags = [(
        "BB" + str(donation_id).zfill(5) + "-" + str(number),
        donation_id,
        blood_group,
        component,
        rules.VOLUME_ML[component],
        str(donation_date),
        str(rules.expiry_date(component, donation_date)),
        shelf,
    ) for number, component in enumerate(components, start=1)]

    db.command_many(
        "INSERT INTO blood_units (unit_code, donation_id, blood_group, component, "
        "                         volume_ml, collected_on, expires_on, "
        "                         storage_location) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        new_bags)

    return donation_id, len(new_bags)


def top_donors(limit=10):
    return db.query("SELECT * FROM v_donor_leaderboard LIMIT ?", (limit,))


def eligible_donors_of_group(blood_group):
    """Who could we phone if we run out of this blood group?"""
    return db.query(
        "SELECT full_name, blood_group, phone, city, last_donation_date, "
        "       total_donations "
        "FROM v_eligible_donors WHERE blood_group = ? "
        "ORDER BY total_donations DESC LIMIT 15",
        (blood_group,))


# =====================================================================
#  6. ANALYTICS PAGE
# =====================================================================
def donations_per_month(months=12):
    return db.query(
        "SELECT strftime('%Y-%m', donation_date) AS month, COUNT(*) AS donations "
        "FROM donations "
        "WHERE donation_date >= date(" + TODAY + ", ?) "
        "GROUP BY month ORDER BY month",
        ("-" + str(months) + " month",))


def supply_vs_demand():
    return db.query("SELECT * FROM v_supply_vs_demand ORDER BY blood_group")


def wastage_by_component():
    return db.query(
        "SELECT c.component, "
        "       COUNT(u.unit_id) AS total_units, "
        "       SUM(CASE WHEN u.status IN ('Expired','Discarded') THEN 1 ELSE 0 END) "
        "           AS wasted, "
        "       c.shelf_life_days "
        "FROM components c "
        "LEFT JOIN blood_units u ON u.component = c.component "
        "GROUP BY c.component "
        "ORDER BY c.shelf_life_days")


def donor_group_spread():
    """Our donors' blood groups next to the real population figures."""
    return db.query(
        "SELECT g.blood_group, COUNT(d.donor_id) AS donors, g.population_pct "
        "FROM blood_groups g "
        "LEFT JOIN donors d ON d.blood_group = g.blood_group "
        "GROUP BY g.blood_group ORDER BY g.blood_group")


def donors_per_city():
    return db.query(
        "SELECT city, COUNT(*) AS donors, SUM(eligible_now) AS eligible "
        "FROM v_donor_status GROUP BY city ORDER BY donors DESC")


def demand_per_ward():
    return db.query(
        "SELECT p.ward, SUM(r.units_required) AS units_requested, "
        "       COUNT(*) AS requests "
        "FROM blood_requests r "
        "JOIN patients p ON p.patient_id = r.patient_id "
        "GROUP BY p.ward ORDER BY units_requested DESC")


def requests_by_urgency():
    return db.query(
        "SELECT urgency, COUNT(*) AS requests, "
        "       SUM(CASE WHEN status = 'Fulfilled' THEN 1 ELSE 0 END) AS fulfilled "
        "FROM blood_requests GROUP BY urgency "
        "ORDER BY CASE urgency WHEN 'Emergency' THEN 1 "
        "                      WHEN 'Urgent' THEN 2 ELSE 3 END")


def donor_age_bands():
    return db.query(
        "SELECT CASE WHEN age < 25 THEN '18-24' "
        "            WHEN age < 35 THEN '25-34' "
        "            WHEN age < 45 THEN '35-44' "
        "            WHEN age < 55 THEN '45-54' "
        "            ELSE '55-65' END AS age_band, "
        "       COUNT(*) AS donors "
        "FROM v_donor_status GROUP BY age_band ORDER BY age_band")


# =====================================================================
#  7. HOW IT WORKS PAGE
# =====================================================================
TABLE_NOTES = {
    "blood_groups": "the 8 blood groups and their antigens",
    "components": "the 4 parts blood is split into",
    "compatibility": "every safe patient / donor / component combination",
    "donors": "the donor register",
    "donations": "one row each time somebody donates",
    "blood_units": "the individual bags, with expiry and status",
    "patients": "patients admitted in the hospital",
    "blood_requests": "blood asked for by a ward",
    "issued_units": "which bag was given for which request",
}


def table_row_counts():
    """How many rows are in each table right now."""
    return pd.DataFrame([
        {"Table": table_name,
         "Rows": db.one_value("SELECT COUNT(*) FROM " + table_name),
         "What it holds": note}
        for table_name, note in TABLE_NOTES.items()])


def list_sql_objects(kind):
    """List the views or the triggers stored in the database file."""
    return db.query(
        "SELECT name FROM sqlite_master WHERE type = ? ORDER BY name", (kind,))


def get_sql_of(name):
    """The real CREATE statement of a view or a trigger."""
    return db.one_value("SELECT sql FROM sqlite_master WHERE name = ?", (name,))


def component_information():
    """The components table, shown on the How it works page."""
    return db.query(
        "SELECT component, shelf_life_days, volume_ml, description "
        "FROM components ORDER BY shelf_life_days")
