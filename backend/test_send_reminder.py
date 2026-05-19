"""
Test script: insert a vaccination due in 3 days, run the reminder (dry-run), then cleanup.

Usage: python test_send_reminder.py
"""
from db import get_db
from notifications import check_and_send_vaccine_reminders
from datetime import datetime, timedelta
import traceback


def get_columns(cursor, table_name):
    cursor.execute(f"SHOW COLUMNS FROM {table_name}")
    cols = cursor.fetchall()
    if not cols:
        return []
    # handle dict or tuple rows
    if isinstance(cols[0], dict):
        return [c['Field'] for c in cols]
    return [c[0] for c in cols]


def main():
    db = None
    cursor = None
    temp_parent_id = None
    temp_child_id = None
    inserted_vaccination_id = None

    try:
        print("Connecting to database...")
        db = get_db()
        cursor = db.cursor()

        # Find an existing child
        cursor.execute("SELECT id, parent_id FROM children LIMIT 1")
        child = cursor.fetchone()

        if child:
            # handle dict or tuple
            if isinstance(child, dict):
                child_id = child['id']
                parent_id = child.get('parent_id')
            else:
                child_id = child[0]
                parent_id = child[1]
            print(f"Found existing child id={child_id}")
        else:
            print("No child found. Attempting to create a temporary parent+child...")
            # Find a parent user
            cursor.execute("SELECT id FROM users WHERE role = 'parent' LIMIT 1")
            parent = cursor.fetchone()
            if parent:
                parent_id = parent[0] if not isinstance(parent, dict) else parent['id']
            else:
                # Create a temporary parent
                name = 'Test Parent'
                email = f"test_parent_{int(datetime.now().timestamp())}@example.local"
                role = 'parent'
                try:
                    cursor.execute("INSERT INTO users (name, email, role) VALUES (%s, %s, %s)", (name, email, role))
                    db.commit()
                    parent_id = cursor.lastrowid
                    temp_parent_id = parent_id
                    print(f"Created temporary parent id={parent_id}")
                except Exception as e:
                    print("Failed to create temporary parent:", e)
                    traceback.print_exc()
                    return

            # Create a temporary child linked to parent_id
            try:
                child_name = 'Test Child'
                dob = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
                cursor.execute("INSERT INTO children (name, dob, gender, parent_id) VALUES (%s, %s, %s, %s)", (child_name, dob, 'male', parent_id))
                db.commit()
                child_id = cursor.lastrowid
                temp_child_id = child_id
                print(f"Created temporary child id={child_id}")
            except Exception as e:
                print("Failed to create temporary child:", e)
                traceback.print_exc()
                return

        # Prepare vaccination insertion
        target_due = (datetime.now().date() + timedelta(days=3))
        due_str = target_due.strftime('%Y-%m-%d')
        vaccine_name = 'TEST_REMINDER_VACCINE'

        # Detect vaccinations table columns
        cols = get_columns(cursor, 'vaccinations')
        placeholders = []
        fields = []
        values = []

        # Build insert based on available columns
        if 'child_id' in cols:
            fields.append('child_id'); values.append(child_id)
        if 'vaccine_name' in cols:
            fields.append('vaccine_name'); values.append(vaccine_name)
        if 'due_date' in cols:
            fields.append('due_date'); values.append(due_str)
        if 'status' in cols:
            fields.append('status'); values.append('pending')

        if not fields:
            print("No compatible columns found in vaccinations table. Cannot insert test vaccination.")
            return

        placeholders = ','.join(['%s'] * len(fields))
        fields_str = ','.join(fields)
        sql = f"INSERT INTO vaccinations ({fields_str}) VALUES ({placeholders})"
        try:
            cursor.execute(sql, tuple(values))
            db.commit()
            inserted_vaccination_id = cursor.lastrowid
            print(f"Inserted test vaccination id={inserted_vaccination_id} for child_id={child_id}, due={due_str}")
        except Exception as e:
            print("Failed to insert test vaccination:", e)
            traceback.print_exc()
            return

        # Run the reminders in dry-run mode
        print("Running check_and_send_vaccine_reminders(dry_run=True)...")
        count = check_and_send_vaccine_reminders(dry_run=True)
        print(f"check_and_send_vaccine_reminders returned: {count}")

    except Exception as e:
        print("Error in test script:", e)
        traceback.print_exc()
    finally:
        # Cleanup inserted vaccination
        try:
            if 'cursor' in locals() and cursor and inserted_vaccination_id:
                cursor.execute("DELETE FROM vaccinations WHERE id = %s", (inserted_vaccination_id,))
                db.commit()
                print(f"Cleaned up test vaccination id={inserted_vaccination_id}")
        except Exception as e:
            print("Failed to clean up vaccination:", e)
            traceback.print_exc()

        # Cleanup temp child and parent if we created them
        try:
            if temp_child_id:
                cursor.execute("DELETE FROM children WHERE id = %s", (temp_child_id,))
                db.commit()
                print(f"Cleaned up temporary child id={temp_child_id}")
        except Exception as e:
            print("Failed to clean up temp child:", e)
            traceback.print_exc()

        try:
            if temp_parent_id:
                cursor.execute("DELETE FROM users WHERE id = %s", (temp_parent_id,))
                db.commit()
                print(f"Cleaned up temporary parent id={temp_parent_id}")
        except Exception as e:
            print("Failed to clean up temp parent:", e)
            traceback.print_exc()

        if cursor:
            cursor.close()
        if db:
            db.close()


