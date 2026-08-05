"""
app.py
------
The dashboard. Run it with:

    streamlit run app.py

Streamlit runs this whole file again from the top every time you click
something, which is why there is no complicated screen-updating code.

There is one function per page, and a dictionary called PAGES at the
bottom that joins the menu on the left to those functions.

All the data comes from the functions in blood_bank/bank.py, which are
called straight from the module:

    bank.stock_by_group()

There are no loops building lists in this file. Wherever a column has
to be worked out, a function is passed to one of the helpers in
blood_bank/tables.py instead.
"""

import datetime

import pandas as pd
import streamlit as st

import setup_database

from blood_bank import bank, charts, colours, diagrams, rules, tables
from blood_bank import database as db
from blood_bank.database import DatabaseError
from blood_bank.models import Donor, Patient

# This must be the first Streamlit command in the file
st.set_page_config(page_title="Blood Bank Dashboard", page_icon="🩸",
                   layout="wide", initial_sidebar_state="expanded")
st.markdown(colours.PAGE_STYLE, unsafe_allow_html=True)

TODAY = datetime.date.today()

# Little icons used in the tables
URGENCY_ICONS = {"Emergency": "🔴", "Urgent": "🟠", "Routine": "🟢"}
STATUS_ICONS = {"Available": "🟢", "Issued": "⚪", "Expired": "🔴", "Discarded": "⚫"}


# =====================================================================
#  SMALL HELPERS USED BY EVERY PAGE
# =====================================================================
def page_title(title, subtitle):
    """The heading at the top of a page."""
    st.markdown('<div class="page-title"><h1>' + title + '</h1><span>'
                + subtitle + '</span></div>', unsafe_allow_html=True)


def kpi_box(label, value, note="", tone=""):
    """One of the boxes with a big number in it.

    `tone` colours the stripe down the left edge: "good", "warn" or
    "bad". Left empty it stays blue.
    """
    st.markdown('<div class="kpi ' + tone + '"><div class="label">' + label + '</div>'
                '<div class="value">' + str(value) + '</div>'
                '<div class="note">' + note + '</div></div>',
                unsafe_allow_html=True)


def panel_title(title, subtitle=""):
    """The heading inside a panel, written just above the chart."""
    text = '<div class="panel-head"><h3>' + title + '</h3>'
    if subtitle != "":
        text = text + '<p>' + subtitle + '</p>'
    st.markdown(text + '</div>', unsafe_allow_html=True)


def section(title):
    """A heading used to break a long page into parts."""
    st.markdown('<h3 class="section">' + title + '</h3>', unsafe_allow_html=True)


def blood_group_label(group):
    """A small coloured badge showing a blood group."""
    colour = colours.BLOOD_GROUP_COLOURS[group]
    return ('<span class="group-chip" style="background:' + colour + '">'
            + group + '</span>')


def request_menu_label(row):
    """One line describing an open request, used in the drop down."""
    return ("#" + str(row["request_id"]) + "  " + row["patient_name"]
            + " (" + row["blood_group"] + ")  "
            + URGENCY_ICONS[row["urgency"]] + " " + row["urgency"]
            + "  -  " + str(row["units_pending"]) + " of "
            + str(row["units_required"]) + " still needed")


def patient_menu_label(row):
    return ("#" + str(row["patient_id"]) + "  " + row["full_name"]
            + "  -  " + row["blood_group"] + ", " + row["ward"])


def donor_menu_label(row):
    if row["days_since_last"] >= 9999:
        when = "first donation"
    else:
        when = str(row["days_since_last"]) + " days since last"
    return ("#" + str(row["donor_id"]) + "  " + row["full_name"]
            + "  -  " + row["blood_group"] + ", " + when)


def bag_menu_label(row):
    return (row["unit_code"] + "  -  " + row["blood_group"]
            + ", expires " + str(row["expires_on"])
            + " (" + str(row["days_to_expiry"]) + " days left)")


# =====================================================================
#  PAGE 1 - OVERVIEW
# =====================================================================
def overview_page():
    page_title("Hospital Blood Bank", "Live status - " + TODAY.strftime("%d %B %Y"))

    numbers = bank.summary_numbers()

    # the stripe on a box turns orange or red when something needs doing
    expiry_tone = "warn" if numbers["expiring_soon"] > 0 else ""
    emergency_tone = "bad" if numbers["emergency_requests"] > 0 else ""

    column1, column2, column3, column4, column5 = st.columns(5)
    with column1:
        kpi_box("Units in stock", numbers["units_in_stock"], "ready to issue today")
    with column2:
        kpi_box("Expiring in 7 days", numbers["expiring_soon"], "use these first",
                expiry_tone)
    with column3:
        kpi_box("Pending requests", numbers["pending_requests"],
                str(numbers["emergency_requests"]) + " emergency", emergency_tone)
    with column4:
        kpi_box("Eligible donors", numbers["eligible_donors"],
                "of " + str(numbers["active_donors"]) + " active donors", "good")
    with column5:
        kpi_box("Collected / issued",
                str(numbers["donations_30_days"]) + " / " + str(numbers["issued_30_days"]),
                "in the last 30 days")

    section("Stock on the shelves")

    left, right = st.columns([1.35, 1])
    with left:
        with st.container(border=True):
            panel_title("Stock by blood group", "Bags of every component together")
            st.plotly_chart(charts.stock_bar_chart(bank.stock_by_group()),
                            width="stretch")
    with right:
        with st.container(border=True):
            panel_title("Stock by component", "What is inside the bags")
            component_stock = bank.stock_by_component()
            if len(component_stock) == 0:
                st.info("There is no stock yet.")
            else:
                st.plotly_chart(charts.component_pie_chart(component_stock),
                                width="stretch")

    section("Blood coming in and going out")

    left, right = st.columns([1.35, 1])
    with left:
        with st.container(border=True):
            panel_title("Collected and issued", "Every day for the last 30 days")
            st.plotly_chart(
                charts.collected_vs_issued_chart(bank.daily_collected_and_issued()),
                width="stretch")
    with right:
        with st.container(border=True):
            panel_title("Expiring this week", "Bags that must be used or thrown away")
            expiring = bank.units_expiring_soon()
            if len(expiring) == 0:
                st.success("Nothing is expiring in the next 7 days.")
            else:
                st.plotly_chart(charts.expiry_chart(expiring), width="stretch")

    # Which blood group and component combinations are running out?
    section("Stock alerts")

    def alert_for(row):
        """Turn one row of the stock table into an alert row."""
        level, colour, icon = colours.stock_level(int(row["units_available"]))
        return {"": icon,
                "Blood group": row["blood_group"],
                "Component": row["component"],
                "Units left": int(row["units_available"]),
                "Level": level}

    # first map every row through alert_for, then filter out the healthy ones
    every_square = [alert_for(row) for row in tables.as_rows(bank.stock_table())]
    alerts = [square for square in every_square if square["Level"] != "Healthy"]

    if len(alerts) == 0:
        st.success("Every blood group and component is at a healthy level.")
    else:
        with st.container(border=True):
            panel_title("Running low",
                        "Critical means 2 bags or fewer, low means 5 or fewer")
            alert_table = pd.DataFrame(alerts).sort_values("Units left")
            st.dataframe(alert_table, width="stretch", hide_index=True, height=250,
                         column_config={
                             "": st.column_config.TextColumn("", width="small"),
                             "Units left": st.column_config.NumberColumn(width="small"),
                         })


