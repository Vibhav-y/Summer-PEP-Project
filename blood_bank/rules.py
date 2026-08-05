"""
rules.py
--------
The blood transfusion rules.

This module is written in a FUNCTIONAL style:

  * every function is PURE - give it the same input and it always gives
    back the same answer, and it never changes anything outside itself
  * there are no classes and no variables that get updated
  * the functions are built up out of smaller functions
  * functions are even stored in a dictionary (CHECK_FOR_COMPONENT near
    the bottom) and picked out at the moment they are needed

Because the functions are pure they are easy to test: you can call them
straight from a Python prompt without a database or a screen.

The science behind the rules
    A red blood cell carries markers called ANTIGENS: A, B and Rh.
    Your plasma already contains ANTIBODIES against every antigen you
    do NOT have. If a bag carries an antigen you do not have, your
    antibodies attack it and the patient can die.

    So red cells are safe only when:

        the donor's antigens are a subset of the patient's antigens

    O- has no antigens at all  -> it can go to everybody
    AB+ has all the antigens   -> it can receive from everybody

    Plasma is the other way round, because plasma carries the
    antibodies instead of the antigens.

    Whole blood has cells AND plasma, so it must be an exact match.
    Platelets follow the red cell rule.
"""

import datetime

# The 8 blood groups, always kept in this order
BLOOD_GROUPS = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]

# The 4 parts blood is split into
COMPONENTS = ["Whole Blood", "Red Cells", "Plasma", "Platelets"]

# How many days each part stays usable (also stored in the components table)
SHELF_LIFE_DAYS = {
    "Whole Blood": 35,
    "Red Cells": 42,
    "Plasma": 365,
    "Platelets": 5,
}

# How much of each part is made from one 450 ml donation
VOLUME_ML = {
    "Whole Blood": 450,
    "Red Cells": 220,
    "Plasma": 200,
    "Platelets": 50,
}

# Which ABO antigens sit on the red cell
ABO_ANTIGENS = {
    "O": [],
    "A": ["A"],
    "B": ["B"],
    "AB": ["A", "B"],
}


# =====================================================================
#  Working out the antigens
# =====================================================================
def abo_part(blood_group):
    """'AB+' gives back 'AB'."""
    return blood_group[:-1]


def rh_part(blood_group):
    """'AB+' gives back '+'."""
    return blood_group[-1]


def antigens_of(blood_group):
    """All the antigens this blood group carries, e.g. ['A', 'Rh']."""
    abo_antigens = ABO_ANTIGENS[abo_part(blood_group)]

    if rh_part(blood_group) == "+":
        return abo_antigens + ["Rh"]
    return abo_antigens


def is_subset(small_list, big_list):
    """True if every item of the first list is also in the second one.

    all() is a built-in function that is True only when every item of
    what you give it is True, so this is the whole rule in one line.
    """
    return all(item in big_list for item in small_list)


# =====================================================================
#  The four safety checks
#  Each one takes the two blood groups and gives back True or False.
# =====================================================================
def red_cells_are_safe(donor_group, patient_group):
    """The donor's antigens must all be on the patient too."""
    return is_subset(antigens_of(donor_group), antigens_of(patient_group))


def plasma_is_safe(donor_group, patient_group):
    """The other way round, and Rh is ignored (plasma has no cells)."""
    return is_subset(ABO_ANTIGENS[abo_part(patient_group)],
                     ABO_ANTIGENS[abo_part(donor_group)])


def whole_blood_is_safe(donor_group, patient_group):
    """Whole blood must be exactly the same blood group."""
    return donor_group == patient_group


# Platelets follow the red cell rule, so the same function is reused.
platelets_are_safe = red_cells_are_safe


# A dictionary that holds FUNCTIONS instead of numbers or text. Looking
# a component up here gives back the check to run for it. This is why
# is_compatible() below has no if / elif chain in it.
CHECK_FOR_COMPONENT = {
    "Whole Blood": whole_blood_is_safe,
    "Red Cells": red_cells_are_safe,
    "Plasma": plasma_is_safe,
    "Platelets": platelets_are_safe,
}


def is_compatible(donor_group, patient_group, component):
    """The main check, used everywhere else in the project."""
    check = CHECK_FOR_COMPONENT[component]      # pick the right function
    return check(donor_group, patient_group)    # then run it


# =====================================================================
#  Using the check on the whole list of blood groups
# =====================================================================
def donors_for(patient_group, component):
    """Every blood group this patient can safely receive from.

    filter() keeps only the items that a function says True for. The
    function passed to it here is a lambda, which is just a very short
    function written on one line.
    """
    return list(filter(
        lambda donor_group: is_compatible(donor_group, patient_group, component),
        BLOOD_GROUPS))


def patients_for(donor_group, component):
    """Every blood group this donor's blood can safely go to.

    The same idea written as a list comprehension instead of filter().
    """
    return [patient_group for patient_group in BLOOD_GROUPS
            if is_compatible(donor_group, patient_group, component)]


def all_safe_combinations():
    """Every safe (patient, donor, component) row - all 98 of them.

    setup_database.py puts these into the `compatibility` table, so the
    SQL side of the project can use them too.
    """
    return [(patient_group, donor_group, component)
            for component in COMPONENTS
            for patient_group in BLOOD_GROUPS
            for donor_group in BLOOD_GROUPS
            if is_compatible(donor_group, patient_group, component)]


def compatibility_grid(component):
    """A grid of True/False used to draw the compatibility chart.

    grid[patient group][donor group] is True if that pairing is safe.
    """
    return {patient_group: {donor_group: is_compatible(donor_group, patient_group,
                                                       component)
                            for donor_group in BLOOD_GROUPS}
            for patient_group in BLOOD_GROUPS}


# =====================================================================
#  Shelf life - also pure functions
# =====================================================================
def expiry_date(component, collected_on):
    """The date a bag of this component has to be thrown away."""
    return collected_on + datetime.timedelta(days=SHELF_LIFE_DAYS[component])


def days_left(component, collected_on, today=None):
    """Days until that bag expires. Negative means it already has."""
    if today is None:
        today = datetime.date.today()
    return (expiry_date(component, collected_on) - today).days


def has_expired(component, collected_on, today=None):
    return days_left(component, collected_on, today) < 0


def rule_in_words(component):
    """One sentence explaining the rule, shown under the chart."""
    sentences = {
        "Plasma": "AB is the universal plasma donor, and O can receive plasma from "
                  "anyone. Rh does not matter for plasma.",
        "Whole Blood": "Whole blood must be an exact blood group match, because the "
                       "bag contains both red cells and plasma.",
        "Red Cells": "O- is the universal red cell donor. AB+ is the universal red "
                     "cell recipient.",
        "Platelets": "Platelets follow the red cell rule, so O- is the universal "
                     "donor here as well.",
    }
    return sentences[component]
