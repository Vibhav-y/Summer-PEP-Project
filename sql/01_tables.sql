-- =====================================================================
--  BLOOD BANK & DONOR COMPATIBILITY SYSTEM
--  File 1 of 2 : the tables
--  Database    : SQLite 3
-- =====================================================================
--  There are 9 tables:
--     3 small "lookup" tables that never change  (blood_groups,
--       components, compatibility)
--     6 tables that hold the real data           (donors, donations,
--       blood_units, patients, blood_requests, issued_units)
-- =====================================================================

PRAGMA foreign_keys = ON;

-- Delete the old tables first, so the script can be run again.
-- Child tables are dropped before parent tables.
DROP TABLE IF EXISTS issued_units;
DROP TABLE IF EXISTS blood_requests;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS blood_units;
DROP TABLE IF EXISTS donations;
DROP TABLE IF EXISTS donors;
DROP TABLE IF EXISTS compatibility;
DROP TABLE IF EXISTS components;
DROP TABLE IF EXISTS blood_groups;


-- ---------------------------------------------------------------------
-- TABLE 1 : blood_groups
-- The 8 blood groups. Everything else points back to this table.
-- ---------------------------------------------------------------------
CREATE TABLE blood_groups (
    blood_group     TEXT PRIMARY KEY,   -- 'O+', 'A-', 'AB+' ...
    abo_type        TEXT NOT NULL,      -- 'O', 'A', 'B' or 'AB'
    rh_factor       TEXT NOT NULL,      -- '+' or '-'
    antigens        TEXT NOT NULL,      -- what is ON the red cell
    antibodies      TEXT NOT NULL,      -- what is IN the plasma
    population_pct  REAL NOT NULL       -- % of people in India
);


-- ---------------------------------------------------------------------
-- TABLE 2 : components
-- Blood is split into parts. Each part keeps for a different time.
-- ---------------------------------------------------------------------
CREATE TABLE components (
    component        TEXT PRIMARY KEY,  -- 'Red Cells', 'Plasma' ...
    shelf_life_days  INTEGER NOT NULL,  -- how long one bag stays usable
    volume_ml        INTEGER NOT NULL,  -- made from one 450 ml donation
    description      TEXT NOT NULL
);


-- ---------------------------------------------------------------------
-- TABLE 3 : compatibility
-- One row for every combination that is SAFE.
-- If a (patient, donor, component) row is missing here, that
-- transfusion is not allowed.
-- The rows are worked out by blood_bank/rules.py and inserted by
-- setup_database.py.
-- ---------------------------------------------------------------------
CREATE TABLE compatibility (
    patient_group  TEXT NOT NULL,
    donor_group    TEXT NOT NULL,
    component      TEXT NOT NULL,

    PRIMARY KEY (patient_group, donor_group, component),
    FOREIGN KEY (patient_group) REFERENCES blood_groups(blood_group),
    FOREIGN KEY (donor_group)   REFERENCES blood_groups(blood_group),
    FOREIGN KEY (component)     REFERENCES components(component)
);


-- ---------------------------------------------------------------------
-- TABLE 4 : donors
-- The people who give blood.
-- ---------------------------------------------------------------------
CREATE TABLE donors (
    donor_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name           TEXT NOT NULL,
    gender              TEXT NOT NULL,
    date_of_birth       TEXT NOT NULL,          -- stored as 'YYYY-MM-DD'
    blood_group         TEXT NOT NULL,
    phone               TEXT NOT NULL UNIQUE,   -- no two donors share a number
    email               TEXT,
    city                TEXT NOT NULL,
    weight_kg           REAL NOT NULL,
    last_donation_date  TEXT,                   -- empty = has never donated
    total_donations     INTEGER NOT NULL DEFAULT 0,
    is_active           INTEGER NOT NULL DEFAULT 1,   -- 1 = yes, 0 = no
    registered_on       TEXT NOT NULL,

    FOREIGN KEY (blood_group) REFERENCES blood_groups(blood_group),
    CHECK (weight_kg >= 45),                    -- too light to donate
    CHECK (gender IN ('Male', 'Female', 'Other'))
);

CREATE INDEX idx_donors_group ON donors(blood_group);
CREATE INDEX idx_donors_city  ON donors(city);


-- ---------------------------------------------------------------------
-- TABLE 5 : donations
-- One row every time a donor actually gives blood.
-- ---------------------------------------------------------------------
CREATE TABLE donations (
    donation_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id        INTEGER NOT NULL,
    donation_date   TEXT NOT NULL,
    volume_ml       INTEGER NOT NULL DEFAULT 450,
    hemoglobin_gdl  REAL NOT NULL,
    camp_name       TEXT,                       -- empty = came to the hospital
    collected_by    TEXT NOT NULL,

    FOREIGN KEY (donor_id) REFERENCES donors(donor_id),
    CHECK (hemoglobin_gdl >= 12.5)              -- too low to donate safely
);