# =====================================================================
#  PAGE 2 - INVENTORY
# =====================================================================
def inventory_page():
    page_title("Inventory", "Every bag in the blood bank")

    with st.container(border=True):
        panel_title("Shelf map", "How many bags of each group and component")
        st.plotly_chart(charts.stock_heatmap(bank.stock_table()), width="stretch")

    section("Search the shelves")

    with st.container(border=True):
        column1, column2, column3, column4 = st.columns([1, 1, 1, 1.1])

        status = column1.selectbox("Status", ["Available", "All", "Issued",
                                              "Expired", "Discarded"])
        group = column2.selectbox("Blood group", ["All"] + rules.BLOOD_GROUPS)
        component = column3.selectbox("Component", ["All"] + rules.COMPONENTS)

        with column4:
            st.write("")
            if st.button("Run expiry check", width="stretch",
                         help="Marks every out of date bag as Expired"):
                try:
                    how_many = bank.expire_old_units()
                    st.success("Expiry check done - " + str(how_many)
                               + " bag(s) expired.")
                except DatabaseError as error:
                    st.error(str(error))

    units = bank.find_units(status, group, component)
    if len(units) == 0:
        st.info("No bags match those filters.")
        return

    # Put a coloured dot in front of the status. label_column takes the
    # little function below and runs it on every value in the column, so
    # there is no loop to write here.
    shown = tables.label_column(units, "status", "status",
                                lambda value: STATUS_ICONS.get(value, "") + " " + value)

    shown = shown.rename(columns={"unit_code": "Unit code", "blood_group": "Group",
                                  "component": "Component", "volume_ml": "Volume (ml)",
                                  "collected_on": "Collected", "expires_on": "Expires",
                                  "days_to_expiry": "Days left", "status": "Status",
                                  "storage_location": "Location",
                                  "donor_name": "Donor"})

    with st.container(border=True):
        panel_title("Bags on the shelves",
                    str(len(units)) + " bag(s) found, the ones expiring first at the top")
        st.dataframe(
            shown[["Unit code", "Group", "Component", "Volume (ml)", "Collected",
                   "Expires", "Days left", "Status", "Location", "Donor"]],
            width="stretch", hide_index=True, height=420,
            column_config={
                "Unit code": st.column_config.TextColumn(width="small"),
                "Group": st.column_config.TextColumn(width="small"),
                "Volume (ml)": st.column_config.NumberColumn(format="%d ml",
                                                             width="small"),
                "Days left": st.column_config.NumberColumn(
                    help="How many days before the bag has to be thrown away",
                    width="small"),
            })


