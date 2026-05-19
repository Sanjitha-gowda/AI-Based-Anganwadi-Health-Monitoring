"""
Ensure `created_at` and `updated_at` columns exist on important tables.
Run: python ensure_timestamp_columns.py

This will attempt to add `created_at` and `updated_at` to the following tables
if they are missing: `children`, `vaccinations`, `growth_records`.
"""

from db import get_db

COLUMNS = {
    'created_at': "DATETIME NULL",
    'updated_at': "DATETIME NULL"
}

TABLES_TO_CHECK = [
    'children',
    'vaccinations',
    'growth_records'
]


def ensure_columns_for_table(cursor, db, table_name):
    try:
        cursor.execute(f"DESCRIBE {table_name}")
        cols = cursor.fetchall()
        if not cols:
            print(f"Warning: DESCRIBE returned no columns for {table_name}. Is the table present?")
            return
        existing = {c['Field'] for c in cols} if isinstance(cols[0], dict) else {c[0] for c in cols}

        for name, typ in COLUMNS.items():
            if name not in existing:
                print(f"Adding missing column to {table_name}: {name} {typ}")
                try:
                    cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {name} {typ}")
                    db.commit()
                    print(f"Added {name} to {table_name}")
                except Exception as e:
                    print(f"Failed to add {name} to {table_name}: {e}")
                    db.rollback()
            else:
                print(f"Column already exists on {table_name}: {name}")

    except Exception as e:
        print(f"ERROR while checking table {table_name}: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    try:
        print("Connecting to database...")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        for tbl in TABLES_TO_CHECK:
            print("--- Checking table:", tbl)
            ensure_columns_for_table(cursor, db, tbl)

        cursor.close()
        db.close()
        print("Done")
    except Exception as e:
        print("ERROR:", e)
        import traceback
        traceback.print_exc()
