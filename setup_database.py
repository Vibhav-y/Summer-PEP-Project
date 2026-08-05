"""
setup_database.py
-----------------
Run this ONCE before starting the dashboard:

    python setup_database.py

It builds the database from scratch, in five steps:

    step 1  run sql/01_tables.sql          -> the 9 tables
    step 2  insert the compatibility rules -> worked out by rules.py
    step 3  make up donors, donations and bags
    step 4  make up patients, requests and issued bags
    step 5  run sql/02_views_triggers.sql  -> the views and triggers

The made-up data is created BEFORE the triggers, so the history can be
written exactly as we want it. From then on the triggers look after
everything the dashboard does.
"""

import datetime
import random

from blood_bank import database as db
from blood_bank import rules
from blood_bank.database import DatabaseError

# Using a seed means the same "random" data is made every time, so the
# numbers in your report still match the screen tomorrow.
random.seed(2026)

TODAY = datetime.date.today()

# How much sample data to make
NUMBER_OF_DONORS = 260
NUMBER_OF_DONATION_TRIES = 900
NUMBER_OF_PATIENTS = 140
NUMBER_OF_REQUESTS = 220

# Lists used to make up realistic looking names and places
MALE_NAMES = ["Aarav", "Vihaan", "Arjun", "Rohan", "Karan", "Aditya", "Ishaan",
              "Kabir", "Rahul", "Nikhil", "Siddharth", "Manav", "Yash",
              "Devansh", "Tanmay", "Harsh", "Pranav", "Aryan", "Rishab", "Varun"]
FEMALE_NAMES = ["Ananya", "Diya", "Saanvi", "Aadhya", "Kavya", "Isha", "Meera",
                "Riya", "Nisha", "Tanvi", "Sneha", "Pooja", "Shruti", "Anjali",
                "Neha", "Ira", "Aditi", "Priya", "Lakshmi", "Radhika"]
SURNAMES = ["Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Singh", "Gupta",
            "Mehta", "Joshi", "Kulkarni", "Desai", "Bose", "Chatterjee", "Rao",
            "Malhotra", "Kapoor", "Menon", "Pillai", "Chauhan"]
CITIES = ["Mumbai", "Pune", "Nashik", "Thane", "Nagpur", "Aurangabad",
          "Kolhapur", "Solapur"]
WARDS = ["ICU", "General Surgery", "Maternity", "Oncology", "Emergency",
         "Orthopaedics", "Paediatrics", "Dialysis"]
DOCTORS = ["Dr. S. Menon", "Dr. A. Kulkarni", "Dr. P. Raghavan", "Dr. N. Bhatt",
           "Dr. K. Deshmukh", "Dr. M. Fernandes", "Dr. R. Iyer"]
STAFF = ["Nurse Fernandes", "Nurse Pawar", "Tech. Salunke", "Tech. Dsouza",
         "Nurse Kadam"]
CAMPS = ["", "", "", "College Blood Drive", "IT Park Camp", "Rotary Club Camp",
         "Municipal Camp", "Temple Trust Camp"]

# How common each blood group is in India. Using these numbers instead
# of picking at random makes the charts look like a real blood bank,
# where O+ and B+ are common and AB- is rare.
GROUP_CHANCES = {"O+": 37.12, "B+": 32.26, "A+": 22.88, "AB+": 4.83,
                 "O-": 1.43, "B-": 0.57, "A-": 0.57, "AB-": 0.34}


# =====================================================================
#  Small helpers
# =====================================================================
def random_blood_group():
    groups = list(GROUP_CHANCES.keys())
    chances = list(GROUP_CHANCES.values())
    return random.choices(groups, weights=chances)[0]


def random_name(gender):
    if gender == "Male":
        first_name = random.choice(MALE_NAMES)
    else:
        first_name = random.choice(FEMALE_NAMES)
    return first_name + " " + random.choice(SURNAMES)


def date_days_ago(days):
    return TODAY - datetime.timedelta(days=days)


def recent_random_day():
    """A day in the last year, but more likely to be a recent one.

    Picking two random numbers and keeping the smaller one gives more
    recent dates, so the donations chart slopes upwards like a blood
    bank that is growing.
    """
    return min(random.randint(0, 364), random.randint(0, 364))


# =====================================================================
#  STEP 1 - the tables
# =====================================================================
def create_tables():
    print("  Step 1: creating the 9 tables ...")
    db.delete_database_file()                 # start from a completely clean file
    db.run_sql_file("01_tables.sql")


# =====================================================================
#  STEP 2 - the compatibility rules
# =====================================================================
def insert_compatibility_rules():
    safe_combinations = rules.all_safe_combinations()
    db.command_many(
        "INSERT INTO compatibility (patient_group, donor_group, component) "
        "VALUES (?, ?, ?)",
        safe_combinations)
    print("  Step 2: inserted " + str(len(safe_combinations)) + " compatibility rules")


