"""Keep raw and merged contacts in SQLite so the result can be queried with SQL."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .match import Contact, Merged

SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_contacts (
    contact_id TEXT PRIMARY KEY,
    name TEXT, email TEXT, phone TEXT, company TEXT,
    source TEXT, created TEXT, consent TEXT
);
CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY,
    name TEXT, email TEXT, phone TEXT, company TEXT,
    consent TEXT, first_seen TEXT, matched_on TEXT
);
-- One row per raw record that fed a merged contact, so nothing is lost.
CREATE TABLE IF NOT EXISTS contact_sources (
    contact_id INTEGER REFERENCES contacts(id),
    raw_contact_id TEXT REFERENCES raw_contacts(contact_id),
    source TEXT
);
"""

FIELDS = ["contact_id", "name", "email", "phone", "company", "source", "created", "consent"]


def read_csv(path: str | Path) -> list[Contact]:
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if "contact_id" not in (reader.fieldnames or []):
            raise ValueError("CSV needs a contact_id column")
        return [Contact(**{f: (row.get(f) or "").strip() for f in FIELDS}) for row in reader]


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.executescript(SCHEMA)
    return connection


def save(connection: sqlite3.Connection, raw: list[Contact], merged: list[Merged]) -> None:
    """Replace the contents of the database with this run's contacts."""
    by_id = {c.contact_id: c for c in raw}
    with connection:
        for table in ("contact_sources", "contacts", "raw_contacts"):
            connection.execute(f"DELETE FROM {table}")
        connection.executemany(
            "INSERT INTO raw_contacts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [tuple(getattr(c, f) for f in FIELDS) for c in raw],
        )
        for record in merged:
            cursor = connection.execute(
                "INSERT INTO contacts (name, email, phone, company, consent, first_seen, matched_on) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (record.name, record.email, record.phone, record.company,
                 record.consent, record.first_seen, ",".join(record.matched_on)),
            )
            connection.executemany(
                "INSERT INTO contact_sources VALUES (?, ?, ?)",
                [(cursor.lastrowid, raw_id, by_id[raw_id].source) for raw_id in record.source_ids],
            )


def summary(connection: sqlite3.Connection) -> dict[str, object]:
    """Headline numbers, each from a plain SQL query."""
    one = lambda sql: connection.execute(sql).fetchone()[0]
    return {
        "raw": one("SELECT COUNT(*) FROM raw_contacts"),
        "unique": one("SELECT COUNT(*) FROM contacts"),
        "merged_groups": one("SELECT COUNT(*) FROM contacts WHERE matched_on != ''"),
        "contactable": one("SELECT COUNT(*) FROM contacts WHERE consent = 'yes' AND email != ''"),
        "suppressed": one("SELECT COUNT(*) FROM contacts WHERE consent = 'no'"),
        "by_source": dict(
            connection.execute(
                "SELECT source, COUNT(DISTINCT contact_id) FROM contact_sources "
                "GROUP BY source ORDER BY source"
            ).fetchall()
        ),
    }