if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""
Test helper: insert a test vaccination due in 3 days, run reminder (dry-run), then clean up.
"""
from datetime import datetime, timedelta
from db import get_db
from notifications import check_and_send_vaccine_reminders
import traceback


def main():
    db = None
    cursor = None
    inserted_id = None
    child_id = None
    vaccine_name = "TEST-VACCINE-REMINDER"

    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)

        # Pick an existing child
        cursor.execute("SELECT id, parent_id, name FROM children LIMIT 1")
        child = cursor.fetchone()
        if not child:
            print("No child found in 'children' table. Please add a child first.")
            return 2

        child_id = child['id']
        due_date = (datetime.now().date() + timedelta(days=3))

        # Insert a test vaccination
        cursor.execute(
            """
            INSERT INTO vaccinations (child_id, vaccine_name, due_date, status)
            VALUES (%s, %s, %s, 'pending')
            """,
            (child_id, vaccine_name, due_date)
        )
        db.commit()
        try:
            inserted_id = cursor.lastrowid
        except Exception:
            inserted_id = None

        print(f"Inserted test vaccination id={inserted_id} for child_id={child_id}, due_date={due_date}")

    except Exception as e:
        print("Error inserting test vaccination:")
        traceback.print_exc()
        return 1
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

    # Run the reminder in dry-run mode
    try:
        print("Running check_and_send_vaccine_reminders(dry_run=True)...")
        count = check_and_send_vaccine_reminders(dry_run=True)
        print(f"Reminders function returned: {count}")
    except Exception:
        print("Error running reminders:")
        traceback.print_exc()

    # Cleanup inserted test rows
    try:
        db = get_db()
        cursor = db.cursor()
        if inserted_id:
            cursor.execute("DELETE FROM vaccinations WHERE id = %s", (inserted_id,))
            db.commit()
            print(f"Deleted test vaccination id={inserted_id}")
        else:
            # If lastrowid unavailable, try to delete by child and vaccine_name and due_date
            cursor.execute(
                "DELETE FROM vaccinations WHERE child_id = %s AND vaccine_name = %s AND due_date = %s",
                (child_id, vaccine_name, (datetime.now().date() + timedelta(days=3)))
            )
            db.commit()
            print("Deleted test vaccination(s) by child/vaccine_name/due_date")

        # Remove any vaccine_notifications records created by the run
        cursor.execute("SHOW TABLES LIKE 'vaccine_notifications'")
        if cursor.fetchone():
            today = datetime.now().date()
            cursor.execute(
                "DELETE FROM vaccine_notifications WHERE child_id = %s AND vaccine_name = %s AND notification_date = %s",
                (child_id, vaccine_name, today)
            )
            db.commit()
            print("Deleted corresponding vaccine_notifications entries (if any).")

    except Exception:
        print("Cleanup error:")
        traceback.print_exc()
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
