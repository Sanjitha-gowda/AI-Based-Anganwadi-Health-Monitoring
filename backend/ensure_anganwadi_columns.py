from db import get_db

def ensure_columns():
    db = get_db()
    cursor = db.cursor()

    try:
        # Users table
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        if cursor.fetchone() is None:
            print("Adding anganwadi_number column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN anganwadi_number VARCHAR(128) NULL")
            db.commit()
            print("Added users.anganwadi_number")
        else:
            print("users.anganwadi_number already exists")

        # Children table
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        if cursor.fetchone() is None:
            print("Adding anganwadi_number column to children table...")
            cursor.execute("ALTER TABLE children ADD COLUMN anganwadi_number VARCHAR(128) NULL")
            db.commit()
            print("Added children.anganwadi_number")
        else:
            print("children.anganwadi_number already exists")

    except Exception as e:
        print("ERROR ensuring anganwadi columns:", e)
    finally:
        cursor.close()
        db.close()

if __name__ == '__main__':
    ensure_columns()
