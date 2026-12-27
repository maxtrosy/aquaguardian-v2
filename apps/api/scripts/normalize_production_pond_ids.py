"""
Normalize legacy production pond IDs.

Dry run:
    python apps/api/scripts/normalize_production_pond_ids.py --dry-run

Apply:
    python apps/api/scripts/normalize_production_pond_ids.py --apply

The script intentionally reads DATABASE_URL directly from the environment and
does not import app settings. This keeps it usable as a production maintenance
tool even when unrelated app startup guards are enabled.
"""

import argparse
import os
import sys
from typing import Dict, Iterable, List, Tuple

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection


ID_MAP: Dict[str, str] = {
    "finca-pond-001": "pond-004",
    "finca-pond-002": "pond-005",
    "tech-pond-001": "pond-006",
}

PONDS_TABLE = "ponds"


def quote_identifier(name: str) -> str:
    return '"{0}"'.format(name.replace('"', '""'))


def get_pond_id_tables(conn: Connection) -> List[str]:
    rows = conn.execute(
        text(
            """
            SELECT table_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND column_name = 'pond_id'
            ORDER BY
              CASE WHEN table_name = 'ponds' THEN 0 ELSE 1 END,
              table_name
            """
        )
    ).fetchall()
    return [row.table_name for row in rows]


def count_ponds(conn: Connection, pond_id: str) -> int:
    return conn.execute(
        text("SELECT COUNT(*) FROM ponds WHERE pond_id = :pond_id"),
        {"pond_id": pond_id},
    ).scalar_one()


def count_references(conn: Connection, table_name: str, pond_id: str) -> int:
    sql = "SELECT COUNT(*) FROM {0} WHERE pond_id = :pond_id".format(quote_identifier(table_name))
    return conn.execute(text(sql), {"pond_id": pond_id}).scalar_one()


def print_existing_ids(conn: Connection, pond_tables: Iterable[str]) -> None:
    tracked_ids = sorted(set(ID_MAP.keys()) | set(ID_MAP.values()))
    print("Tracked pond_id presence before normalization:")
    for table_name in pond_tables:
        counts = {
            pond_id: count_references(conn, table_name, pond_id)
            for pond_id in tracked_ids
        }
        non_zero = {pond_id: count for pond_id, count in counts.items() if count}
        print("  {0}: {1}".format(table_name, non_zero or "no tracked IDs"))


def validate_plan(conn: Connection, pond_tables: Iterable[str]) -> None:
    conflicts: List[str] = []
    missing_parent_with_refs: List[str] = []

    child_tables = [table_name for table_name in pond_tables if table_name != PONDS_TABLE]
    for old_id, new_id in ID_MAP.items():
        old_exists = count_ponds(conn, old_id) > 0
        new_exists = count_ponds(conn, new_id) > 0

        if old_exists and new_exists:
            conflicts.append("{0} -> {1}: both source and target exist in ponds".format(old_id, new_id))
            continue

        if not old_exists and not new_exists:
            refs = sum(count_references(conn, table_name, old_id) for table_name in child_tables)
            if refs:
                missing_parent_with_refs.append(
                    "{0} -> {1}: source pond missing, target pond missing, but {2} old references exist".format(
                        old_id,
                        new_id,
                        refs,
                    )
                )

    if conflicts or missing_parent_with_refs:
        print("Cannot normalize pond IDs safely:")
        for item in conflicts + missing_parent_with_refs:
            print("  - {0}".format(item))
        raise RuntimeError("Unsafe pond ID normalization plan")


def insert_target_pond(conn: Connection, old_id: str, new_id: str) -> int:
    result = conn.execute(
        text(
            """
            INSERT INTO ponds (
                pond_id,
                user_id,
                name,
                location,
                status,
                last_update,
                created_at,
                updated_at
            )
            SELECT
                :new_id,
                user_id,
                name,
                location,
                status,
                last_update,
                created_at,
                updated_at
            FROM ponds
            WHERE pond_id = :old_id
            """
        ),
        {"old_id": old_id, "new_id": new_id},
    )
    return result.rowcount or 0


