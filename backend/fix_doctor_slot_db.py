#!/usr/bin/env python3
"""
fix_doctor_slot_db.py

Usage:
    python fix_doctor_slot_db.py /path/to/your_sqlite_db.db

What it does:
 - Makes a timestamped backup of the DB file (*.bak)
 - Recreates `doctor_slot` table with ON DELETE CASCADE on doctor_id
 - Copies rows from old table to new table
 - Drops old table, renames new to doctor_slot
 - Enables PRAGMA foreign_keys = ON
 - If any step fails, restores the backup and exits with error
"""

import sqlite3
import shutil
import sys
import os
import datetime
import traceback

def die(msg):
    print("ERROR:", msg)
    sys.exit(1)

def main(db_path):
    if not os.path.exists(db_path):
        die(f"DB file not found: {db_path}")

    # 1) Back up DB
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{db_path}.backup.{ts}"
    print(f"Backing up DB -> {backup_path}")
    shutil.copy2(db_path, backup_path)

    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Ensure connections are closed in app — don't run while app is running.
        print("Disabling foreign_keys for safe schema changes...")
        cur.execute("PRAGMA foreign_keys = OFF;")

        # Sanity check: does doctor_slot exist?
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='doctor_slot';")
        if not cur.fetchone():
            die("Table 'doctor_slot' does not exist in the DB. Aborting.")

        # If a temporary table exists from previous run, drop it
        cur.execute("DROP TABLE IF EXISTS doctor_slot_new;")
        conn.commit()

        print("Creating new table doctor_slot_new with ON DELETE CASCADE...")
        cur.execute("""
        CREATE TABLE doctor_slot_new (
            id INTEGER PRIMARY KEY,
            doctor_id INTEGER NOT NULL,
            date DATE NOT NULL,
            start_time TIME NOT NULL,
            end_time TIME NOT NULL,
            is_booked BOOLEAN DEFAULT 0,
            is_open BOOLEAN DEFAULT 1,
            appointment_id INTEGER NULL,
            FOREIGN KEY(doctor_id) REFERENCES doctor(id) ON DELETE CASCADE,
            FOREIGN KEY(appointment_id) REFERENCES appointment(id) ON DELETE SET NULL
        );
        """)
        conn.commit()

        # Copy data from old table into new table.
        # We copy only columns we expect — this preserves order and avoids issues.
        print("Copying data from doctor_slot -> doctor_slot_new ...")
        cur.execute("""
            INSERT INTO doctor_slot_new (id, doctor_id, date, start_time, end_time, is_booked, is_open, appointment_id)
            SELECT id, doctor_id, date, start_time, end_time, is_booked, is_open, appointment_id FROM doctor_slot;
        """)
        conn.commit()

        # Optional: verify row counts match
        cur.execute("SELECT COUNT(*) AS c FROM doctor_slot;")
        old_count = cur.fetchone()["c"]
        cur.execute("SELECT COUNT(*) AS c FROM doctor_slot_new;")
        new_count = cur.fetchone()["c"]
        print(f"Rows copied: {old_count} -> {new_count}")
        if old_count != new_count:
            raise RuntimeError(f"Row count mismatch after copy (old={old_count}, new={new_count})")

        # Drop old table and rename
        print("Dropping old table and renaming new -> doctor_slot ...")
        cur.execute("DROP TABLE doctor_slot;")
        cur.execute("ALTER TABLE doctor_slot_new RENAME TO doctor_slot;")
        conn.commit()

        # Re-enable foreign keys
        print("Enabling PRAGMA foreign_keys = ON ...")
        cur.execute("PRAGMA foreign_keys = ON;")  # ensures enforcement from now on

        # Final sanity: PRAGMA foreign_keys returns 1 when on
        cur.execute("PRAGMA foreign_keys;")
        fk_on = cur.fetchone()[0]
        print("PRAGMA foreign_keys:", fk_on)

        # Optional VACUUM to clean up transient space (safe)
        print("Running VACUUM to compact DB (optional) ...")
        cur.execute("VACUUM;")
        conn.commit()

        print("Success — doctor_slot has been recreated with ON DELETE CASCADE.")
        print("IMPORTANT: restart your Flask app now.")
        print("Backup kept at:", backup_path)

    except Exception as e:
        print("An error occurred during DB migration. Attempting to restore backup...")
        traceback.print_exc()
        try:
            if conn:
                conn.rollback()
                conn.close()
        except Exception:
            pass
        # restore backup
        shutil.copy2(backup_path, db_path)
        print("Backup restored. DB left unchanged. See stacktrace above.")
        die(str(e))
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python fix_doctor_slot_db.py /path/to/your.db")
        sys.exit(1)
    db_path = sys.argv[1]
    main(db_path)
