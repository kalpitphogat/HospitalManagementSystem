# add_appointment_reminder_columns.py
# Usage: python add_appointment_reminder_columns.py instance/users.db
# This script:
#  - creates a backup
#  - recreates the appointments table with two new boolean columns:
#      reminder_sent_morning (default 0), reminder_sent_30min (default 0)
#  - copies existing data
#  - replaces old table


#!/usr/bin/env python3
# add_appointment_reminder_columns.py
# Usage: python add_appointment_reminder_columns.py instance/users.db

import sqlite3
import sys
import os
import shutil
import datetime

def column_exists(conn, table, column):
    cur = conn.execute(f"PRAGMA table_info('{table}')")
    cols = [r[1] for r in cur.fetchall()]  # second field is column name
    return column in cols

def main(db_path):
    if not os.path.exists(db_path):
        print("DB not found:", db_path)
        sys.exit(1)

    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{db_path}.backup.{ts}"
    print("Backing up DB to", backup)
    shutil.copy2(db_path, backup)

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys = OFF;")

        table = "appointment"

        added = []
        if not column_exists(conn, table, "reminder_sent_morning"):
            print("Adding column reminder_sent_morning")
            cur.execute(f"ALTER TABLE {table} ADD COLUMN reminder_sent_morning INTEGER DEFAULT 0;")
            added.append("reminder_sent_morning")
        else:
            print("Column reminder_sent_morning already exists")

        if not column_exists(conn, table, "reminder_sent_30min"):
            print("Adding column reminder_sent_30min")
            cur.execute(f"ALTER TABLE {table} ADD COLUMN reminder_sent_30min INTEGER DEFAULT 0;")
            added.append("reminder_sent_30min")
        else:
            print("Column reminder_sent_30min already exists")

        conn.commit()
        cur.execute("PRAGMA foreign_keys = ON;")
        conn.commit()

        print("Done. Columns added:", added or "none")

    except Exception as e:
        print("Migration failed:", e)
        print("Restoring backup")
        conn.rollback()
        shutil.copy2(backup, db_path)
    finally:
        conn.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python add_appointment_reminder_columns.py instance/users.db")
        sys.exit(1)
    main(sys.argv[1])