def update_references(conn: Connection, table_name: str, old_id: str, new_id: str) -> int:
    sql = "UPDATE {0} SET pond_id = :new_id WHERE pond_id = :old_id".format(quote_identifier(table_name))
    result = conn.execute(text(sql), {"old_id": old_id, "new_id": new_id})
    return result.rowcount or 0


def delete_source_pond(conn: Connection, old_id: str) -> int:
    result = conn.execute(
        text("DELETE FROM ponds WHERE pond_id = :old_id"),
        {"old_id": old_id},
    )
    return result.rowcount or 0


def describe_actions(conn: Connection, pond_tables: Iterable[str]) -> List[str]:
    actions: List[str] = []
    child_tables = [table_name for table_name in pond_tables if table_name != PONDS_TABLE]
    for old_id, new_id in ID_MAP.items():
        old_exists = count_ponds(conn, old_id) > 0
        new_exists = count_ponds(conn, new_id) > 0
        if old_exists and not new_exists:
            actions.append("insert ponds copy {0} -> {1}".format(old_id, new_id))
        elif not old_exists and new_exists:
            actions.append("target {0} already exists; only lingering references will be checked".format(new_id))
        elif not old_exists and not new_exists:
            actions.append("skip {0} -> {1}; neither source nor target exists".format(old_id, new_id))

        for table_name in child_tables:
            count = count_references(conn, table_name, old_id)
            if count:
                actions.append("update {0}: {1} rows {2} -> {3}".format(table_name, count, old_id, new_id))
        if old_exists:
            actions.append("delete source pond {0}".format(old_id))
    return actions


def normalize(conn: Connection, dry_run: bool) -> None:
    pond_tables = get_pond_id_tables(conn)
    if PONDS_TABLE not in pond_tables:
        raise RuntimeError("Table 'ponds' with column pond_id was not found")

    print("Tables with pond_id: {0}".format(", ".join(pond_tables)))
    print_existing_ids(conn, pond_tables)
    validate_plan(conn, pond_tables)

    actions = describe_actions(conn, pond_tables)
    print("\nPlanned actions:")
    for action in actions:
        print("  - {0}".format(action))

    if dry_run:
        print("\nDry run only. No changes were committed.")
        return

    child_tables = [table_name for table_name in pond_tables if table_name != PONDS_TABLE]
    print("\nApplying normalization...")
    for old_id, new_id in ID_MAP.items():
        old_exists = count_ponds(conn, old_id) > 0
        new_exists = count_ponds(conn, new_id) > 0

        if old_exists and not new_exists:
            inserted = insert_target_pond(conn, old_id, new_id)
            print("  ponds: inserted {0} target row for {1}".format(inserted, new_id))

        for table_name in child_tables:
            updated = update_references(conn, table_name, old_id, new_id)
            if updated:
                print("  {0}: updated {1} rows {2} -> {3}".format(table_name, updated, old_id, new_id))

        if old_exists:
            deleted = delete_source_pond(conn, old_id)
            print("  ponds: deleted {0} source row for {1}".format(deleted, old_id))

    print("\nNormalization complete.")
    print_existing_ids(conn, pond_tables)


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize legacy AquaGuardian pond IDs in PostgreSQL.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Show changes without committing them.")
    mode.add_argument("--apply", action="store_true", help="Apply changes and commit if all steps succeed.")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        print("ERROR: DATABASE_URL is required.", file=sys.stderr)
        return 1

    # Desde SQLAlchemy 2.1, "postgresql://" a secas busca psycopg 3, que aqui no se instala.
    if database_url.startswith(("postgres://", "postgresql://")):
        database_url = "postgresql+psycopg2://" + database_url.split("://", 1)[1]
    engine = create_engine(database_url, pool_pre_ping=True)
    if args.dry_run:
        with engine.connect() as conn:
            trans = conn.begin()
            try:
                normalize(conn, dry_run=True)
            finally:
                trans.rollback()
        return 0

    try:
        with engine.begin() as conn:
            normalize(conn, dry_run=False)
    except Exception as exc:
        print("ERROR: normalization failed and was rolled back: {0}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
