"""
models.py
---------
This is the ONLY file in the project that uses classes. Everything else
is written as plain functions.

Classes are used here because a donor and a patient are real things
with several pieces of information that belong together, and because
they let one idea be shown very clearly:

    INHERITANCE
        Donor and Patient both extend Person, since a donor and a
        patient are both people with a name, a gender and a blood
        group. Person is written once and both of them reuse it.

    OVERRIDING
        Person, Donor and Patient each have their own __str__, so
        printing them shows different things:

            Asha Rao (O-, 3 donations)      <- Donor
            Ravi Nair (AB+, ICU)            <- Patient

The rules themselves are NOT re-written in here. The methods below call
the pure functions in rules.py, so the transfusion rules stay in one
place.
"""

import datetime

from . import rules


def to_date(value):
    """Accept either a real date or a 'YYYY-MM-DD' string, give a date.

    The database keeps dates as text but Python works with date
    objects, so this little function is used in a few places.
    """
    if value is None or value == "":
        return None
    if isinstance(value, datetime.date):
        return value
    return datetime.date.fromisoformat(str(value)[:10])


# =====================================================================
#  THE BASE CLASS
# =====================================================================
class Person:
    """A person with a blood group. Donor and Patient both extend this."""

    def __init__(self, full_name, gender, blood_group):
        self.full_name = full_name
        self.gender = gender
        self.blood_group = blood_group

    def antigens(self):
        """The antigens this person's blood carries."""
        return rules.antigens_of(self.blood_group)

    def can_receive_from(self, component="Red Cells"):
        """The blood groups this person could safely be given."""
        return rules.donors_for(self.blood_group, component)

    def can_donate_to(self, component="Red Cells"):
        """The blood groups this person's blood could safely go to."""
        return rules.patients_for(self.blood_group, component)

    def __str__(self):
        return self.full_name + " (" + self.blood_group + ")"


# =====================================================================
#  DONOR  -  gets everything above, and adds the donation rules
# =====================================================================
class Donor(Person):
    """Somebody on the donor register."""

    # The rules a donor has to pass
    MIN_AGE = 18
    MAX_AGE = 65
    MIN_WEIGHT_KG = 45
    DAYS_BETWEEN_DONATIONS = 90

    def __init__(self, full_name, gender, blood_group, date_of_birth, phone,
                 city, weight_kg, email="", last_donation_date=None,
                 total_donations=0, is_active=True, donor_id=None):

        # Let Person set up the three things every person has
        super().__init__(full_name, gender, blood_group)

        # Then the extra things only a donor has
        self.donor_id = donor_id
        self.date_of_birth = to_date(date_of_birth)
        self.phone = phone
        self.email = email
        self.city = city
        self.weight_kg = weight_kg
        self.last_donation_date = to_date(last_donation_date)
        self.total_donations = total_donations
        self.is_active = is_active

    def age(self):
        """Age in whole years, today."""
        today = datetime.date.today()
        years = today.year - self.date_of_birth.year

        # take one off if their birthday has not happened yet this year
        birthday_this_year = (self.date_of_birth.month, self.date_of_birth.day)
        if (today.month, today.day) < birthday_this_year:
            years = years - 1

        return years

    def days_since_last_donation(self):
        """Days since they last gave blood (9999 if they never have)."""
        if self.last_donation_date is None:
            return 9999
        return (datetime.date.today() - self.last_donation_date).days

    def is_eligible(self):
        """True if this donor is allowed to donate today."""
        return self.why_not_eligible() == ""

    def why_not_eligible(self):
        """The reason this donor cannot donate, or "" if they can.

        The checks are kept in a list of (test, message) pairs, so
        is_eligible() above is one line and the two can never disagree
        with each other.
        """
        checks = [
            (not self.is_active,
             "This donor is marked as not active."),
            (self.age() < self.MIN_AGE,
             "Too young - a donor must be at least 18."),
            (self.age() > self.MAX_AGE,
             "Too old - a donor must be 65 or under."),
            (self.weight_kg < self.MIN_WEIGHT_KG,
             "Under 45 kg, which is too light to donate safely."),
            (self.days_since_last_donation() < self.DAYS_BETWEEN_DONATIONS,
             "Donated too recently - "
             + str(self.DAYS_BETWEEN_DONATIONS - self.days_since_last_donation())
             + " more days to wait."),
        ]

        for failed, message in checks:
            if failed:
                return message

        return ""

    def __str__(self):
        """Overrides Person.__str__ to add the number of donations."""
        return (self.full_name + " (" + self.blood_group + ", "
                + str(self.total_donations) + " donations)")


# =====================================================================
#  PATIENT  -  also gets everything from Person
# =====================================================================
class Patient(Person):
    """Somebody admitted in the hospital who might need blood."""

    def __init__(self, full_name, gender, blood_group, age, ward,
                 admitted_on=None, patient_id=None):
        super().__init__(full_name, gender, blood_group)
        self.patient_id = patient_id
        self.age = age
        self.ward = ward
        self.admitted_on = to_date(admitted_on)

    def __str__(self):
        """Overrides Person.__str__ to add the ward."""
        return self.full_name + " (" + self.blood_group + ", " + self.ward + ")"