# =====================================================================
#  PAGE 3 - COMPATIBILITY AND MATCHING
# =====================================================================
def matching_page():
    page_title("Compatibility & Matching", "Find safe blood for a patient")

    with st.container(border=True):
        panel_title("Who needs blood?", "Choose the component, then the patient")
        component = st.radio("Component needed", rules.COMPONENTS, horizontal=True)

        how_to_choose = st.radio("Patient",
                                 ["Pick an open request", "Type a blood group"],
                                 horizontal=True, label_visibility="collapsed")

        patient_group = None
        request_id = None

        if how_to_choose == "Pick an open request":
            queue = bank.request_queue()
            if len(queue) > 0:
                queue = queue[queue["component"] == component]

            if len(queue) == 0:
                st.info("There are no open requests for " + component
                        + ". Choose 'Type a blood group' to check by hand.")
            else:
                # Build a menu of the open requests with a dictionary
                # comprehension: the label is the key, and what we need
                # to remember about that request is the value.
                choices = {request_menu_label(row): (int(row["request_id"]),
                                                     row["blood_group"])
                           for row in tables.as_rows(queue)}

                chosen = st.selectbox("Open requests (most urgent first)",
                                      list(choices))
                request_id = choices[chosen][0]
                patient_group = choices[chosen][1]
        else:
            patient_group = st.selectbox("Patient blood group", rules.BLOOD_GROUPS,
                                         index=1)

    if patient_group is None:
        return

    # Make a Patient object and ask IT which groups are safe. This is
    # the same method the Donor class inherits from Person.
    patient = Patient("This patient", "Other", patient_group, 0, "-")
    safe_groups = patient.can_receive_from(component)

    # the safe blood groups, drawn as coloured chips
    badges = "".join([blood_group_label(group) for group in safe_groups])

    st.markdown('<div class="card"><h3>A ' + patient_group + ' patient needing '
                + component.lower() + ' can safely receive from:</h3>'
                + '<div style="margin:.5rem 0 .1rem 0">' + badges + '</div>'
                + '<p class="small" style="margin-top:.6rem">'
                + rules.rule_in_words(component) + '</p></div>',
                unsafe_allow_html=True)

    left, right = st.columns([1.1, 1])

    with left:
        with st.container(border=True):
            panel_title("The safety grid",
                        component + " - the red box is this patient's row, "
                        "and a tick means safe")
            grid = rules.compatibility_grid(component)
            st.plotly_chart(charts.compatibility_chart(grid, component, patient_group),
                            width="stretch")

    with right:
        matching = bank.find_matching_units(patient_group, component)

        if len(matching) == 0:
            with st.container(border=True):
                panel_title("Nothing on the shelf",
                            "No compatible " + component.lower() + " for "
                            + patient_group)
                st.warning("There are no compatible bags in stock.")
                st.markdown("**Donors we could phone instead:**")
                possible_donors = bank.eligible_donors_of_group(patient_group)
                if len(possible_donors) == 0:
                    st.caption("No eligible donors of this group are registered.")
                else:
                    st.dataframe(possible_donors, width="stretch", hide_index=True)
            return

        with st.container(border=True):
            panel_title("Matching bags on the shelf",
                        str(len(matching)) + " compatible - exact blood group first, "
                        "then the ones that expire soonest")

            shown = tables.label_column(
                matching, "exact_match", "Match",
                lambda flag: "exact" if flag == 1 else "compatible")

            shown = shown.rename(columns={"unit_code": "Unit code",
                                          "blood_group": "Group",
                                          "volume_ml": "ml", "expires_on": "Expires",
                                          "days_to_expiry": "Days left",
                                          "storage_location": "Location",
                                          "donor_name": "Donor"})

            st.dataframe(
                shown[["Unit code", "Group", "Match", "ml", "Expires",
                       "Days left", "Location", "Donor"]],
                width="stretch", hide_index=True, height=290,
                column_config={
                    "Unit code": st.column_config.TextColumn(width="small"),
                    "Group": st.column_config.TextColumn(width="small"),
                    "Match": st.column_config.TextColumn(width="small"),
                    "ml": st.column_config.NumberColumn(format="%d", width="small"),
                    "Days left": st.column_config.NumberColumn(width="small"),
                })

        if request_id is None:
            st.info("Pick an open request above if you want to issue a bag.")
            return

        with st.container(border=True):
            panel_title("Issue a bag",
                        "The database checks it again before it is handed over")

            bag_choices = {bag_menu_label(row): int(row["unit_id"])
                           for row in tables.as_rows(matching)}

            chosen_bag = st.selectbox("Bag to issue", list(bag_choices))

            column1, column2 = st.columns([2, 1])
            staff_name = column1.text_input("Issued by", value="Blood Bank Desk")
            with column2:
                st.write("")
                st.write("")
                issue_now = st.button("Issue this bag", type="primary",
                                      width="stretch")

            if issue_now:
                try:
                    bank.issue_unit(request_id, bag_choices[chosen_bag], staff_name)
                    st.toast("Bag issued for request #" + str(request_id))
                    st.rerun()
                except DatabaseError as error:
                    st.error(str(error))


# =====================================================================
#  PAGE 4 - REQUESTS
# =====================================================================
def requests_page():
    page_title("Requests", "Blood asked for by the wards")

    queue = bank.request_queue()
    stats = bank.fulfilment_numbers()

    emergencies = 0
    if len(queue) > 0:
        emergencies = int((queue["urgency"] == "Emergency").sum())

    column1, column2, column3, column4 = st.columns(4)
    with column1:
        kpi_box("Open requests", len(queue))
    with column2:
        kpi_box("Emergency", emergencies, "need blood now",
                "bad" if emergencies > 0 else "")
    with column3:
        kpi_box("Fulfilment rate", str(stats["rate"]) + "%",
                str(stats["fulfilled"]) + " of " + str(stats["total"]) + " requests",
                "good" if stats["rate"] >= 60 else "warn")
    with column4:
        kpi_box("Average wait", str(stats["average_hours"]) + " h",
                "request to first bag issued")

    section("The queue")

    if len(queue) == 0:
        st.success("Nothing is pending - every request has been dealt with.")
    else:
        shown = tables.label_column(queue, "urgency", "Urgency",
                                    lambda value: URGENCY_ICONS[value] + " " + value)

        shown = shown.rename(columns={"request_id": "Req #", "patient_name": "Patient",
                                      "blood_group": "Group", "ward": "Ward",
                                      "component": "Component",
                                      "units_required": "Needed",
                                      "units_issued": "Issued",
                                      "units_pending": "Still needed",
                                      "required_by": "Required by",
                                      "hours_waiting": "Waiting (h)",
                                      "requesting_doctor": "Doctor",
                                      "status": "Status"})

        with st.container(border=True):
            panel_title("Waiting for blood",
                        "Emergencies first, then the oldest request")
            st.dataframe(
                shown[["Req #", "Patient", "Group", "Ward", "Component", "Needed",
                       "Issued", "Still needed", "Urgency", "Required by",
                       "Waiting (h)", "Doctor", "Status"]],
                width="stretch", hide_index=True, height=330,
                column_config={
                    "Req #": st.column_config.NumberColumn(width="small"),
                    "Group": st.column_config.TextColumn(width="small"),
                    "Needed": st.column_config.NumberColumn(width="small"),
                    "Issued": st.column_config.ProgressColumn(
                        format="%d", min_value=0,
                        max_value=int(shown["Needed"].max()), width="small"),
                    "Still needed": st.column_config.NumberColumn(width="small"),
                    "Waiting (h)": st.column_config.NumberColumn(format="%d h",
                                                                 width="small"),
                })

    section("Add something new")

    tab1, tab2, tab3 = st.tabs(["New request", "Admit a patient", "All requests"])

    # ---- new request ------------------------------------------------
    with tab1:
        patients = bank.all_patients()
        if len(patients) == 0:
            st.info("Admit a patient first.")
        else:
            choices = {patient_menu_label(row): int(row["patient_id"])
                       for row in tables.as_rows(patients)}

            with st.form("new_request"):
                column1, column2 = st.columns(2)
                chosen_patient = column1.selectbox("Patient", list(choices))
                component = column2.selectbox("Component", rules.COMPONENTS)

                column3, column4, column5 = st.columns(3)
                units_required = column3.number_input("Units required", 1, 20, 2)
                urgency = column4.selectbox("Urgency", ["Routine", "Urgent", "Emergency"])
                required_by = column5.date_input("Required by",
                                                 TODAY + datetime.timedelta(days=1))
                doctor = st.text_input("Requesting doctor", "Dr. S. Menon")

                if st.form_submit_button("Create request", type="primary"):
                    try:
                        new_id = bank.create_request(choices[chosen_patient], component,
                                                     int(units_required), urgency,
                                                     required_by, doctor)
                        st.success("Request #" + str(new_id) + " created.")
                    except DatabaseError as error:
                        st.error(str(error))

    # ---- admit a patient --------------------------------------------
    with tab2:
        with st.form("new_patient"):
            column1, column2, column3 = st.columns(3)
            name = column1.text_input("Full name")
            gender = column2.selectbox("Gender", ["Male", "Female", "Other"])
            age = column3.number_input("Age", 0, 120, 35)

            column4, column5, column6 = st.columns(3)
            group = column4.selectbox("Blood group", rules.BLOOD_GROUPS)
            ward = column5.selectbox("Ward", ["ICU", "General Surgery", "Maternity",
                                              "Oncology", "Emergency", "Orthopaedics",
                                              "Paediatrics", "Dialysis"])
            admitted_on = column6.date_input("Admitted on", TODAY)

            if st.form_submit_button("Admit patient", type="primary"):
                if name.strip() == "":
                    st.warning("Please type the patient's name.")
                else:
                    # Make a Patient object, then give it to the bank to save
                    new_patient = Patient(name.strip(), gender, group,
                                          int(age), ward, admitted_on)
                    try:
                        new_id = bank.add_patient(new_patient)
                        st.success("Admitted " + str(new_patient)
                                   + " as patient #" + str(new_id) + ".")
                    except DatabaseError as error:
                        st.error(str(error))

    # ---- history -----------------------------------------------------
    with tab3:
        history = bank.all_requests()
        if len(history) == 0:
            st.info("There are no requests yet.")
        else:
            st.dataframe(history, width="stretch", hide_index=True, height=400)


