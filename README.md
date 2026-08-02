# 🩸 Blood Bank & Donor Compatibility System

A hospital blood bank dashboard, written in **Python (Streamlit)** with a
**SQL (SQLite)** database.

One screen for the blood bank desk: what is in stock, what expires this week,
which patients are waiting, and — the main point of the project — **which bags
can safely be given to which patient**.

---

## How to run it

**Step 1 — install the packages**

```bash
pip install -r requirements.txt
```

**Step 2 — build the database**

```bash
python setup_database.py
```

This creates `blood_bank.db` with 9 tables, 10 views and 4 triggers, and fills
it with a year of made-up but realistic data (260 donors, ~520 donations,
~1,150 bags, 140 patients, 220 requests).

**Step 3 — start the dashboard**

```bash
streamlit run app.py
```

It opens at <http://localhost:8501>.

SQLite is already built into Python, so there is no database server to install
and no password to set up. The whole database is one file you can hand in.

---

## The compatibility rule (the science)

A red blood cell carries markers called **antigens**: A, B and Rh. Your plasma
already contains antibodies against every antigen you do *not* have. If a bag
carries an antigen you lack, your antibodies attack it. So red cells are safe
only when:

> **antigens(donor) ⊆ antigens(patient)**

That one line produces the whole chart:

| Patient | Can receive red cells from |
|---|---|
| O− | O− |
| O+ | O−, O+ |
| A− | O−, A− |
| A+ | O−, O+, A−, A+ |
| B− | O−, B− |
| B+ | O−, O+, B−, B+ |
| AB− | O−, A−, B−, AB− |
| AB+ | everyone |

**O−** is the universal red cell donor, **AB+** the universal recipient.

**Plasma is the other way round**, because plasma carries the antibodies
instead of the antigens — so AB is the universal *plasma* donor and Rh does not
matter. **Whole blood** has both, so it must be an exact match. Platelets follow
the red cell rule.

`blood_bank/rules.py` works out all **98** safe combinations, and
`setup_database.py` stores them in the `compatibility` table — so the matching
itself is done by SQL.

---

## How the code is organised

Each file has one job.

```
Summer PEP Project/
├── app.py                       the dashboard - one function per page
├── setup_database.py            builds the database and the sample data
├── requirements.txt
├── blood_bank.db                the database (made by setup_database.py)
│
├── blood_bank/
│   ├── rules.py                 the transfusion rules - all pure functions
│   ├── database.py              the only file that opens SQLite
│   ├── bank.py                  every SQL query, grouped page by page
│   ├── tables.py                higher order helpers for tables of data
│   ├── charts.py                the charts
│   ├── colours.py               every colour, in one place
│   ├── diagrams.py              the two drawings on the How it works page
│   └── models.py                Person, Donor, Patient - the only classes
│
├── sql/
│   ├── 01_tables.sql            the 9 tables
│   └── 02_views_triggers.sql    the 10 views and the 4 triggers
│
└── .streamlit/config.toml       tells Streamlit to use the dark theme
```

### Mostly functions

Almost everything is written as **functions**: data goes in, an answer comes
out, and nothing else is changed. `rules.py` is completely pure — you can test
any of it from a Python prompt with no database and no screen:

```python
>>> from blood_bank import rules
>>> rules.donors_for("A+", "Red Cells")
['O-', 'O+', 'A-', 'A+']
```

The functional programming ideas actually used:

| Idea | Where | What it does |
|---|---|---|
| Pure functions | `rules.py` | same input always gives the same answer |
| Functions stored as data | `rules.CHECK_FOR_COMPONENT` | a dictionary holds the four safety checks, so `is_compatible()` has no `if`/`elif` chain — it looks the check up and runs it |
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

The charts are drawn with a see-through background so they sit inside the
panel cleanly, and every colour comes from `colours.py`. A KPI box can be given
a tone — `"good"`, `"warn"` or `"bad"` — which colours the stripe down its left
edge, so an emergency stands out at a glance without the colour being the only
clue.

### One small set of classes

`models.py` is the only file with classes, because a donor and a patient are
real things whose details belong together — and it is the clearest place to
show **inheritance**:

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

`Donor` and `Patient` each **override** `__str__`, so they print differently:

```
Asha Rao (O-, 3 donations)          <- Donor.__str__
Ravi Nair (AB+, ICU)                <- Patient.__str__
```

The classes do not repeat the transfusion rules — their methods call the pure
functions in `rules.py`, so the rules stay in one place.

---

## The database

**9 tables** — 3 small lookup tables that never change, and 6 that hold the
real data.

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

```
blood_groups ──┬── compatibility ── components
               │
               ├── donors ── donations ── blood_units ──┐
               │                                        ├── issued_units
               └── patients ── blood_requests ──────────┘
```

**10 views** — `v_available_units`, `v_stock_summary`, `v_expiring_soon`,
`v_donor_status`, `v_eligible_donors`, `v_request_queue`, `v_donor_leaderboard`,
`v_stock_by_group`, `v_demand_by_group`, `v_supply_vs_demand`

**4 triggers** — these are the safety rules, and they live in the database, not
in the Python:

| Trigger | What it does |
|---|---|
| `trg_donation_added` | after a donation, updates that donor's count and last-donation date |
| `trg_check_unit_before_issue` | refuses a bag that is already used or has expired |
| `trg_check_compatibility_before_issue` | refuses a bag that is not compatible with the patient |
| `trg_after_unit_issued` | marks the bag *Issued* and the request *Fulfilled* |

---

## The rules the system enforces

* A bag can only ever be issued **once** (`UNIQUE` on `issued_units.unit_id`)
* An **expired** bag can never be issued (trigger)
* An **incompatible** bag can never be issued (trigger) — the *database*
  refuses it, so even a bug in the Python could not cause an unsafe transfusion
* Donors: 18–65 years old, at least 45 kg, at least 12.5 g/dL haemoglobin,
  and 90 days between donations
* Bags are issued **FEFO** — First Expiry, First Out — so less blood is wasted

Shelf life: platelets 5 days · whole blood 35 · red cells 42 · plasma 365.

---

## The 7 pages

| Page | What is on it |
|---|---|
| **Overview** | Stock, expiring bags, pending requests, the collected/issued trend, low stock alerts |
| **Inventory** | Every bag, a group × component shelf map, filters, an expiry check button |
| **Compatibility & Matching** | Pick a patient → the compatibility grid, the safe bags in stock in FEFO order, and a button to issue one |
| **Requests** | The ward queue (emergencies first), admit a patient, raise a request |
| **Donors** | The register with an eligibility check, register a donor, record a donation, top donors |
| **Analytics** | Donations per month, supply against demand, wastage, demand by ward, donor demographics |
| **How it works** | The whole design explained: diagrams, the rule, the tables, and the real SQL read live out of the database |

---

## Things to show when you present it

1. **Overview** — the low stock alerts and the expiring-this-week chart.
2. **Compatibility & Matching** — pick an O− patient: only O− bags appear.
   Pick an AB+ patient: everything appears. The grid shows the classic
   red cell triangle.
3. Issue a bag, then look at the Requests page — the request has turned into
   *Fulfilled* by itself. That was a trigger, not Python.
4. Try to issue the same bag twice — the database refuses it.
5. **Analytics** — platelet wastage is the highest, because platelets only
   keep for 5 days.
6. **How it works** — the SQL shown on that page is read out of the database
   file itself.