# =====================================================================
#  STEP 3 - donors, donations, and the bags made from them
# =====================================================================
def create_donors():
    """Make up the donor register. Returns a list of donor dictionaries."""
    donors = []
    used_phone_numbers = []

    for count in range(NUMBER_OF_DONORS):
        gender = random.choices(["Male", "Female", "Other"], weights=[58, 41, 1])[0]
        age = random.randint(18, 64)
        name = random_name(gender)

        # keep making a phone number until we get one nobody else has
        phone = ""
        while phone == "" or phone in used_phone_numbers:
            phone = "9"
            for digit in range(9):
                phone = phone + str(random.randint(0, 9))
        used_phone_numbers.append(phone)

        is_active = 1
        if random.random() < 0.08:
            is_active = 0

        donors.append({
            "name": name,
            "gender": gender,
            "date_of_birth": date_days_ago(age * 365 + random.randint(0, 364)),
            "blood_group": random_blood_group(),
            "phone": phone,
            "email": name.lower().replace(" ", ".") + str(random.randint(1, 99))
                     + "@mail.com",
            "city": random.choices(CITIES, weights=[30, 22, 10, 12, 10, 6, 5, 5])[0],
            "weight_kg": round(random.uniform(48, 92), 1),
            "is_active": is_active,
            "registered_on": date_days_ago(random.randint(30, 1400)),
        })

    rows_to_insert = [(donor["name"], donor["gender"], str(donor["date_of_birth"]),
                       donor["blood_group"], donor["phone"], donor["email"],
                       donor["city"], donor["weight_kg"], donor["is_active"],
                       str(donor["registered_on"]))
                      for donor in donors]

    db.command_many(
        "INSERT INTO donors (full_name, gender, date_of_birth, blood_group, phone, "
        "                    email, city, weight_kg, is_active, registered_on) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        rows_to_insert)

    # Read back the ids the database gave them, and remember each one
    id_table = db.query("SELECT donor_id FROM donors ORDER BY donor_id")
    position = 0
    for donor in donors:
        donor["donor_id"] = int(id_table["donor_id"][position])
        position = position + 1

    print("  Step 3: created " + str(len(donors)) + " donors")
    return donors


def create_donations_and_units(donors):
    """Make up the donations, then make the bags from them."""
    donations = []
    last_donation_day = {}          # donor_id -> the date they last donated

    for count in range(NUMBER_OF_DONATION_TRIES):
        donor = random.choice(donors)
        donor_id = donor["donor_id"]
        donation_date = date_days_ago(recent_random_day())

        # A donor must wait 90 days between donations, so skip this one
        # if they gave blood too recently.
        if donor_id in last_donation_day:
            gap = abs((donation_date - last_donation_day[donor_id]).days)
            if gap < 90:
                continue
            if donation_date > last_donation_day[donor_id]:
                last_donation_day[donor_id] = donation_date
        else:
            last_donation_day[donor_id] = donation_date

        donations.append({
            "donor_id": donor_id,
            "blood_group": donor["blood_group"],
            "date": donation_date,
            "hemoglobin": round(random.uniform(12.5, 16.8), 1),
            "camp": random.choice(CAMPS),
            "staff": random.choice(STAFF),
        })

    # oldest donation first, so the ids run in date order
    donations.sort(key=lambda donation: donation["date"])

    rows_to_insert = [(donation["donor_id"], str(donation["date"]),
                       donation["hemoglobin"], donation["camp"], donation["staff"])
                      for donation in donations]

    db.command_many(
        "INSERT INTO donations (donor_id, donation_date, volume_ml, hemoglobin_gdl, "
        "                       camp_name, collected_by) "
        "VALUES (?, ?, 450, ?, ?, ?)",
        rows_to_insert)

    id_table = db.query("SELECT donation_id FROM donations ORDER BY donation_id")
    position = 0
    for donation in donations:
        donation["donation_id"] = int(id_table["donation_id"][position])
        position = position + 1

    # The trigger that keeps a donor's totals up to date does not exist
    # yet, so work the totals out here instead.
    update_donor_totals(donations)

    units = create_units_from_donations(donations)
    print("          created " + str(len(donations)) + " donations and "
          + str(len(units)) + " bags")
    return units


def update_donor_totals(donations):
    """Count each donor's donations and find their most recent one."""
    totals = {}         # donor_id -> [how many, latest date]

    for donation in donations:
        donor_id = donation["donor_id"]
        if donor_id not in totals:
            totals[donor_id] = [0, donation["date"]]
        totals[donor_id][0] = totals[donor_id][0] + 1
        if donation["date"] > totals[donor_id][1]:
            totals[donor_id][1] = donation["date"]

    rows_to_update = [(how_many, str(latest_date), donor_id)
                      for donor_id, (how_many, latest_date) in totals.items()]

    db.command_many(
        "UPDATE donors SET total_donations = ?, last_donation_date = ? "
        "WHERE donor_id = ?",
        rows_to_update)


def create_units_from_donations(donations):
    """Split each donation into bags. Returns a list of bag dictionaries.

    Most donations are split into red cells and plasma, and sometimes
    platelets too. A few are kept as whole blood.
    """
    units = []

    for donation in donations:
        if random.random() < 0.18:
            components = ["Whole Blood"]
        else:
            components = ["Red Cells", "Plasma"]
            if random.random() < 0.45:
                components.append("Platelets")

        bag_number = 1
        for component in components:
            collected_on = donation["date"]
            expires_on = collected_on + datetime.timedelta(
                days=rules.SHELF_LIFE_DAYS[component])

            units.append({
                "unit_code": "BB" + str(donation["donation_id"]).zfill(5)
                             + "-" + str(bag_number),
                "donation_id": donation["donation_id"],
                "blood_group": donation["blood_group"],
                "component": component,
                "volume_ml": rules.VOLUME_ML[component],
                "collected_on": collected_on,
                "expires_on": expires_on,
                "status": "Available",
                "storage": "FRIDGE-A / R" + str((donation["donation_id"] % 6) + 1),
            })
            bag_number = bag_number + 1

    return units


# =====================================================================
#  STEP 4 - patients, requests, and the bags issued to them
# =====================================================================
def create_patients():
    patients = []

    for count in range(NUMBER_OF_PATIENTS):
        gender = random.choice(["Male", "Female"])
        patients.append({
            "name": random_name(gender),
            "gender": gender,
            "age": random.randint(2, 88),
            "blood_group": random_blood_group(),
            "ward": random.choice(WARDS),
            "admitted_on": date_days_ago(random.randint(0, 120)),
        })

    rows_to_insert = [(patient["name"], patient["gender"], patient["age"],
                       patient["blood_group"], patient["ward"],
                       str(patient["admitted_on"]))
                      for patient in patients]

    db.command_many(
        "INSERT INTO patients (full_name, gender, age, blood_group, ward, admitted_on) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        rows_to_insert)

    id_table = db.query("SELECT patient_id FROM patients ORDER BY patient_id")
    position = 0
    for patient in patients:
        patient["patient_id"] = int(id_table["patient_id"][position])
        position = position + 1

    print("  Step 4: created " + str(len(patients)) + " patients")
    return patients


def create_requests(patients):
    """Make up the ward requests. Nothing is saved to the database yet."""
    requests = []

    for count in range(NUMBER_OF_REQUESTS):
        patient = random.choice(patients)
        days_back = random.randint(0, 120)
        hour = random.randint(6, 22)
        minute = random.choice([0, 15, 30, 45])
        requested_on = datetime.datetime.combine(date_days_ago(days_back),
                                                 datetime.time(hour, minute))

        urgency = random.choices(["Routine", "Urgent", "Emergency"],
                                 weights=[60, 28, 12])[0]
        if urgency == "Emergency":
            days_allowed = 0
        elif urgency == "Urgent":
            days_allowed = 1
        else:
            days_allowed = 4

        component = random.choices(["Red Cells", "Whole Blood", "Plasma", "Platelets"],
                                   weights=[52, 16, 20, 12])[0]

        requests.append({
            "patient": patient,
            "component": component,
            "units_required": random.choices([1, 2, 3, 4], weights=[52, 30, 13, 5])[0],
            "urgency": urgency,
            "requested_on": requested_on,
            "required_by": (requested_on + datetime.timedelta(days=days_allowed)).date(),
            "doctor": random.choice(DOCTORS),
            "status": "Pending",
        })

    requests.sort(key=lambda request: request["requested_on"])
    return requests


def match_units_to_requests(requests, units):
    """Decide which bag was given for which request.

    This copies exactly what the dashboard does: only compatible bags,
    and the bag that expires soonest is used first (FEFO). The bags and
    the requests are updated as we go, and the list of issues is
    returned so it can be saved.
    """
    issues = []
    used_units = []

    for request_number in range(len(requests)):
        request = requests[request_number]

        # about 1 in 5 requests never got any blood
        if random.random() > 0.82:
            if random.random() < 0.25:
                request["status"] = "Cancelled"
            continue

        issue_time = request["requested_on"] + datetime.timedelta(
            hours=random.randint(1, 20))

        wanted = request["units_required"]
        if random.random() < 0.15:          # sometimes stock ran short
            wanted = wanted - 1
            if wanted < 1:
                wanted = 1

        # find every bag that would have worked on that day
        possible_units = []
        for unit_number in range(len(units)):
            if unit_number in used_units:
                continue

            unit = units[unit_number]
            if unit["component"] != request["component"]:
                continue
            if unit["collected_on"] > issue_time.date():
                continue
            if unit["expires_on"] < issue_time.date():
                continue
            if not rules.is_compatible(unit["blood_group"],
                                       request["patient"]["blood_group"],
                                       request["component"]):
                continue

            possible_units.append(unit_number)

        # FEFO: use the bag that expires soonest first
        possible_units.sort(key=lambda number: units[number]["expires_on"])
        chosen_units = possible_units[:wanted]

        for unit_number in chosen_units:
            used_units.append(unit_number)
            units[unit_number]["status"] = "Issued"
            issues.append({
                "request_number": request_number,
                "unit_number": unit_number,
                "issued_on": issue_time,
                "issued_by": random.choice(STAFF),
            })

        if len(chosen_units) == 0:
            request["status"] = "Pending"
        elif len(chosen_units) >= request["units_required"]:
            request["status"] = "Fulfilled"
        else:
            request["status"] = "Partly Done"

    return issues


def expire_leftover_units(units):
    """A bag that was never used and is now out of date has been wasted."""
    for unit in units:
        if unit["status"] == "Available" and unit["expires_on"] < TODAY:
            if random.random() < 0.25:
                unit["status"] = "Discarded"
            else:
                unit["status"] = "Expired"


def save_units_requests_and_issues(units, requests, issues):
    """Write the bags, the requests and the issues into the database."""
    unit_rows = [(unit["unit_code"], unit["donation_id"], unit["blood_group"],
                  unit["component"], unit["volume_ml"], str(unit["collected_on"]),
                  str(unit["expires_on"]), unit["status"], unit["storage"])
                 for unit in units]

    db.command_many(
        "INSERT INTO blood_units (unit_code, donation_id, blood_group, component, "
        "                         volume_ml, collected_on, expires_on, status, "
        "                         storage_location) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        unit_rows)

    request_rows = [(request["patient"]["patient_id"], request["component"],
                     request["units_required"], request["urgency"],
                     str(request["requested_on"]), str(request["required_by"]),
                     request["doctor"], request["status"])
                    for request in requests]

    db.command_many(
        "INSERT INTO blood_requests (patient_id, component, units_required, urgency, "
        "                            requested_on, required_by, requesting_doctor, "
        "                            status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        request_rows)

    # The database gave every bag and every request an id. Read them
    # back, so the issues can point at the right ones.
    unit_ids = db.query("SELECT unit_id FROM blood_units ORDER BY unit_id")["unit_id"]
    request_ids = db.query(
        "SELECT request_id FROM blood_requests ORDER BY request_id")["request_id"]

    issue_rows = [(int(request_ids[issue["request_number"]]),
                   int(unit_ids[issue["unit_number"]]),
                   str(issue["issued_on"]), issue["issued_by"])
                  for issue in issues]

    db.command_many(
        "INSERT INTO issued_units (request_id, unit_id, issued_on, issued_by) "
        "VALUES (?, ?, ?, ?)",
        issue_rows)

    print("          created " + str(len(requests)) + " requests and issued "
          + str(len(issues)) + " bags")


# =====================================================================
#  STEP 5 - the views and the triggers
# =====================================================================
def create_views_and_triggers():
    print("  Step 5: creating the views and the triggers ...")
    db.run_sql_file("02_views_triggers.sql")


# =====================================================================
#  The main program
# =====================================================================
def main():
    """Build the whole database. Gives back True if it worked.

    app.py calls this too, so that the dashboard can build the database
    by itself the first time it is opened (for example when the project
    is deployed to Streamlit Community Cloud, where nobody can run this
    script by hand).
    """
    print("")
    print("=== Building the blood bank database ===")
    print("")

    try:
        create_tables()
        insert_compatibility_rules()

        donors = create_donors()
        units = create_donations_and_units(donors)

        patients = create_patients()
        requests = create_requests(patients)
        issues = match_units_to_requests(requests, units)
        expire_leftover_units(units)
        save_units_requests_and_issues(units, requests, issues)

        create_views_and_triggers()

    except DatabaseError as error:
        print("")
        print("Something went wrong:")
        print("  " + str(error))
        return False

    in_stock = db.one_value("SELECT COUNT(*) FROM v_available_units")
    print("")
    print("Done. blood_bank.db is ready, with " + str(in_stock) + " bags in stock.")
    print("Now start the dashboard with:   streamlit run app.py")
    print("")
    return True


# This line means the code above only runs when you type
# "python setup_database.py", and not when another file imports it.
if __name__ == "__main__":
    main()
