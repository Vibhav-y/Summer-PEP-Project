-- =====================================================================
--  BLOOD BANK & DONOR COMPATIBILITY SYSTEM
--  File 2 of 2 : the views and the triggers
-- =====================================================================
--  A VIEW is a saved SELECT. Once it is made you can use it like a
--  table:  SELECT * FROM v_available_units;
--
--  A TRIGGER is SQL that the database runs by itself when a row is
--  added. The triggers here are the safety rules of the project.
--
--  Three SQLite date functions are used a lot below:
--     date('now','localtime')        -> today's date
--     julianday(x)                   -> turns a date into a number,
--                                       so two dates can be subtracted
--     strftime('%Y-%m', x)           -> '2026-08'
-- =====================================================================


-- =====================================================================
--  THE VIEWS
-- =====================================================================

-- VIEW 1 --------------------------------------------------------------
-- Every bag that can still be used today, with the donor's name.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_available_units;
CREATE VIEW v_available_units AS
SELECT
    u.unit_id,
    u.unit_code,
    u.blood_group,
    u.component,
    u.volume_ml,
    u.collected_on,
    u.expires_on,
    CAST(julianday(u.expires_on) - julianday(date('now','localtime')) AS INTEGER)
        AS days_to_expiry,
    u.storage_location,
    d.full_name AS donor_name
FROM blood_units u
JOIN donations dn ON dn.donation_id = u.donation_id
JOIN donors    d  ON d.donor_id     = dn.donor_id
WHERE u.status = 'Available'
  AND u.expires_on >= date('now','localtime');


-- VIEW 2 --------------------------------------------------------------
-- How many bags of each blood group + component are on the shelf.
-- The CROSS JOIN makes all 8 x 4 = 32 combinations, then the LEFT JOIN
-- counts the bags, so combinations with zero bags still show up as 0.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_stock_summary;
CREATE VIEW v_stock_summary AS
SELECT
    g.blood_group,
    c.component,
    COUNT(u.unit_id) AS units_available
FROM blood_groups g
CROSS JOIN components c
LEFT JOIN blood_units u
       ON u.blood_group = g.blood_group
      AND u.component   = c.component
      AND u.status      = 'Available'
      AND u.expires_on >= date('now','localtime')
GROUP BY g.blood_group, c.component;


-- VIEW 3 --------------------------------------------------------------
-- Bags that will go out of date within the next 7 days.
-- Notice a view can be built on top of another view.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_expiring_soon;
CREATE VIEW v_expiring_soon AS
SELECT unit_id, unit_code, blood_group, component,
       expires_on, days_to_expiry, storage_location
FROM v_available_units
WHERE days_to_expiry <= 7;


-- VIEW 4 --------------------------------------------------------------
-- Every donor, plus three things worked out by SQL:
--     age              - from the date of birth
--     days_since_last  - how long since they last gave blood
--     eligible_now     - 1 if they are allowed to donate today
--
-- A donor may donate if they are active, weigh 45 kg or more, are
-- between 18 and 65, and last donated at least 90 days ago.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_donor_status;
CREATE VIEW v_donor_status AS
SELECT
    d.*,

    CAST((julianday(date('now','localtime')) - julianday(d.date_of_birth)) / 365.25
         AS INTEGER) AS age,

    CASE
        WHEN d.last_donation_date IS NULL THEN 9999      -- never donated
        ELSE CAST(julianday(date('now','localtime'))
                  - julianday(d.last_donation_date) AS INTEGER)
    END AS days_since_last,

    CASE
        WHEN d.is_active = 1
         AND d.weight_kg >= 45
         AND CAST((julianday(date('now','localtime')) - julianday(d.date_of_birth))
                  / 365.25 AS INTEGER) BETWEEN 18 AND 65
         AND (d.last_donation_date IS NULL
              OR julianday(date('now','localtime'))
                 - julianday(d.last_donation_date) >= 90)
        THEN 1
        ELSE 0
    END AS eligible_now

FROM donors d;


-- VIEW 5 --------------------------------------------------------------
-- Only the donors who could give blood today.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_eligible_donors;
CREATE VIEW v_eligible_donors AS
SELECT donor_id, full_name, blood_group, gender, age, city, phone,
       last_donation_date, total_donations, days_since_last
FROM v_donor_status
WHERE eligible_now = 1;


-- VIEW 6 --------------------------------------------------------------
-- The requests still waiting, most urgent first.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_request_queue;
CREATE VIEW v_request_queue AS
SELECT
    r.request_id,
    p.patient_id,
    p.full_name AS patient_name,
    p.blood_group,
    p.ward,
    r.component,
    r.units_required,
    (SELECT COUNT(*) FROM issued_units i WHERE i.request_id = r.request_id)
        AS units_issued,
    r.units_required
        - (SELECT COUNT(*) FROM issued_units i WHERE i.request_id = r.request_id)
        AS units_pending,
    r.urgency,
    r.requested_on,
    r.required_by,
    r.requesting_doctor,
    r.status,
    CAST((julianday('now','localtime') - julianday(r.requested_on)) * 24 AS INTEGER)
        AS hours_waiting
