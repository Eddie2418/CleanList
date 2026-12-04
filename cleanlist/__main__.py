"""Command line entry point: python -m cleanlist contacts.csv --db contacts.db"""

from __future__ import annotations

import argparse
import csv
import sys

from .match import dedupe
from .store import connect, read_csv, save, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cleanlist", description=__doc__)
    parser.add_argument("csv_path", help="contacts export with a contact_id column")
    parser.add_argument("--db", default=":memory:", help="SQLite file to write to")
    parser.add_argument("--out", help="write the clean contacts to this CSV")
    args = parser.parse_args(argv)

    raw = read_csv(args.csv_path)
    merged = dedupe(raw)
    connection = connect(args.db)
    save(connection, raw, merged)
    stats = summary(connection)

    removed = stats["raw"] - stats["unique"]
    print(f"{stats['raw']} records in, {stats['unique']} unique contacts out ({removed} duplicates merged).")
    print(f"Can be emailed: {stats['contactable']}. Suppressed because someone said no: {stats['suppressed']}.")
    print("Unique contacts by source: " + ", ".join(f"{k} {v}" for k, v in stats["by_source"].items()))
    for record in merged:
        if len(record.source_ids) > 1:
            print(f"  merged {' + '.join(record.source_ids)} on {', '.join(record.matched_on)} -> {record.name}")

    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["name", "email", "phone", "company", "consent", "first_seen", "sources", "source_ids"])
            for r in merged:
                writer.writerow([r.name, r.email, r.phone, r.company, r.consent, r.first_seen,
                                 "|".join(r.sources), "|".join(r.source_ids)])
        print(f"Wrote {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
