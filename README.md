# Blood Bank & Donor Compatibility System

A hospital blood bank dashboard, written in **Python (Streamlit)** with a
**SQL (SQLite)** database.

A hospital blood bank has to answer one question safely, hundreds of times a
week: **which bags on the shelf can this patient actually receive?** Getting it
wrong can kill the patient. This system keeps the donors, the bags and the ward
requests in a SQL database, and lets the database itself enforce the
transfusion rules, so an unsafe issue is impossible rather than just
discouraged.

![The Overview page](screenshots/overview.png)

**In numbers:** 9 tables, 10 views, 4 triggers, 98 stored safety rules,
7 dashboard pages, and about 1,150 bags of sample data.

---

## Contents

1. [How to run it](#how-to-run-it)
2. [What the seven pages do](#what-the-seven-pages-do)
3. [The compatibility rule](#the-compatibility-rule)
4. [The complete compatibility tables](#the-complete-compatibility-tables)
5. [How a bag is matched to a patient, step by step](#how-a-bag-is-matched-to-a-patient-step-by-step)
6. [The medical rules that are coded in](#the-medical-rules-that-are-coded-in)
7. [The database](#the-database)
8. [What the database refuses to do](#what-the-database-refuses-to-do)
9. [How the code is written](#how-the-code-is-written)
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

The made-up data is written **before** the triggers exist. That is on purpose:
the triggers would fight the historical data (they refuse to issue a bag that
has since expired, for example), so the history is written first and the
triggers take over for everything the dashboard does afterwards.

The blood groups are not picked evenly. They follow the real Indian
distribution (O+ 37%, B+ 32%, A+ 23%, AB- 0.3%), which is why the charts look
like a real blood bank, and why O- is nearly always in short supply.

**Step 3: start the dashboard**

```bash
streamlit run app.py
```

It opens at <http://localhost:8501>. Each page has its own address, so a page
can be bookmarked or shared:

```
http://localhost:8501/?page=inventory
http://localhost:8501/?page=matching
```

---

## What the seven pages do

### 1. Overview

The state of the blood bank right now. Five numbers along the top, then stock
by blood group and by component, the daily flow of blood in and out, and what
is about to expire.

![The Overview page](screenshots/overview.png)

The coloured stripe on a number box turns orange or red when something needs
attention, so an emergency is visible without reading anything. Underneath,
every blood group and component combination that is running low is listed:

![Stock alerts](screenshots/overview-alerts.png)

Critical means 2 bags or fewer, low means 5 or fewer. In the sample data the
rare groups (AB-, B-, A-) are nearly always critical, which is exactly what a
real blood bank sees.

### 2. Inventory

Every bag in the building. The shelf map at the top is a heat map of blood
group against component, and the table below can be filtered by status, blood
group and component.

![The Inventory page](screenshots/inventory.png)

The bags expiring soonest are at the top, so the first thing the desk sees is
what has to be used today. The **Run expiry check** button marks every
out-of-date bag as *Expired* in one go.

### 3. Compatibility & Matching

The heart of the project, and the page to demonstrate first.

![The Compatibility and Matching page](screenshots/matching-red-cells.png)

The page is laid out so that the whole job fits on one screen, with no
scrolling in the middle of it. **Choosing the patient is on the left, and
acting on that choice is on the right:**

* **left, top** - pick the component and the patient, either from the queue of
  open requests or just by typing a blood group
* **left, below** - the blood groups that patient can safely receive, as
  coloured chips, with the rule for that component in one sentence
* **right, top** - every matching bag actually on the shelf, exact blood group
  first and then first-to-expire
* **right, below** - the form that issues one, which the database checks again
  before allowing

Underneath, out of the way of the day-to-day job, is the part that explains
*why*: the safety grid, and the donors who could be called in if the shelf runs
dry.

![The safety grid and the donors who could be called in](screenshots/matching-grid.png)

In the grid the patients run down the side and the donors across the top, a
tick means that pairing is safe, and the red box is the row for the patient
being looked at. It changes shape with the component: red cells give the
classic triangle, and whole blood is just the diagonal, because it has to be an
exact match.

![Whole blood is an exact match only](screenshots/matching.png)

### 4. Requests

The queue of blood the wards have asked for, emergencies first and then the
oldest request.

![The Requests page](screenshots/requests.png)

The *Issued* column is a small bar, so you can see at a glance how close each
request is to being filled. Underneath are the forms to admit a patient and to
raise a new request.

### 5. Donors

The donor register, with a search box and an "only eligible today" filter.

![The Donors page](screenshots/donors.png)

The *Eligible* column is worked out by SQL for every donor at once (the view
`v_donor_status`), and the same five rules are checked again by the `Donor`
class when you register somebody new. The other two tabs record a donation and
show the top donors.

### 6. Analytics

Whether the blood bank is keeping up: donations per month, supply against
demand, wastage, demand by ward, and who the donors are.

![The Analytics page](screenshots/analytics.png)

![More analytics](screenshots/analytics-lower.png)

Platelet wastage is by far the highest, because platelets only keep for 5 days.
That single fact explains most of the wastage number at the top of the page.

### 7. How it works

The whole design explained inside the app, in four tabs, so you can present the
project from the screen without any notes.

![The How it works page](screenshots/how-it-works.png)

**The rules** tab explains the antigen rule and lists every blood group with
how many groups it can receive from and donate to:

![The rules tab](screenshots/how-it-works-rules.png)

**The database** tab draws all 9 tables with their keys, counts the rows live,
and lets you read the real SQL of any view or trigger straight out of the
database file:

![The database tab](screenshots/how-it-works-database.png)

**The code** tab lists the functional programming ideas and the object oriented
ideas the project uses, and what each file is for:

![The code tab](screenshots/how-it-works-code.png)

---

## The compatibility rule

This is the part to understand properly, because everything else in the project
is built on it.

### What is actually happening in the blood

A red blood cell is covered in markers called **antigens**. Three matter here:
**A**, **B** and **Rh**. Which ones you have is what your blood group *is*:

| Blood group | Antigens on the red cell |
|---|---|
| O- | none |
| O+ | Rh |
| A- | A |
| A+ | A, Rh |
| B- | B |
| B+ | B, Rh |
| AB- | A, B |
| AB+ | A, B, Rh |

Your plasma contains **antibodies** against every antigen you do *not* have.
Somebody with blood group A has anti-B antibodies floating in their plasma,
ready to attack any B antigen that turns up. This is not something you build up
by being exposed to it: it is there from birth.

So if a bag of B+ red cells is given to an A- patient, the patient's anti-B
antibodies attack the donated cells immediately. The cells burst, the kidneys
clog with the debris, and the patient can die within minutes. This is called a
haemolytic transfusion reaction, and preventing it is the reason a blood bank
exists.

### The rule in one line

Red cells are safe only when:

> **every antigen the donor has is also on the patient**

If the donor has nothing the patient lacks, there is nothing for the patient's
antibodies to attack. That is the whole rule, and it is written in the code
exactly like that:

```python
def is_subset(small_list, big_list):
    """True if every item of the first list is also in the second one."""
    return all(item in big_list for item in small_list)


def red_cells_are_safe(donor_group, patient_group):
    """The donor's antigens must all be on the patient too."""
    return is_subset(antigens_of(donor_group), antigens_of(patient_group))
```

Two consequences fall straight out of it:

* **O- has no antigens at all**, so it is a subset of every group. O- red cells
  can go to anybody. That is why O- is the blood flown to disasters and kept
  for emergencies where there is no time to test, and why it is always the
  group in shortest supply.
* **AB+ has every antigen**, so every group is a subset of it. An AB+ patient
  can receive red cells from anybody.

They are exact opposites: O- gives to all 8 groups and receives from 1, AB+
receives from all 8 and gives to 1.

### Plasma is the other way round

Plasma is the liquid part, with no red cells in it. It carries the
**antibodies** instead of the antigens, so the danger runs in the opposite
direction: the donated antibodies attack the patient's own cells. The test
flips over:

> **every antigen the patient has must also be on the donor**

```python
def plasma_is_safe(donor_group, patient_group):
    """The other way round, and Rh is ignored (plasma has no cells)."""
    return is_subset(ABO_ANTIGENS[abo_part(patient_group)],
                     ABO_ANTIGENS[abo_part(donor_group)])
```

So for plasma, **AB is the universal donor** and **O can receive from anyone** -
the mirror image of red cells. Rh is ignored completely, because Rh lives on
the red cell and there are no red cells in a bag of plasma.

### Whole blood and platelets

**Whole blood** is the bag exactly as it was donated: cells *and* plasma. Both
rules have to hold at once, and the only way to satisfy both is an exact match.
That is why the whole blood grid is just a diagonal line.

**Platelets** follow the red cell rule. In the code the same function is simply
reused under a second name, which is the honest way to say "these are the same
rule":

```python
platelets_are_safe = red_cells_are_safe
```

### Choosing the right check without an if-chain

Because each component has its own test, the four functions are kept in a
dictionary and looked up by name. There is no `if` / `elif` chain anywhere:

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

Adding a fifth component later would mean writing one function and adding one
line to that dictionary. Nothing else in the project would change.

---

## The complete compatibility tables

These are every combination the system allows, generated by `rules.py` and
stored in the `compatibility` table. **Y** means that transfusion is safe.
Read a row as "this patient can receive from these donors".

#### Whole Blood - 8 safe combinations

| Patient \ Donor | O- | O+ | A- | A+ | B- | B+ | AB- | AB+ |
|---|---|---|---|---|---|---|---|---|
| **O-** | Y | . | . | . | . | . | . | . |
| **O+** | . | Y | . | . | . | . | . | . |
| **A-** | . | . | Y | . | . | . | . | . |
| **A+** | . | . | . | Y | . | . | . | . |
| **B-** | . | . | . | . | Y | . | . | . |
| **B+** | . | . | . | . | . | Y | . | . |
| **AB-** | . | . | . | . | . | . | Y | . |
| **AB+** | . | . | . | . | . | . | . | Y |

#### Red Cells - 27 safe combinations

| Patient \ Donor | O- | O+ | A- | A+ | B- | B+ | AB- | AB+ |
|---|---|---|---|---|---|---|---|---|
| **O-** | Y | . | . | . | . | . | . | . |
| **O+** | Y | Y | . | . | . | . | . | . |
| **A-** | Y | . | Y | . | . | . | . | . |
| **A+** | Y | Y | Y | Y | . | . | . | . |
| **B-** | Y | . | . | . | Y | . | . | . |
| **B+** | Y | Y | . | . | Y | Y | . | . |
| **AB-** | Y | . | Y | . | Y | . | Y | . |
| **AB+** | Y | Y | Y | Y | Y | Y | Y | Y |

#### Plasma - 36 safe combinations

| Patient \ Donor | O- | O+ | A- | A+ | B- | B+ | AB- | AB+ |
|---|---|---|---|---|---|---|---|---|
| **O-** | Y | Y | Y | Y | Y | Y | Y | Y |
| **O+** | Y | Y | Y | Y | Y | Y | Y | Y |
| **A-** | . | . | Y | Y | . | . | Y | Y |
| **A+** | . | . | Y | Y | . | . | Y | Y |
| **B-** | . | . | . | . | Y | Y | Y | Y |
| **B+** | . | . | . | . | Y | Y | Y | Y |
| **AB-** | . | . | . | . | . | . | Y | Y |
| **AB+** | . | . | . | . | . | . | Y | Y |

#### Platelets - 27 safe combinations

| Patient \ Donor | O- | O+ | A- | A+ | B- | B+ | AB- | AB+ |
|---|---|---|---|---|---|---|---|---|
| **O-** | Y | . | . | . | . | . | . | . |
| **O+** | Y | Y | . | . | . | . | . | . |
| **A-** | Y | . | Y | . | . | . | . | . |
| **A+** | Y | Y | Y | Y | . | . | . | . |
| **B-** | Y | . | . | . | Y | . | . | . |
| **B+** | Y | Y | . | . | Y | Y | . | . |
| **AB-** | Y | . | Y | . | Y | . | Y | . |
| **AB+** | Y | Y | Y | Y | Y | Y | Y | Y |

**8 + 27 + 36 + 27 = 98**, which is exactly the number of rows in the
`compatibility` table. Notice that the plasma table is the red cell table
mirrored along the diagonal, and that the whole blood table is the diagonal on
its own.

Counted per group, for red cells:

| Blood group | Can receive from | Can donate to |
|---|---|---|
| O- | 1 group | all 8 groups |
| O+ | 2 groups | 4 groups |
| A- | 2 groups | 4 groups |
| A+ | 4 groups | 2 groups |
| B- | 2 groups | 4 groups |
| B+ | 4 groups | 2 groups |
| AB- | 4 groups | 2 groups |
| AB+ | all 8 groups | 1 group |

You can check any of this yourself without opening the dashboard:

```python
>>> from blood_bank import rules
>>> rules.donors_for("A+", "Red Cells")
['O-', 'O+', 'A-', 'A+']
>>> rules.donors_for("A+", "Plasma")
['A-', 'A+', 'AB-', 'AB+']
>>> rules.patients_for("O-", "Red Cells")
['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+']
>>> len(rules.all_safe_combinations())
98
```

---

## How a bag is matched to a patient, step by step

This is what happens when you press **Issue this bag**.

### Step 1: the rules are worked out in Python, once

`setup_database.py` asks `rules.py` for every safe combination and writes them
into the database:

```python
def insert_compatibility_rules():
    safe_combinations = rules.all_safe_combinations()
    db.command_many(
        "INSERT INTO compatibility (patient_group, donor_group, component) "
        "VALUES (?, ?, ?)",
        safe_combinations)
```

From that point on the rules are **data in a table**, not code. That is what
lets SQL do the matching.

### Step 2: the shelf is joined against those rules

When you pick a patient, the dashboard runs one query. It joins the available
stock onto the `compatibility` table, so only safe bags can come back:

```sql
SELECT u.unit_id, u.unit_code, u.blood_group, u.component, u.volume_ml,
       u.expires_on, u.days_to_expiry, u.storage_location, u.donor_name,
       CASE WHEN u.blood_group = ? THEN 1 ELSE 0 END AS exact_match
FROM v_available_units u
JOIN compatibility c ON c.donor_group = u.blood_group
                    AND c.component   = u.component
WHERE c.patient_group = ?
  AND u.component     = ?
ORDER BY exact_match DESC, u.expires_on
```

Three things are worth pointing at in that query:

* `v_available_units` is a **view**, so "available" already means *status is
  Available and it has not expired*. The rule is written once, in SQL.
* The `JOIN` is the compatibility check. A bag that is not safe simply has no
  matching row in `compatibility`, so it never comes back.
* `ORDER BY exact_match DESC, u.expires_on` is the whole issuing policy in one
  line, explained next.

### Step 3: which bag to offer first

**Exact blood group first.** If an O+ patient could have either an O+ bag or an
O- bag, the O+ bag is offered. O- is precious - it is the only thing an O-
patient can receive - so it is not spent on a patient who has alternatives.

**Then first expiry, first out (FEFO).** Among equally good bags, the one that
expires soonest is offered. Blood goes off, so using the oldest safe bag first
is what keeps wastage down. A blood bank that always reached for the freshest
bag would end up throwing away everything else.

### Step 4: the database checks it all over again

Pressing the button runs a single `INSERT`. Nothing is checked in Python:

```python
def issue_unit(request_id, unit_id, issued_by):
    db.command(
        "INSERT INTO issued_units (request_id, unit_id, issued_on, issued_by) "
        "VALUES (?, ?, datetime('now','localtime'), ?)",
        (request_id, unit_id, issued_by))
```

Three triggers sit on that table and fire before the row is allowed in. This is
the compatibility one:

```sql
CREATE TRIGGER trg_check_compatibility_before_issue
BEFORE INSERT ON issued_units
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1
        FROM blood_units    u
        JOIN blood_requests r ON r.request_id = NEW.request_id
        JOIN patients       p ON p.patient_id = r.patient_id
        JOIN compatibility  c ON c.patient_group = p.blood_group
                             AND c.donor_group   = u.blood_group
                             AND c.component     = u.component
        WHERE u.unit_id   = NEW.unit_id
          AND u.component = r.component
    )
    THEN RAISE(ABORT, 'INCOMPATIBLE: this unit cannot be given to this patient.')
    END;
END;
```

`RAISE(ABORT, ...)` cancels the insert and sends that message back to the
program. So even if somebody edited the Python to offer the wrong bag, or wrote
their own script against the database file, the transfusion would still be
refused. **The safety rule does not depend on the application being correct.**

### Step 5: everything updates itself

Once the row is in, a fourth trigger marks the bag as *Issued* and works out
whether the request is now complete:

```sql
CREATE TRIGGER trg_after_unit_issued
AFTER INSERT ON issued_units
BEGIN
    UPDATE blood_units SET status = 'Issued' WHERE unit_id = NEW.unit_id;

    UPDATE blood_requests
    SET status = CASE
                     WHEN (SELECT COUNT(*) FROM issued_units
                           WHERE request_id = NEW.request_id) >= units_required
                     THEN 'Fulfilled'
                     ELSE 'Partly Done'
                 END
    WHERE request_id = NEW.request_id;
END;
```

The dashboard never writes "Fulfilled" anywhere. Go to the Requests page after
issuing a bag and the status has already changed.

---

## The medical rules that are coded in

**How long each component keeps.** These numbers live in the `components`
table, not hidden in the code, so you can point at a row and say "that is where
5 days comes from":

| Component | Keeps for | Made from one 450 ml donation | What it is used for |
|---|---|---|---|
| Platelets | 5 days | 50 ml | helps blood clot, used for cancer patients |
| Whole Blood | 35 days | 450 ml | blood exactly as it was donated |
| Red Cells | 42 days | 220 ml | carries oxygen, used for anaemia and surgery |
| Plasma | 365 days | 200 ml | the liquid part, used for burns and clotting |

One 450 ml donation is usually split into red cells and plasma, and sometimes
platelets as well, which is why about 1,150 bags come from about 520 donations.
Splitting is what lets one donation help three patients.

**Who is allowed to donate.** Checked in two places: the `Donor` class in
`models.py` when you register somebody, and the view `v_donor_status` in SQL
for the whole register at once.

| Check | Rule | Why |
|---|---|---|
| Age | 18 to 65 years old | safety of the donor |
| Weight | at least 45 kg | 450 ml is too much to take from a smaller person |
| Haemoglobin | at least 12.5 g/dL | taking blood from an anaemic donor makes them worse |
| Gap since last donation | at least 90 days | the body needs about 3 months to replace the iron |
| Status | marked active on the register | people who have asked to be taken off |

The `Donor` class does not just answer yes or no; it can say which rule failed,
which is what the registration form shows:

```python
>>> young = Donor("Test", "Male", "A+", date(2012, 1, 1), "9", "Pune", 60)
>>> young.is_eligible()
False
>>> young.why_not_eligible()
'Too young - a donor must be at least 18.'
```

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
all have a `component` foreign key back to `components`. The same picture is
drawn properly on the How it works page.

**10 views.** A view is a saved SELECT: once it is made you can use it like a
table. Views are how a rule gets written down only once.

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

Views can be built on top of other views: `v_expiring_soon` is just a `SELECT`
from `v_available_units`, and `v_eligible_donors` is a `SELECT` from
`v_donor_status`. That is why "available" and "eligible" can never come to mean
two different things in two different places.

**4 triggers.** A trigger is SQL the database runs by itself when a row is
added. These are the safety rules of the project, and they live in the
database, not in the Python:

| Trigger | When | What it does |
|---|---|---|
| `trg_donation_added` | after a donation is inserted | updates that donor's count and last donation date |
| `trg_check_unit_before_issue` | before a bag is issued | refuses a bag that is already used or has expired |
| `trg_check_compatibility_before_issue` | before a bag is issued | refuses a bag that is not compatible with the patient |
| `trg_after_unit_issued` | after a bag is issued | marks the bag *Issued* and the request *Fulfilled* |

**Constraints.** On top of the triggers, the tables themselves refuse bad data:
a donor must weigh at least 45 kg, haemoglobin must be at least 12.5 g/dL, a
bag must expire after it was collected, a request must be for 1 to 20 units,
and `issued_units.unit_id` is `UNIQUE` so one bag can never go to two people.

**The date functions.** Three SQLite functions do most of the work in the
views, and they are worth knowing for the viva:

```sql
date('now','localtime')      -- today's date
julianday(x)                 -- a date as a number, so two dates can be subtracted
strftime('%Y-%m', x)         -- '2026-08'
```

For example, this is how a view works out a donor's age entirely in SQL:

```sql
CAST((julianday(date('now','localtime')) - julianday(d.date_of_birth)) / 365.25
     AS INTEGER) AS age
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

You can prove all of this from a Python prompt in a few lines:

```python
>>> from blood_bank import bank
>>> from blood_bank.database import DatabaseError
>>> bank.issue_unit(131, 816, "Test")          # a B+ bag for an O- patient
DatabaseError: INCOMPATIBLE: this unit cannot be given to this patient.
>>> bank.issue_unit(43, 900, "Test")           # a bag that is already issued
DatabaseError: This unit is not available for issue.
```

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
        ui.py                 builds the HTML tables, badges and bars
        charts.py             the charts
        colours.py            every colour, and the stylesheet
        diagrams.py           the two drawings on the How it works page
        models.py             Person, Donor and Patient, the only classes

    sql/
        01_tables.sql         the 9 tables
        02_views_triggers.sql the 10 views and the 4 triggers

    screenshots/              the pictures used in this README
    .streamlit/config.toml    tells Streamlit to use the dark theme
```

### Mostly functions

Almost everything is written as **functions**: data goes in, an answer comes
out, and nothing else is changed. `rules.py` is completely pure, so you can
test any of it from a Python prompt with no database and no screen.

The functional programming ideas actually used:

| Idea | Where | What it does |
|---|---|---|
| Pure functions | `rules.py` | same input always gives the same answer |
| Functions stored as data | `rules.CHECK_FOR_COMPONENT` | a dictionary holds the four safety checks, so `is_compatible()` has no `if`/`elif` chain |
| Higher order functions | `tables.py` | `add_column` and `label_column` take a function and run it for every row |
| `map`, `filter`, `reduce` | `tables.py`, `rules.py` | change every item, keep some items, fold a list into one value |
| `lambda` | `app.py` | a one line function passed straight into another function |
| Comprehensions | everywhere | build a list or dictionary in one line instead of a loop |
| Nothing is modified | `tables.py` | every helper returns a copy, so a table is never changed behind your back |

For example, instead of writing a loop to work out a column, `app.py` passes in
the function that does the work:

```python
shown = tables.label_column(donors, "eligible_now", "Eligible",
                            lambda flag: "Yes" if flag == 1 else "Not yet")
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

Every page is put together from the same pieces, so they all look alike:

```python
page_title("Inventory", "Every bag in the blood bank")   # the heading
kpi_box("Units in stock", 450, "ready to issue")         # a big number
section("Search the shelves")                            # a sub heading

with st.container(border=True):        # a panel
    panel_title("Shelf map", "How many bags of each group")
    chart(charts.stock_heatmap(...))   # the chart goes inside the panel

show_table(ui.table(units, group_columns=["Group"],      # an HTML table
                    badge_columns=["Status"]))
```

### Why it does not look like a Streamlit app

Two files do that work. `colours.py` holds every colour and the stylesheet: it
hides the furniture Streamlit puts on every app (the coloured bar at the top,
the Deploy button, the hamburger menu, the footer) and restyles what is left -
the sidebar becomes a nav list, the tabs become pills, and the whole thing uses
the computer's own interface font instead of Streamlit's.

`ui.py` replaces Streamlit's table widget, which is a spreadsheet drawn on a
canvas and cannot be styled. The tables here are plain HTML instead, which is
why they can have a sticky header, coloured blood group pills, small bars for
progress, and numbers lined up on the right.

---

## Putting it online

The project also runs on **Streamlit Community Cloud**, which is free. Push the
folder to GitHub, then point Streamlit Cloud at `app.py`.

Two things matter for this to work:

**1. The database file is not in the repository.** `blood_bank.db` is listed in
`.gitignore`, because it is generated rather than written by hand. So the first
time the dashboard is opened on the cloud, `app.py` notices the file is missing
and builds it itself:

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

1. **Overview** - the low stock alerts and the expiring this week chart. Point
   out that the rare groups are the ones in trouble, which is what happens in
   reality.
2. **Compatibility & Matching** - pick an O- patient and only O- bags appear.
   Pick an AB+ patient and everything appears. Switch the component to whole
   blood and watch the grid collapse to a diagonal.
3. Issue a bag, then look at the Requests page. The request has turned into
   *Fulfilled* by itself. That was a trigger, not Python.
4. Try to issue the same bag twice. The database refuses it with
   "This unit is not available for issue."
5. **Analytics** - platelet wastage is the highest, because platelets only keep
   for 5 days.
6. **How it works**, the database tab - the SQL shown there is read out of the
   database file itself, not from a text file.

If you are ever asked *"what happens if the Python is wrong?"*, the answer is
the three triggers on `issued_units`: the database checks the bag again, so it
refuses an unsafe transfusion even if the program asks for one.