# =====================================================================
#  PAGE 5 - DONORS
# =====================================================================
def donors_page():
    page_title("Donors", "The people who keep the shelves full")

    with st.container(border=True):
        column1, column2, column3 = st.columns([2, 1, 1])
        search = column1.text_input("Search by name, phone or city",
                                    placeholder="for example Sharma, or Pune")
        group = column2.selectbox("Blood group", ["All"] + rules.BLOOD_GROUPS)
        with column3:
            st.write("")
            st.write("")
            only_eligible = st.checkbox("Only eligible today",
                                        help="Active, aged 18 to 65, and 90 days "
                                             "since their last donation")

    donors = bank.find_donors(search, group, only_eligible)

    if len(donors) == 0:
        st.info("No donors match that search.")
    else:
        # two new columns, each made by running a small function on an
        # existing column
        shown = tables.label_column(donors, "eligible_now", "Eligible",
                                    lambda flag: "🟢 Yes" if flag == 1 else "⚪ Not yet")
        shown = tables.label_column(shown, "is_active", "Active",
                                    lambda flag: "Yes" if flag == 1 else "No")

        shown = shown.rename(columns={"donor_id": "ID", "full_name": "Name",
                                      "blood_group": "Group", "gender": "Gender",
                                      "age": "Age", "city": "City", "phone": "Phone",
                                      "last_donation_date": "Last donation",
                                      "total_donations": "Donations"})

        with st.container(border=True):
            panel_title("The register",
                        str(len(donors)) + " donor(s), "
                        + str(int(donors["eligible_now"].sum())) + " eligible today")
            st.dataframe(
                shown[["ID", "Name", "Group", "Gender", "Age", "City", "Phone",
                       "Last donation", "Donations", "Eligible", "Active"]],
                width="stretch", hide_index=True, height=350,
                column_config={
                    "ID": st.column_config.NumberColumn(width="small"),
                    "Group": st.column_config.TextColumn(width="small"),
                    "Age": st.column_config.NumberColumn(width="small"),
                    "Donations": st.column_config.NumberColumn(width="small"),
                    "Active": st.column_config.TextColumn(width="small"),
                })

    section("Add something new")

    tab1, tab2, tab3 = st.tabs(["Register a donor", "Record a donation", "Top donors"])

    # ---- register a donor --------------------------------------------
    with tab1:
        with st.form("new_donor"):
            column1, column2, column3 = st.columns(3)
            name = column1.text_input("Full name")
            gender = column2.selectbox("Gender", ["Male", "Female", "Other"])
            date_of_birth = column3.date_input("Date of birth", datetime.date(2000, 1, 1),
                                               min_value=datetime.date(1940, 1, 1),
                                               max_value=TODAY)

            column4, column5, column6 = st.columns(3)
            blood_group = column4.selectbox("Blood group", rules.BLOOD_GROUPS)
            phone = column5.text_input("Phone", max_chars=15)
            weight = column6.number_input("Weight (kg)", 30.0, 200.0, 65.0, step=0.5)

            column7, column8 = st.columns(2)
            city = column7.selectbox("City", ["Mumbai", "Pune", "Nashik", "Thane",
                                              "Nagpur", "Aurangabad", "Kolhapur",
                                              "Solapur"])
            email = column8.text_input("Email (optional)")

            if st.form_submit_button("Register donor", type="primary"):
                if name.strip() == "" or phone.strip() == "":
                    st.warning("The name and the phone number are both needed.")
                else:
                    # Make a Donor object first, and let the object itself
                    # say whether this person is allowed to donate.
                    new_donor = Donor(name.strip(), gender, blood_group, date_of_birth,
                                      phone.strip(), city, weight, email.strip())

                    if not new_donor.is_eligible():
                        st.warning("Cannot register: " + new_donor.why_not_eligible())
                    else:
                        try:
                            new_id = bank.register_donor(new_donor)
                            st.success("Registered " + str(new_donor)
                                       + " as donor #" + str(new_id) + ".")
                        except DatabaseError as error:
                            st.error(str(error))

    # ---- record a donation -------------------------------------------
    with tab2:
        eligible = bank.find_donors("", "All", True)

        if len(eligible) == 0:
            st.info("No donor is eligible to donate today.")
        else:
            choices = {donor_menu_label(row): int(row["donor_id"])
                       for row in tables.as_rows(eligible)}

            with st.form("new_donation"):
                column1, column2 = st.columns([2, 1])
                chosen_donor = column1.selectbox("Donor (only eligible donors are listed)",
                                                 list(choices))
                donation_date = column2.date_input("Donation date", TODAY,
                                                   max_value=TODAY)

                column3, column4 = st.columns(2)
                hemoglobin = column3.number_input("Haemoglobin (g/dL)", 8.0, 20.0,
                                                  13.5, step=0.1)
                camp = column4.text_input("Camp name (leave empty for a walk-in)")

                components = st.multiselect("Components to prepare from this 450 ml",
                                            rules.COMPONENTS,
                                            default=["Red Cells", "Plasma"])
                staff = st.text_input("Collected by", "Nurse Fernandes")

                if st.form_submit_button("Save donation", type="primary"):
                    if hemoglobin < 12.5:
                        st.warning("Haemoglobin is below 12.5 g/dL, so this donor "
                                   "cannot donate today.")
                    elif len(components) == 0:
                        st.warning("Choose at least one component to prepare.")
                    else:
                        try:
                            donation_id, bags = bank.record_donation(
                                choices[chosen_donor], donation_date, hemoglobin,
                                components, staff, camp.strip())
                            st.success("Donation #" + str(donation_id) + " saved, and "
                                       + str(bags) + " new bag(s) added to stock.")
                        except DatabaseError as error:
                            st.error(str(error))

    # ---- leaderboard --------------------------------------------------
    with tab3:
        leaders = bank.top_donors()
        if len(leaders) == 0:
            st.info("No donations have been recorded yet.")
        else:
            left, right = st.columns([1.2, 1])
            with left:
                with st.container(border=True):
                    panel_title("Most donations", "Our most regular donors")
                    st.plotly_chart(charts.sideways_bar_chart(leaders, "full_name",
                                                              "donations", height=320),
                                    width="stretch")
            with right:
                shown = leaders.rename(columns={"full_name": "Name",
                                                "blood_group": "Group",
                                                "city": "City",
                                                "donations": "Donations",
                                                "last_donation": "Last donation"})
                st.dataframe(shown[["Name", "Group", "City", "Donations",
                                    "Last donation"]],
                             width="stretch", hide_index=True, height=340)


