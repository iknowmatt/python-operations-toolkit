"""Import service events atomically, rejecting conflicting replayed IDs."""

import csv
import sqlite3
import sys
from contextlib import closing


def ingest(database, stream):
    rows = csv.DictReader(stream, strict=True)
    if rows.fieldnames != ["event_id", "service", "state"]:
        raise ValueError("Expected event_id,service,state")
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY NOT NULL, service TEXT NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('up', 'down')))""")
        for row in rows:
            if None in row:
                raise ValueError(f"Extra columns at line {rows.line_num}")
            missing = [field for field, value in row.items() if not value or not value.strip()]
            if missing:
                raise ValueError(f"Missing {', '.join(missing)} at line {rows.line_num}")
            key, service, state = (v.strip() for v in row.values())
            saved = db.execute("SELECT service,state FROM events WHERE event_id=?", (key,)).fetchone()
            if saved is None:
                db.execute("INSERT INTO events VALUES (?,?,?)", (key, service, state))
            elif saved != (service, state):
                raise ValueError(f"Conflicting event at line {rows.line_num}")
        inserted = db.total_changes
    return inserted


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python importer.py DATABASE < events.csv")
    try:
        print(f"Inserted {ingest(sys.argv[1], sys.stdin)} events")
    except (ValueError, csv.Error, sqlite3.Error) as exc:
        sys.exit(f"Import failed: {exc}")
