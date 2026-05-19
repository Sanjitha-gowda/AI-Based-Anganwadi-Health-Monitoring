"""
Quick script to test database connection and table structure
Run this to diagnose database issues: python test_db_connection.py
"""
from db import get_db

try:
    print("Testing database connection...")
    db = get_db()
    print("✅ Database connection successful!")
    
    cursor = db.cursor(dictionary=True)
    
    # Check if users table exists
    print("\nChecking users table...")
    cursor.execute("SHOW TABLES LIKE 'users'")
    if cursor.fetchone():
        print("✅ Users table exists")
        cursor.execute("SELECT COUNT(*) as count FROM users")
        count = cursor.fetchone()
        print(f"   Users in database: {count['count']}")
        
        # Check if there are any parent users
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE role = 'parent'")
        parent_count = cursor.fetchone()
        print(f"   Parent users: {parent_count['count']}")
    else:
        print("❌ Users table does NOT exist!")
    
    # Check if children table exists
    print("\nChecking children table...")
    cursor.execute("SHOW TABLES LIKE 'children'")
    if cursor.fetchone():
        print("✅ Children table exists")
        cursor.execute("DESCRIBE children")
        columns = cursor.fetchall()
        print("   Table structure:")
        for col in columns:
            print(f"     - {col['Field']}: {col['Type']}")
        
        cursor.execute("SELECT COUNT(*) as count FROM children")
        count = cursor.fetchone()
        print(f"   Children in database: {count['count']}")
    else:
        print("❌ Children table does NOT exist!")
        print("   Run: CREATE TABLE IF NOT EXISTS children (...)")
        print("   Or execute: backend/create_children_table.sql")
    
    # Check foreign key constraints
    print("\nChecking foreign key constraints...")
    cursor.execute("""
        SELECT 
            CONSTRAINT_NAME,
            TABLE_NAME,
            COLUMN_NAME,
            REFERENCED_TABLE_NAME,
            REFERENCED_COLUMN_NAME
        FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = 'vaccination_db'
        AND TABLE_NAME = 'children'
        AND REFERENCED_TABLE_NAME IS NOT NULL
    """)
    fks = cursor.fetchall()
    if fks:
        print("✅ Foreign key constraints found:")
        for fk in fks:
            print(f"     {fk['COLUMN_NAME']} -> {fk['REFERENCED_TABLE_NAME']}.{fk['REFERENCED_COLUMN_NAME']}")
    else:
        print("⚠️  No foreign key constraints found (this might be okay)")
    
    cursor.close()
    db.close()
    print("\n✅ All checks completed!")
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

