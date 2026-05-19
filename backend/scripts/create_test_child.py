from db import get_db
from vaccine_schedule import create_vaccine_schedule_for_child
from datetime import datetime, timedelta
import bcrypt

def main():
    # Connect to DB
    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Choose parent phone and child data
        parent_name = 'Test Parent'
        parent_email = f'testparent_{int(datetime.now().timestamp())}@example.com'
        parent_password = 'Password123'
        parent_role = 'parent'
        parent_phone = '918147529735'

        # Determine DOB so that a vaccine scheduled at 42 days will be due in 3 days
        today = datetime.now().date()
        target_due = today + timedelta(days=3)
        # vaccine at 42 days -> birth_date = target_due - 42 days
        birth_date = target_due - timedelta(days=42)
        dob_str = birth_date.strftime('%Y-%m-%d')

        # Insert parent into users table (handle optional columns)
        cursor.execute("SHOW COLUMNS FROM users")
        cols = cursor.fetchall()
        if cols and isinstance(cols[0], dict):
            columns = [c['Field'] for c in cols]
        else:
            columns = [c[0] for c in cols]

        # Hash password
        hashed = bcrypt.hashpw(parent_password.encode(), bcrypt.gensalt()).decode('utf-8')

        # Build insert depending on available columns
        user_fields = ['name', 'email', 'password', 'role']
        user_values = [parent_name, parent_email, hashed, parent_role]
        if 'phone' in columns:
            user_fields.append('phone')
            user_values.append(parent_phone)

        placeholders = ','.join(['%s'] * len(user_values))
        fields_str = ','.join(user_fields)
        sql = f"INSERT INTO users ({fields_str}) VALUES ({placeholders})"
        cursor.execute(sql, tuple(user_values))
        db.commit()
        parent_id = cursor.lastrowid
        print(f"Inserted parent id: {parent_id}")

        # Insert child
        child_name = 'Test Child'
        child_gender = 'male'

        cursor.execute("SHOW COLUMNS FROM children")
        child_cols = cursor.fetchall()
        if child_cols and isinstance(child_cols[0], dict):
            child_columns = [c['Field'] for c in child_cols]
        else:
            child_columns = [c[0] for c in child_cols]

        child_fields = ['name', 'dob', 'gender', 'parent_id']
        child_values = [child_name, dob_str, child_gender, parent_id]
        placeholders = ','.join(['%s'] * len(child_values))
        fields_str = ','.join(child_fields)
        sql = f"INSERT INTO children ({fields_str}) VALUES ({placeholders})"
        cursor.execute(sql, tuple(child_values))
        db.commit()
        child_id = cursor.lastrowid
        print(f"Inserted child id: {child_id} with dob {dob_str}")

        # Create vaccine schedule for child
        created = create_vaccine_schedule_for_child(child_id, dob_str)
        print(f"Vaccine schedule entries created: {created}")

    except Exception as e:
        print('Error creating test parent/child:', e)
    finally:
        cursor.close()
        db.close()

if __name__ == '__main__':
    main()