# =====================================================================
#  PAGE 6 - ANALYTICS
# =====================================================================
def analytics_page():
    page_title("Analytics", "Trends over the last 12 months")

    stats = bank.fulfilment_numbers()
    numbers = bank.summary_numbers()

    wastage_percent = 0
    if numbers["total_units_ever"] > 0:
        wastage_percent = round(100 * numbers["wasted_units"]
                                / numbers["total_units_ever"], 1)

    column1, column2, column3, column4 = st.columns(4)
    with column1:
        kpi_box("Total requests", stats["total"], "all time")
    with column2:
        kpi_box("Fulfilment rate", str(stats["rate"]) + "%", "requests fully met",
                "good" if stats["rate"] >= 60 else "warn")
    with column3:
        kpi_box("Wastage", str(wastage_percent) + "%",
                str(numbers["wasted_units"]) + " of "
                + str(numbers["total_units_ever"]) + " bags",
                "warn" if wastage_percent > 10 else "good")
    with column4:
        kpi_box("Average response", str(stats["average_hours"]) + " h",
                "request to first bag")

    section("Collection and demand")

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            panel_title("Donations each month", "Is collection keeping up?")
            monthly = bank.donations_per_month()
            if len(monthly) == 0:
                st.info("No donations have been recorded.")
            else:
                st.plotly_chart(charts.monthly_donations_chart(monthly),
                                width="stretch")
    with right:
        with st.container(border=True):
            panel_title("Supply against demand",
                        "Bags in stock next to bags asked for in 90 days")
            st.plotly_chart(charts.supply_demand_chart(bank.supply_vs_demand()),
                            width="stretch")

    section("Where the blood comes from and goes")

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            panel_title("Who our donors are",
                        "A gap here shows which groups we should recruit more of")
            st.plotly_chart(
                charts.donors_vs_population_chart(bank.donor_group_spread()),
                width="stretch")
    with right:
        with st.container(border=True):
            panel_title("Demand by ward", "Which departments use the most blood")
            wards = bank.demand_per_ward()
            if len(wards) == 0:
                st.info("No requests have been recorded.")
            else:
                st.plotly_chart(charts.sideways_bar_chart(wards, "ward",
                                                          "units_requested",
                                                          height=320),
                                width="stretch")

    # this row is uneven, so the wastage table has room for its columns
    left, right = st.columns([1.3, 1])
    with left:
        def wastage_percent(row):
            """Work the percentage out for one row of the table."""
            if row["total_units"] == 0:
                return 0.0
            return round(100 * row["wasted"] / row["total_units"], 1)

        with st.container(border=True):
            panel_title("Wastage by component",
                        "Platelets only keep for 5 days, so high wastage is normal")

            # add_column gives the whole row to the function, so it can
            # use more than one column to work the answer out
            shown = tables.add_column(bank.wastage_by_component(), "Wastage %",
                                      wastage_percent)

            shown = shown.rename(columns={"component": "Component",
                                          "shelf_life_days": "Keeps",
                                          "total_units": "Bags",
                                          "wasted": "Wasted"})
            st.dataframe(
                shown[["Component", "Keeps", "Wasted", "Wastage %"]],
                width="stretch", hide_index=True,
                column_config={
                    "Keeps": st.column_config.NumberColumn(
                        format="%d days", width="small",
                        help="How long one bag of this component lasts"),
                    "Wasted": st.column_config.NumberColumn(
                        width="small", help="Bags that expired or were thrown away"),
                    "Wastage %": st.column_config.ProgressColumn(
                        format="%.1f%%", min_value=0, max_value=100),
                })
    with right:
        with st.container(border=True):
            panel_title("Donors by city", "Where our donors live")
            cities = bank.donors_per_city()
            if len(cities) == 0:
                st.info("No donors are registered.")
            else:
                st.plotly_chart(charts.sideways_bar_chart(cities, "city", "donors",
                                                          height=300),
                                width="stretch")

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            panel_title("Donor age groups", "The age spread of the register")
            st.plotly_chart(charts.sideways_bar_chart(bank.donor_age_bands(),
                                                      "age_band", "donors",
                                                      height=270),
                            width="stretch")
    with right:
        with st.container(border=True):
            panel_title("Requests by urgency",
                        "How much of the demand is an emergency")
            urgency = bank.requests_by_urgency()
            if len(urgency) == 0:
                st.info("No requests have been recorded.")
            else:
                shown = tables.label_column(
                    urgency, "urgency", "urgency",
                    lambda value: URGENCY_ICONS[value] + " " + value)
                shown = shown.rename(columns={"urgency": "Urgency",
                                              "requests": "Requests",
                                              "fulfilled": "Fulfilled"})
                st.dataframe(shown, width="stretch", hide_index=True,
                             column_config={
                                 "Fulfilled": st.column_config.ProgressColumn(
                                     format="%d", min_value=0,
                                     max_value=int(shown["Requests"].max())),
                             })


