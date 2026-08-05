# Blood Bank & Donor Compatibility System

A hospital blood bank dashboard, written in **Python (Streamlit)** with a
**SQL (SQLite)** database.

A hospital blood bank has to answer one question safely, hundreds of times a
week: **which bags on the shelf can this patient actually receive?** Getting it
wrong can kill the patient. This system keeps the donors, the bags and the ward
requests in a SQL database, and lets the database itself enforce the
transfusion rules, so an unsafe issue is impossible rather than just
discouraged.

**In numbers:** 9 tables, 10 views, 4 triggers, 98 stored safety rules, 7
dashboard pages.

---

## Contents

1. [How to run it](#how-to-run-it)
2. [The journey of one bag of blood](#the-journey-of-one-bag-of-blood)
3. [The compatibility rule](#the-compatibility-rule)
4. [The medical rules that are coded in](#the-medical-rules-that-are-coded-in)
5. [FEFO: how a bag is chosen](#fefo-how-a-bag-is-chosen)
6. [The database](#the-database)
7. [What the database refuses to do](#what-the-database-refuses-to-do)
8. [How the code is written](#how-the-code-is-written)
9. [The 7 pages](#the-7-pages)
10. [Putting it online](#putting-it-online)
11. [Things to show when you present it](#things-to-show-when-you-present-it)

---

## How to run it

**Step 1: install the packages**

```bash
pip install -r requirements.txt
```

Only three packages are needed: streamlit, pandas and plotly. SQLite is already
built into Python, so there is no database server to install and no password to
set up. The whole database is one file you can hand in.

**Step 2: build the database**

```bash
python setup_database.py
```

This creates `blood_bank.db` and fills it with a year of made-up but realistic
data: 260 donors, about 520 donations, about 1,150 bags, 140 patients and 220
requests. It runs in five steps:

| Step | What it does |
|---|---|
| 1 | runs `sql/01_tables.sql`, which makes the 9 tables |
| 2 | works out the 98 safe combinations and inserts them |
| 3 | makes up the donors, their donations, and the bags from them |
| 4 | makes up the patients, the requests, and which bag went where |
| 5 | runs `sql/02_views_triggers.sql`, which makes the views and triggers |

The made-up data is written before the triggers exist, so the history can be
written exactly as we want it. From then on the triggers look after everything
the dashboard does.

The blood groups are not picked evenly. They follow the real Indian
distribution (O+ 37%, B+ 32%, A+ 23%, AB- 0.3%), which is why the charts look
like a real blood bank and why O- is nearly always in short supply.

**Step 3: start the dashboard**

```bash
streamlit run app.py
```

It opens at <http://localhost:8501>.

---

## The journey of one bag of blood

Every page of the dashboard is one step of this journey.

| Step | What happens | Where it is saved |
|---|---|---|
| 1. Donor | somebody joins the register (18 to 65, 45 kg+, 90 day gap) | `donors` |
| 2. Donation | they give 450 ml, and their haemoglobin is checked | `donations` |
| 3. Bags made | the donation is split into components, each with its own expiry | `blood_units` |
| 4. Request | a ward asks for blood: routine, urgent or emergency | `blood_requests` |
| 5. Matching | the stock is joined against the compatibility table | (a query) |
| 6. Issued | a bag is handed over, and the triggers do the rest | `issued_units` |

---

## The compatibility rule

A red blood cell carries markers called **antigens**: A, B and Rh. Your plasma
already contains antibodies against every antigen you do *not* have. If a bag
carries an antigen you lack, your antibodies attack it. So red cells are safe
only when:

> **every antigen the donor has is also on the patient**

That one line produces the whole chart:

| Patient | Antigens | Can receive red cells from | Can donate to |
|---|---|---|---|
| O- | none | O- | all 8 groups |
| O+ | Rh | O-, O+ | 4 groups |
| A- | A | O-, A- | 4 groups |
| A+ | A, Rh | O-, O+, A-, A+ | 2 groups |
| B- | B | O-, B- | 4 groups |
| B+ | B, Rh | O-, O+, B-, B+ | 2 groups |
| AB- | A, B | O-, A-, B-, AB- | 2 groups |
| AB+ | A, B, Rh | everyone | 1 group |

**O-** is the universal red cell donor, **AB+** the universal recipient. They
are exact opposites: O- gives to all 8 groups but can receive from only 1.

The four components do not all follow the same rule:

| Component | The rule |
|---|---|
| Red Cells | the donor's antigens must all be on the patient |
| Platelets | the same as red cells |
| Plasma | the other way round, and Rh is ignored |
| Whole Blood | must be an exact blood group match |

Plasma flips because it carries the antibodies instead of the antigens, so AB
is the universal *plasma* donor and O can receive plasma from anyone. Whole
blood has cells and plasma in the same bag, so it must match exactly.

**Where the rules live.** `blood_bank/rules.py` works out all **98** safe
combinations in Python, and `setup_database.py` saves them in the
`compatibility` table. The matching itself is then done by SQL, and a trigger
checks the same table again before any bag is handed over.

---

## The medical rules that are coded in

**How long each component keeps.** These numbers live in the `components`
table, not hidden in the code:

| Component | Keeps for | Made from one 450 ml donation | What it is used for |
|---|---|---|---|
| Platelets | 5 days | 50 ml | helps blood clot, used for cancer patients |
| Whole Blood | 35 days | 450 ml | blood exactly as it was donated |
| Red Cells | 42 days | 220 ml | carries oxygen, used for anaemia and surgery |
| Plasma | 365 days | 200 ml | the liquid part, used for burns and clotting |

The short shelf life of platelets is why they are the component most often
wasted, which you can see on the Analytics page.

**Who is allowed to donate.** Checked in two places: the `Donor` class in
`models.py` when you register somebody, and the view `v_donor_status` in SQL
for the whole register at once.

| Check | Rule |
|---|---|
| Age | 18 to 65 years old |
| Weight | at least 45 kg |
| Haemoglobin | at least 12.5 g/dL |
| Gap since last donation | at least 90 days |
| Status | marked active on the register |

---

## FEFO: how a bag is chosen

**First Expiry, First Out.** When several bags are compatible, the system
offers the one that expires soonest, not the newest one. Blood is donated and
it goes off, so using the oldest safe bag first is what keeps wastage down.

Bags of the exact blood group are still preferred over merely compatible ones,
so rare groups like O- are not used up on patients who could take a common
group instead.

---

## The database

**9 tables**: 3 small lookup tables that never change, and 6 that hold the real
data.

| Table | What it holds |
|---|---|
| `blood_groups` | the 8 groups, their antigens and how common they are |
| `components` | the 4 parts blood is split into, and how long each keeps |
| `compatibility` | every safe (patient, donor, component) combination |
| `donors` | the donor register |
| `donations` | one row each time somebody donates |
| `blood_units` | the individual bags, with expiry and status |
| `patients` | patients admitted in the hospital |
| `blood_requests` | blood asked for by a ward |
| `issued_units` | which bag was given for which request |

How they join together:

```
blood_groups  ->  compatibility  <-  components

blood_groups  ->  donors  ->  donations  ->  blood_units  ->  issued_units

blood_groups  ->  patients  ->  blood_requests  ->  issued_units
```

`donors`, `patients` and `blood_units` all have a `blood_group` foreign key
back to `blood_groups`, and `blood_units`, `blood_requests` and `compatibility`
all have a `component` foreign key back to `components`.

**10 views.** A view is a saved SELECT: once it is made you can use it like a
table.

| View | What it gives you |
|---|---|
| `v_available_units` | every bag that can still be used today, with the donor's name |
| `v_stock_summary` | the 8 by 4 grid of blood group against component |
| `v_expiring_soon` | bags that go out of date within 7 days |
| `v_donor_status` | every donor plus their age, days since last donation, and whether they are eligible |
| `v_eligible_donors` | only the donors who could give blood today |
| `v_request_queue` | the requests still waiting, most urgent first |
| `v_donor_leaderboard` | donors ranked by how many times they have donated |
| `v_stock_by_group` | how many bags of each group we have |
| `v_demand_by_group` | how many bags of each group were asked for in 90 days |
| `v_supply_vs_demand` | the two views above, joined together |

**4 triggers.** A trigger is SQL the database runs by itself when a row is
added. These are the safety rules of the project, and they live in the
database, not in the Python.

| Trigger | What it does |
|---|---|
| `trg_donation_added` | after a donation, updates that donor's count and last donation date |
| `trg_check_unit_before_issue` | refuses a bag that is already used or has expired |
| `trg_check_compatibility_before_issue` | refuses a bag that is not compatible with the patient |
| `trg_after_unit_issued` | marks the bag *Issued* and the request *Fulfilled* |

Three SQLite date functions do most of the work in the views:

```sql
date('now','localtime')      -- today's date
julianday(x)                 -- a date as a number, so two dates can be subtracted
strftime('%Y-%m', x)         -- '2026-08'
```

---

## What the database refuses to do

| Rule | Enforced by | Why it matters |
|---|---|---|
| A bag can only ever be issued once | `UNIQUE` key on `issued_units.unit_id` | Two wards can never be given the same bag by mistake. |
| An expired bag can never be issued | trigger `trg_check_unit_before_issue` | Platelets last 5 days, so an old bag is refused even if a nurse picks it. |
| An incompatible bag can never be issued | trigger `trg_check_compatibility_before_issue` | The INSERT is cancelled by SQL, so even a bug in the Python could not cause an unsafe transfusion. |
| A donation always updates the donor | trigger `trg_donation_added` | The donation count and last donation date can never go out of step. |
| Issuing a bag updates the bag and the request | trigger `trg_after_unit_issued` | The bag becomes *Issued* and the request becomes *Fulfilled* on its own. |

There are also `CHECK` constraints in the tables: a donor must weigh at least
45 kg, haemoglobin must be at least 12.5 g/dL, a bag must expire after it was
collected, and a request must be for 1 to 20 units.

---

## How the code is written

Each file has one job.

```
Summer PEP Project/
    app.py                    the dashboard, one function per page
    setup_database.py         builds the database and the sample data
    requirements.txt
    blood_bank.db             the database (made by setup_database.py)

    blood_bank/
        rules.py              the transfusion rules, all pure functions
        database.py           the only file that opens SQLite
        bank.py               every SQL query, grouped page by page
        tables.py             higher order helpers for tables of data
        charts.py             the charts
        colours.py            every colour, in one place
        diagrams.py           the two drawings on the How it works page
        models.py             Person, Donor and Patient, the only classes

    sql/
        01_tables.sql         the 9 tables
        02_views_triggers.sql the 10 views and the 4 triggers

    .streamlit/config.toml    tells Streamlit to use the dark theme
```

### Mostly functions

Almost everything is written as **functions**: data goes in, an answer comes
out, and nothing else is changed. `rules.py` is completely pure, so you can
test any of it from a Python prompt with no database and no screen:

```python
>>> from blood_bank import rules
>>> rules.donors_for("A+", "Red Cells")
['O-', 'O+', 'A-', 'A+']
```

The functional programming ideas actually used:

| Idea | Where | What it does |
|---|---|---|
| Pure functions | `rules.py` | same input always gives the same answer |
| Functions stored as data | `rules.CHECK_FOR_COMPONENT` | a dictionary holds the four safety checks, so `is_compatible()` has no `if`/`elif` chain, it looks the check up and runs it |
| Higher order functions | `tables.py` | `add_column` and `label_column` take a function and run it for every row |
| `map`, `filter`, `reduce` | `tables.py`, `rules.py` | change every item, keep some items, fold a list into one value |
| `lambda` | `app.py` | a one line function passed straight into another function |
| Comprehensions | everywhere | build a list or dictionary in one line instead of a loop |
| Nothing is modified | `tables.py` | every helper returns a copy, so a table is never changed behind your back |

For example, instead of writing a loop to add the coloured dots to a column,
`app.py` passes in the function that does the work:

```python
shown = tables.label_column(units, "status", "status",
                            lambda value: STATUS_ICONS[value] + " " + value)
```

And `is_compatible()` picks a function out of a dictionary rather than testing
the component with `if`:

```python
CHECK_FOR_COMPONENT = {
    "Whole Blood": whole_blood_is_safe,
    "Red Cells":   red_cells_are_safe,
    "Plasma":      plasma_is_safe,
    "Platelets":   platelets_are_safe,
}

def is_compatible(donor_group, patient_group, component):
    check = CHECK_FOR_COMPONENT[component]      # pick the right function
    return check(donor_group, patient_group)    # then run it
```

### One small set of classes

`models.py` is the only file with classes, because a donor and a patient are
real things whose details belong together, and it is the clearest place to show
**inheritance**:

```python
class Person:
    def __init__(self, full_name, gender, blood_group):
        ...
    def can_receive_from(self, component="Red Cells"):
        return rules.donors_for(self.blood_group, component)

class Donor(Person):
    def __init__(self, full_name, gender, blood_group, date_of_birth, ...):
        super().__init__(full_name, gender, blood_group)   # reuse Person
        ...
    def is_eligible(self):                                 # only a donor has this
        return self.why_not_eligible() == ""
```

The object oriented ideas used, all of them in that one file:

| Idea | Where | What it means |
|---|---|---|
| Class | `Person` | one place that describes what a person is |
| Inheritance | `Donor(Person)`, `Patient(Person)` | both reuse `Person` instead of repeating the name, gender and blood group |
| `super()` | `Donor.__init__` | calls `Person`'s setup first, then adds the extra donor details |
| Overriding | `__str__` | each class prints itself differently |
| Encapsulation | `donor.is_eligible()` | the object holds its own data and answers questions about itself |

`Donor` and `Patient` each override `__str__`, so they print differently:

```
Asha Rao (O-, 3 donations)          <- Donor.__str__
Ravi Nair (AB+, ICU)                <- Patient.__str__
```

The classes do not repeat the transfusion rules. Their methods call the pure
functions in `rules.py`, so the rules stay in one place. Registering a donor
makes a `Donor` object and asks the object itself whether that person is
allowed to donate.

### How a page is built

Every page is put together from the same four pieces, so they all look alike:

```python
page_title("Inventory", "Every bag in the blood bank")   # the heading
kpi_box("Units in stock", 450, "ready to issue today")   # a big number
section("Search the shelves")                            # a sub heading

with st.container(border=True):        # a panel
    panel_title("Shelf map", "How many bags of each group")
    st.plotly_chart(...)               # the chart goes inside the panel
```

The charts are drawn with a see-through background so they sit inside the panel
cleanly, and every colour comes from `colours.py`. A KPI box can be given a
tone, either `"good"`, `"warn"` or `"bad"`, which colours the stripe down its
left edge, so an emergency stands out at a glance without the colour being the
only clue.

---

## The 7 pages

| Page | What is on it |
|---|---|
| **Overview** | Stock, expiring bags, pending requests, the collected and issued trend, low stock alerts |
| **Inventory** | Every bag, a blood group by component shelf map, filters, an expiry check button |
| **Compatibility & Matching** | Pick a patient, see the compatibility grid, the safe bags in stock in FEFO order, and a button to issue one |
| **Requests** | The ward queue (emergencies first), admit a patient, raise a request |
| **Donors** | The register with an eligibility check, register a donor, record a donation, top donors |
| **Analytics** | Donations per month, supply against demand, wastage, demand by ward, donor demographics |
| **How it works** | The whole design explained in four tabs: the idea, the rules, the database, the code |

The How it works page reads the database live: the row counts, the list of
views and triggers, and the SQL of each one all come out of `blood_bank.db`
itself, not from a text file.

---

## Putting it online

The project also runs on **Streamlit Community Cloud**, which is free. Push the
folder to GitHub, then point Streamlit Cloud at `app.py`.

Two things matter for this to work:

**1. The database file is not in the repository.** `blood_bank.db` is listed in
`.gitignore`, because it is generated rather than written by hand. So the first
time the dashboard is opened on the cloud, `app.py` notices the file is missing
and runs `setup_database.main()` itself:

```python
if not db.database_exists():
    st.info("Setting up the database for the first time.")
    with st.spinner("Building blood_bank.db ..."):
        worked = setup_database.main()
    st.rerun()
```

That takes a few seconds and only happens once per container. Without it you
get the message *"The database has not been created yet"*, because nobody can
run `python setup_database.py` on the cloud by hand.

**2. The `sql` folder has to be pushed too.** The build reads
`sql/01_tables.sql` and `sql/02_views_triggers.sql`, so both files must be in
the repository next to `app.py`.

One thing to know for a demo: the cloud gives every app a fresh, temporary
filesystem. If the app goes to sleep and wakes up again, the database is built
again from scratch, so any donor or request you added through the dashboard is
gone and the sample data is back to its starting state. That is fine for
showing the project off, and running it locally keeps your changes.

---

## Things to show when you present it

1. **Overview**: the low stock alerts and the expiring this week chart.
2. **Compatibility & Matching**: pick an O- patient and only O- bags appear.
   Pick an AB+ patient and everything appears. The grid shows the classic red
   cell triangle.
3. Issue a bag, then look at the Requests page. The request has turned into
   *Fulfilled* by itself. That was a trigger, not Python.
4. Try to issue the same bag twice. The database refuses it with
   "This unit is not available for issue."
5. **Analytics**: platelet wastage is the highest, because platelets only keep
   for 5 days.
6. **How it works**, the database tab: the SQL shown there is read out of the
   database file itself.

If you are ever asked "what happens if the Python is wrong?", the answer is on
the Compatibility & Matching page: the three triggers on `issued_units` check
the bag again, so the database refuses an unsafe transfusion even if the
program asks for one.