FROM blood_requests r
JOIN patients p ON p.patient_id = r.patient_id
WHERE r.status IN ('Pending', 'Partly Done')
ORDER BY
    CASE r.urgency
        WHEN 'Emergency' THEN 1
        WHEN 'Urgent'    THEN 2
        ELSE 3
    END,
    r.requested_on;


-- VIEW 7 --------------------------------------------------------------
-- Donors ranked by how many times they have donated.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_donor_leaderboard;
CREATE VIEW v_donor_leaderboard AS
SELECT
    d.donor_id,
    d.full_name,
    d.blood_group,
    d.city,
    COUNT(dn.donation_id) AS donations,
    SUM(dn.volume_ml)     AS total_ml,
    MAX(dn.donation_date) AS last_donation
FROM donors d
JOIN donations dn ON dn.donor_id = d.donor_id
GROUP BY d.donor_id
ORDER BY donations DESC;


-- VIEW 8 --------------------------------------------------------------
-- How many bags of each group we HAVE.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_stock_by_group;
CREATE VIEW v_stock_by_group AS
SELECT g.blood_group,
       COUNT(u.unit_id) AS units_available
FROM blood_groups g
LEFT JOIN blood_units u
       ON u.blood_group = g.blood_group
      AND u.status      = 'Available'
      AND u.expires_on >= date('now','localtime')
GROUP BY g.blood_group;


-- VIEW 9 --------------------------------------------------------------
-- How many bags of each group were ASKED FOR in the last 90 days.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_demand_by_group;
CREATE VIEW v_demand_by_group AS
SELECT g.blood_group,
       COALESCE(SUM(r.units_required), 0) AS units_demanded
FROM blood_groups g
LEFT JOIN patients p       ON p.blood_group = g.blood_group
LEFT JOIN blood_requests r ON r.patient_id  = p.patient_id
                          AND r.requested_on >= date('now','localtime','-90 day')
GROUP BY g.blood_group;


-- VIEW 10 -------------------------------------------------------------
-- Supply next to demand. Built by joining views 8 and 9 together,
-- which is much easier to read than writing it all in one query.
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS v_supply_vs_demand;
CREATE VIEW v_supply_vs_demand AS
SELECT s.blood_group,
       s.units_available,
       d.units_demanded
FROM v_stock_by_group s
JOIN v_demand_by_group d ON d.blood_group = s.blood_group;


-- =====================================================================
--  THE TRIGGERS  -  the safety rules, enforced by the database
-- =====================================================================

-- TRIGGER 1 -----------------------------------------------------------
-- After a donation is saved, update that donor's record.
-- This is why the donor's total is never wrong.
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_donation_added;
CREATE TRIGGER trg_donation_added
AFTER INSERT ON donations
BEGIN
    UPDATE donors
    SET total_donations    = total_donations + 1,
        last_donation_date = NEW.donation_date
    WHERE donor_id = NEW.donor_id;
END;


-- TRIGGER 2 -----------------------------------------------------------
-- Before a bag is handed over, check it is still on the shelf and
-- has not gone out of date. RAISE(ABORT, ...) cancels the INSERT and
-- sends the message back to the program.
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_check_unit_before_issue;
CREATE TRIGGER trg_check_unit_before_issue
BEFORE INSERT ON issued_units
BEGIN
    SELECT CASE
        WHEN (SELECT status FROM blood_units WHERE unit_id = NEW.unit_id) <> 'Available'
        THEN RAISE(ABORT, 'This unit is not available for issue.')
    END;

    SELECT CASE
        WHEN (SELECT expires_on FROM blood_units WHERE unit_id = NEW.unit_id)
             < date('now','localtime')
        THEN RAISE(ABORT, 'This unit has already expired.')
    END;
END;


-- TRIGGER 3 -----------------------------------------------------------
-- THE MOST IMPORTANT ONE.
-- Before a bag is handed over, look up the patient's blood group and
-- check the (patient, donor, component) row exists in `compatibility`.
-- If it does not, the transfusion is unsafe and the INSERT is cancelled.
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_check_compatibility_before_issue;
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


-- TRIGGER 4 -----------------------------------------------------------
-- After a bag is handed over, mark the bag as Issued and update the
-- request: Fulfilled if enough bags have now been given, otherwise
-- Partly Done.
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_after_unit_issued;
CREATE TRIGGER trg_after_unit_issued
AFTER INSERT ON issued_units
BEGIN
    UPDATE blood_units
    SET status = 'Issued'
    WHERE unit_id = NEW.unit_id;

    UPDATE blood_requests
    SET status = CASE
                     WHEN (SELECT COUNT(*) FROM issued_units
                           WHERE request_id = NEW.request_id) >= units_required
                     THEN 'Fulfilled'
                     ELSE 'Partly Done'
                 END
    WHERE request_id = NEW.request_id;
END;