# =====================================================================
#  PAGE 7 - HOW IT WORKS
# =====================================================================
#  This page explains the project to somebody who has never seen it.
#  It is split into four tabs so that no single part is too long:
#     1. The idea      what the system is for and how blood moves
#     2. The rules     the transfusion rules and the medical limits
#     3. The database  the tables, the views and the triggers
#     4. The code      how the program is written
# =====================================================================
def how_it_works_page():
    page_title("How it works", "The design of the project, explained")

    counts = bank.table_row_counts()
    number_of_rules = int(counts[counts["Table"] == "compatibility"]["Rows"].iloc[0])
    number_of_views = len(bank.list_sql_objects("view"))
    number_of_triggers = len(bank.list_sql_objects("trigger"))

    column1, column2, column3, column4 = st.columns(4)
    with column1:
        kpi_box("Tables", len(counts), "in blood_bank.db")
    with column2:
        kpi_box("Views", number_of_views, "saved SELECT statements")
    with column3:
        kpi_box("Triggers", number_of_triggers, "the safety rules", "good")
    with column4:
        kpi_box("Safety rules", number_of_rules, "safe combinations stored")

    st.write("")

    tab1, tab2, tab3, tab4 = st.tabs(["The idea", "The rules", "The database",
                                      "The code"])

    with tab1:
        how_it_works_idea()
    with tab2:
        how_it_works_rules()
    with tab3:
        how_it_works_database(counts)
    with tab4:
        how_it_works_code()


def how_it_works_idea():
    """Tab 1: what the project is for, and the journey of one bag."""
    with st.container(border=True):
        panel_title("What this project is")
        st.markdown('<p class="panel-text">A hospital blood bank has to answer one '
                    'question safely, hundreds of times a week: <b>which bags on the '
                    'shelf can this patient actually receive?</b> Getting it wrong can '
                    'kill the patient. This system keeps the donors, the bags and the '
                    'ward requests in a SQL database, and lets the database itself '
                    'enforce the transfusion rules, so an unsafe issue is impossible '
                    'rather than just discouraged.</p>', unsafe_allow_html=True)

    with st.container(border=True):
        panel_title("The journey of one bag of blood",
                    "Every page of this dashboard is one step of this journey")
        st.markdown(diagrams.journey_diagram(), unsafe_allow_html=True)

    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            panel_title("How a bag is chosen: FEFO",
                        "First Expiry, First Out")
            st.markdown('<p class="panel-text">When several bags are compatible, the '
                        'system offers the one that expires soonest, not the newest '
                        'one. Blood is donated and it goes off, so using the oldest '
                        'safe bag first is what keeps wastage down.</p>'
                        '<p class="panel-text">Bags of the exact blood group are still '
                        'preferred, so rare groups like O- are not used up on patients '
                        'who could take a common group instead.</p>',
                        unsafe_allow_html=True)

    with right:
        with st.container(border=True):
            panel_title("Where each page fits",
                        "The seven pages follow the same journey")
            st.dataframe(pd.DataFrame([
                {"Page": "Overview", "Answers": "How are we doing today?"},
                {"Page": "Inventory", "Answers": "What is on the shelves?"},
                {"Page": "Compatibility & Matching",
                 "Answers": "What can this patient have?"},
                {"Page": "Requests", "Answers": "Who is waiting?"},
                {"Page": "Donors", "Answers": "Who can we call in?"},
                {"Page": "Analytics", "Answers": "Are we keeping up?"},
            ]), width="stretch", hide_index=True, height=250)