CREATE INDEX idx_donations_date  ON donations(donation_date);
CREATE INDEX idx_donations_donor ON donations(donor_id);


-- ---------------------------------------------------------------------
-- TABLE 6 : blood_units
-- The actual bags in the fridge. One donation makes 1 to 3 bags.
-- ---------------------------------------------------------------------
CREATE TABLE blood_units (
    unit_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_code         TEXT NOT NULL UNIQUE,     -- printed on the bag
    donation_id       INTEGER NOT NULL,
    blood_group       TEXT NOT NULL,
    component         TEXT NOT NULL,
    volume_ml         INTEGER NOT NULL,
    collected_on      TEXT NOT NULL,
    expires_on        TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'Available',
    storage_location  TEXT NOT NULL,            -- 'FRIDGE-A / R3'

    FOREIGN KEY (donation_id) REFERENCES donations(donation_id),
    FOREIGN KEY (blood_group) REFERENCES blood_groups(blood_group),
    FOREIGN KEY (component)   REFERENCES components(component),
    CHECK (expires_on > collected_on),
    CHECK (status IN ('Available', 'Issued', 'Expired', 'Discarded'))
);

CREATE INDEX idx_units_status  ON blood_units(status);
CREATE INDEX idx_units_expires ON blood_units(expires_on);


-- ---------------------------------------------------------------------
-- TABLE 7 : patients
-- The people admitted in the hospital who may need blood.
-- ---------------------------------------------------------------------
CREATE TABLE patients (
    patient_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name    TEXT NOT NULL,
    gender       TEXT NOT NULL,
    age          INTEGER NOT NULL,
    blood_group  TEXT NOT NULL,
    ward         TEXT NOT NULL,                 -- ICU, Maternity ...
    admitted_on  TEXT NOT NULL,

    FOREIGN KEY (blood_group) REFERENCES blood_groups(blood_group),
    CHECK (age BETWEEN 0 AND 120)
);


-- ---------------------------------------------------------------------
-- TABLE 8 : blood_requests
-- A doctor asking the blood bank for blood for one patient.
-- ---------------------------------------------------------------------
CREATE TABLE blood_requests (
    request_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id         INTEGER NOT NULL,
    component          TEXT NOT NULL,
    units_required     INTEGER NOT NULL,
    urgency            TEXT NOT NULL DEFAULT 'Routine',
    requested_on       TEXT NOT NULL,           -- 'YYYY-MM-DD HH:MM:SS'
    required_by        TEXT NOT NULL,
    requesting_doctor  TEXT NOT NULL,
    status             TEXT NOT NULL DEFAULT 'Pending',

    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (component)  REFERENCES components(component),
    CHECK (units_required BETWEEN 1 AND 20),
    CHECK (urgency IN ('Routine', 'Urgent', 'Emergency')),
    CHECK (status IN ('Pending', 'Partly Done', 'Fulfilled', 'Cancelled'))
);

CREATE INDEX idx_requests_status ON blood_requests(status);


-- ---------------------------------------------------------------------
-- TABLE 9 : issued_units
-- Which bag was handed over for which request.
-- unit_id is UNIQUE, so the same bag can never be given out twice.
-- ---------------------------------------------------------------------
CREATE TABLE issued_units (
    issue_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  INTEGER NOT NULL,
    unit_id     INTEGER NOT NULL UNIQUE,
    issued_on   TEXT NOT NULL,
    issued_by   TEXT NOT NULL,

    FOREIGN KEY (request_id) REFERENCES blood_requests(request_id),
    FOREIGN KEY (unit_id)    REFERENCES blood_units(unit_id)
);


-- =====================================================================
--  The data for the two lookup tables
-- =====================================================================

-- The 8 blood groups (population % is roughly the Indian average)
INSERT INTO blood_groups VALUES
    ('O+',  'O',  '+', 'Rh',       'anti-A, anti-B', 37.12),
    ('O-',  'O',  '-', 'none',     'anti-A, anti-B',  1.43),
    ('A+',  'A',  '+', 'A, Rh',    'anti-B',         22.88),
    ('A-',  'A',  '-', 'A',        'anti-B',          0.57),
    ('B+',  'B',  '+', 'B, Rh',    'anti-A',         32.26),
    ('B-',  'B',  '-', 'B',        'anti-A',          0.57),
    ('AB+', 'AB', '+', 'A, B, Rh', 'none',            4.83),
    ('AB-', 'AB', '-', 'A, B',     'none',            0.34);

-- The 4 components blood is split into
INSERT INTO components VALUES
    ('Whole Blood',  35, 450, 'Blood exactly as it was donated'),
    ('Red Cells',    42, 220, 'Carries oxygen - used for anaemia and surgery'),
    ('Plasma',      365, 200, 'The liquid part - used for burns and clotting'),
    ('Platelets',     5,  50, 'Helps blood clot - used for cancer patients');