def how_it_works_rules():
    """Tab 2: the transfusion rule and the medical limits."""
    left, right = st.columns([1.1, 1])

    with left:
        with st.container(border=True):
            panel_title("Antigens decide everything")
            st.markdown('<p class="panel-text">A red blood cell carries markers called '
                        '<b>antigens</b>: A, B and Rh. Your plasma already contains '
                        'antibodies against every antigen you do <i>not</i> have. If a '
                        'bag carries an antigen you lack, your antibodies attack it. '
                        'So red cells are safe only when:</p>',
                        unsafe_allow_html=True)
            st.latex(r"\text{antigens(donor)} \subseteq \text{antigens(patient)}")
            st.markdown('<p class="panel-text">That one line makes the whole chart. '
                        '<b>O-</b> has no antigens at all, so it can go to anybody. '
                        '<b>AB+</b> has every antigen, so it can receive from '
                        'anybody.</p>', unsafe_allow_html=True)

        with st.container(border=True):
            panel_title("The other three components",
                        "The same idea, applied differently")
            st.dataframe(pd.DataFrame([
                {"Component": "Red Cells",
                 "The rule": "donor antigens must all be on the patient"},
                {"Component": "Platelets",
                 "The rule": "the same as red cells"},
                {"Component": "Plasma",
                 "The rule": "the other way round, and Rh is ignored"},
                {"Component": "Whole Blood",
                 "The rule": "must be an exact blood group match"},
            ]), width="stretch", hide_index=True)
            st.caption("Plasma flips because it carries the antibodies instead of the "
                       "antigens, so AB is the universal plasma donor.")

    with right:
        with st.container(border=True):
            panel_title("Every blood group, worked out by the code",
                        "O- gives to all 8 groups but receives from 1, AB+ is the "
                        "opposite")

            def antigen_row(group):
                """One row of the table, worked out by the pure functions."""
                antigen_list = rules.antigens_of(group)
                return {"Group": group,
                        "Antigens": ", ".join(antigen_list) if antigen_list else "none",
                        "Receives from": len(rules.donors_for(group, "Red Cells")),
                        "Donates to": len(rules.patients_for(group, "Red Cells"))}

            antigen_rows = [antigen_row(group) for group in rules.BLOOD_GROUPS]
            st.dataframe(pd.DataFrame(antigen_rows), width="stretch",
                         hide_index=True, height=330,
                         column_config={
                             "Group": st.column_config.TextColumn(width="small"),
                             "Receives from": st.column_config.NumberColumn(
                                 width="small"),
                             "Donates to": st.column_config.NumberColumn(width="small"),
                         })

        with st.container(border=True):
            panel_title("Where the rules live",
                        "Written once in Python, then stored in SQL")
            st.markdown('<p class="panel-text"><code>blood_bank/rules.py</code> works '
                        'out all the safe combinations, and '
                        '<code>setup_database.py</code> saves them in the '
                        '<code>compatibility</code> table. The matching itself is then '
                        'done by SQL, and a trigger checks the same table again before '
                        'any bag is handed over.</p>', unsafe_allow_html=True)

    st.write("")
    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            panel_title("How long each component keeps",
                        "This table is read from the components table in the database")
            components = bank.component_information()
            shown = components.rename(columns={"component": "Component",
                                               "shelf_life_days": "Keeps",
                                               "volume_ml": "ml",
                                               "description": "What it is used for"})
            st.dataframe(shown, width="stretch", hide_index=True,
                         column_config={
                             "Keeps": st.column_config.NumberColumn(format="%d days",
                                                                    width="small"),
                             "ml": st.column_config.NumberColumn(format="%d ml",
                                                                 width="small"),
                         })

    with right:
        with st.container(border=True):
            panel_title("Who is allowed to donate",
                        "Checked by the Donor class and by the view v_donor_status")
            st.dataframe(pd.DataFrame([
                {"Check": "Age", "Rule": "18 to 65 years old"},
                {"Check": "Weight", "Rule": "at least 45 kg"},
                {"Check": "Haemoglobin", "Rule": "at least 12.5 g/dL"},
                {"Check": "Gap since last donation", "Rule": "at least 90 days"},
                {"Check": "Status", "Rule": "marked active on the register"},
            ]), width="stretch", hide_index=True)


def how_it_works_database(counts):
    """Tab 3: the tables, the views and the triggers."""
    with st.container(border=True):
        panel_title("The 9 tables and how they join together",
                    "The whole database is the single file blood_bank.db, which can "
                    "also be opened in any SQL browser")
        st.markdown(diagrams.tables_diagram(), unsafe_allow_html=True)

    left, right = st.columns([1, 1.1])

    with left:
        with st.container(border=True):
            panel_title("What is in each table", "Row counts are live from the file")
            st.dataframe(counts, width="stretch", hide_index=True, height=350,
                         column_config={
                             "Rows": st.column_config.NumberColumn(width="small"),
                         })

    with right:
        with st.container(border=True):
            panel_title("Look inside the database",
                        "This SQL is read out of the database file itself, not from "
                        "a text file")
            kind = st.radio("What to look at", ["view", "trigger"], horizontal=True,
                            label_visibility="collapsed")

            objects = bank.list_sql_objects(kind)
            names = list(objects["name"])
            chosen = st.selectbox("There are " + str(len(names)) + " " + kind + "s",
                                  names)

            if chosen:
                st.code(bank.get_sql_of(chosen), language="sql")

    with st.container(border=True):
        panel_title("What the database refuses to do",
                    "These rules are in the database, so a bug in the Python cannot "
                    "get around them")
        st.dataframe(pd.DataFrame([
            {"Rule": "A bag can only ever be issued once",
             "Enforced by": "UNIQUE key on issued_units.unit_id",
             "Why it matters": "Two wards can never be given the same bag by "
                               "mistake."},
            {"Rule": "An expired bag can never be issued",
             "Enforced by": "trigger trg_check_unit_before_issue",
             "Why it matters": "Platelets last 5 days, so an old bag is refused even "
                               "if a nurse picks it."},
            {"Rule": "An incompatible bag can never be issued",
             "Enforced by": "trigger trg_check_compatibility_before_issue",
             "Why it matters": "The INSERT is cancelled by SQL, so even a bug in the "
                               "Python could not cause an unsafe transfusion."},
            {"Rule": "A donation always updates the donor",
             "Enforced by": "trigger trg_donation_added",
             "Why it matters": "The donation count and last donation date can never "
                               "go out of step."},
            {"Rule": "Issuing a bag updates the bag and the request",
             "Enforced by": "trigger trg_after_unit_issued",
             "Why it matters": "The bag becomes Issued and the request becomes "
                               "Fulfilled on its own."},
        ]), width="stretch", hide_index=True)

    st.markdown('<div class="note-box"><b>Try it in the demo:</b> on the '
                '<i>Compatibility &amp; Matching</i> page, issue a bag for a request '
                'and watch the request turn into <i>Fulfilled</i> by itself. Then try '
                'to issue the same bag again, and the database refuses it with an '
                'error.</div>', unsafe_allow_html=True)


def how_it_works_code():
    """Tab 4: how the program itself is written."""
    with st.container(border=True):
        panel_title("Mostly functions, with one small set of classes")
        st.markdown('<p class="panel-text">Almost the whole project is written as '
                    '<b>functions</b>. A function is given some data, works out an '
                    'answer and gives it back, without changing anything else. That '
                    'makes each piece easy to test on its own: you can open a Python '
                    'prompt and call anything in <code>rules.py</code> with no '
                    'database and no screen.</p>'
                    '<p class="panel-text">The one place classes are used is '
                    '<code>models.py</code>, because a donor and a patient are real '
                    'things whose details belong together, and it is the clearest '
                    'place to show inheritance.</p>', unsafe_allow_html=True)

    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            panel_title("The functional programming ideas used")
            st.dataframe(pd.DataFrame([
                {"Idea": "Pure functions", "Where": "rules.py",
                 "What it means": "same input always gives the same answer, and "
                                  "nothing outside is changed"},
                {"Idea": "Functions stored as data",
                 "Where": "rules.CHECK_FOR_COMPONENT",
                 "What it means": "a dictionary holds the four safety checks, so "
                                  "is_compatible() has no if / elif chain"},
                {"Idea": "Higher order functions", "Where": "tables.py",
                 "What it means": "add_column and label_column take a function as an "
                                  "argument and run it for every row"},
                {"Idea": "map, filter and reduce", "Where": "tables.py, rules.py",
                 "What it means": "change every item, keep some items, or fold a list "
                                  "down to one value"},
                {"Idea": "lambda", "Where": "app.py",
                 "What it means": "a tiny function written on one line and passed "
                                  "straight into another function"},
                {"Idea": "Comprehensions", "Where": "everywhere",
                 "What it means": "build a list or a dictionary in one line instead "
                                  "of a for loop"},
                {"Idea": "Nothing is modified", "Where": "tables.py",
                 "What it means": "every helper makes a copy, so a table is never "
                                  "changed behind your back"},
            ]), width="stretch", hide_index=True, height=300)

    with right:
        with st.container(border=True):
            panel_title("The object oriented ideas used",
                        "All of them are in models.py")
            st.dataframe(pd.DataFrame([
                {"Idea": "Class", "Where": "Person",
                 "What it means": "one place that describes what a person is"},
                {"Idea": "Inheritance", "Where": "Donor(Person), Patient(Person)",
                 "What it means": "both reuse Person instead of repeating the name, "
                                  "gender and blood group"},
                {"Idea": "super()", "Where": "Donor.__init__",
                 "What it means": "calls Person's setup first, then adds the extra "
                                  "donor details"},
                {"Idea": "Overriding", "Where": "__str__",
                 "What it means": "each class prints itself differently"},
                {"Idea": "Encapsulation", "Where": "donor.is_eligible()",
                 "What it means": "the object holds its own data and answers "
                                  "questions about itself"},
            ]), width="stretch", hide_index=True, height=300)
            st.caption("Registering a donor makes a Donor object and asks the object "
                       "itself whether that person is allowed to donate.")

    with st.container(border=True):
        panel_title("One job per file", "Built with Python, Streamlit, plotly and "
                                        "SQLite")
        st.dataframe(pd.DataFrame([
            {"File": "app.py", "Style": "functions",
             "What it does": "the 7 pages you are clicking through"},
            {"File": "blood_bank/rules.py", "Style": "functions",
             "What it does": "the transfusion rules, all pure functions"},
            {"File": "blood_bank/database.py", "Style": "functions",
             "What it does": "the only file that opens SQLite"},
            {"File": "blood_bank/bank.py", "Style": "functions",
             "What it does": "every SQL query, grouped page by page"},
            {"File": "blood_bank/tables.py", "Style": "functions",
             "What it does": "higher order helpers for the tables of data"},
            {"File": "blood_bank/charts.py", "Style": "functions",
             "What it does": "the charts"},
            {"File": "blood_bank/colours.py", "Style": "constants",
             "What it does": "every colour, in one place"},
            {"File": "blood_bank/diagrams.py", "Style": "functions",
             "What it does": "the two drawings on this page"},
            {"File": "blood_bank/models.py", "Style": "classes",
             "What it does": "Person, Donor and Patient, the only classes"},
            {"File": "sql/01_tables.sql", "Style": "SQL",
             "What it does": "the 9 tables"},
            {"File": "sql/02_views_triggers.sql", "Style": "SQL",
             "What it does": "the 10 views and the 4 triggers"},
            {"File": "setup_database.py", "Style": "functions",
             "What it does": "builds the database and makes the sample data"},
        ]), width="stretch", hide_index=True, height=460)


# =====================================================================
#  THE MENU AND THE MAIN PROGRAM
# =====================================================================
PAGES = {
    "📊  Overview": overview_page,
    "🧊  Inventory": inventory_page,
    "🔎  Compatibility & Matching": matching_page,
    "📋  Requests": requests_page,
    "🙋  Donors": donors_page,
    "📈  Analytics": analytics_page,
    "📖  How it works": how_it_works_page,
}


def main():
    # The menu down the left hand side
    with st.sidebar:
        st.markdown('<div class="sidebar-logo"><span class="mark">🩸</span>'
                    '<span class="name">Blood Bank</span></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="sidebar-note">Donor compatibility '
                    '&amp; inventory system</div>', unsafe_allow_html=True)
        st.write("")

        chosen_page = st.radio("Go to", list(PAGES), label_visibility="collapsed")

        st.divider()
        if st.button("Refresh", width="stretch"):
            st.rerun()
        st.markdown('<div class="sidebar-note">SQLite &middot; blood_bank.db<br>'
                    + datetime.datetime.now().strftime("%d %b %Y, %H:%M")
                    + '</div>', unsafe_allow_html=True)

    # The first time the dashboard is opened there is no database file
    # yet, so build it here. This is what makes the project work when it
    # is deployed to Streamlit Community Cloud, where nobody can run
    # setup_database.py by hand.
    if not db.database_exists():
        st.info("Setting up the database for the first time. "
                "This only happens once, and takes a few seconds.")

        with st.spinner("Building blood_bank.db ..."):
            try:
                worked = setup_database.main()
            except Exception as error:
                # If two people open the link at the same moment they can
                # both start building. Whoever finishes second lands here,
                # and by then the database is usually already there.
                print("Build failed: " + str(error))
                worked = False

        if not worked and not db.database_exists():
            st.error("The database could not be built. Check that the sql "
                     "folder was uploaded with the rest of the project.")
            return

        st.rerun()

    # Look up the function for the chosen page, and run it
    page_function = PAGES[chosen_page]
    try:
        page_function()
    except DatabaseError as error:
        st.error(str(error))


main()
