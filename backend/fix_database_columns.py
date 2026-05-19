"""
Script to fix and add all health-related columns to the children table
Run this: python fix_database_columns.py
"""
from db import get_db

# Define all health columns that should exist
HEALTH_COLUMNS = {
    'weight': 'DECIMAL(5,2)',
    'height': 'DECIMAL(5,2)',
    'head_circumference': 'DECIMAL(5,2)',
    'growth_status': 'VARCHAR(50)',
    'health_notes': 'TEXT'
}

try:
    print("Connecting to database...")
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    # First, check the current structure
    print("\nChecking current table structure...")
    cursor.execute("DESCRIBE children")
    columns = cursor.fetchall()
    
    # Get existing column names
    existing_columns = {col['Field'] for col in columns}
    print("\nCurrent columns:")
    for col in columns:
        print(f"  - {col['Field']}: {col['Type']}")
    
    # Check for weight column typo first
    if 'weigth' in existing_columns and 'weight' not in existing_columns:
        print("\n⚠️  Found typo: 'weigth' column exists. Fixing...")
        try:
            cursor.execute("ALTER TABLE children CHANGE COLUMN weigth weight DECIMAL(5,2)")
            db.commit()
            print("✅ Successfully renamed 'weigth' to 'weight'")
            existing_columns.remove('weigth')
            existing_columns.add('weight')
        except Exception as e:
            print(f"❌ Error fixing column: {e}")
            db.rollback()
    
    # Add missing health columns
    print("\nChecking for missing health columns...")
    for column_name, column_type in HEALTH_COLUMNS.items():
        if column_name not in existing_columns:
            print(f"\n⚠️  Column '{column_name}' is missing. Adding...")
            try:
                cursor.execute(f"ALTER TABLE children ADD COLUMN {column_name} {column_type}")
                db.commit()
                print(f"✅ Successfully added '{column_name}' column")
                existing_columns.add(column_name)
            except Exception as e:
                print(f"❌ Error adding column '{column_name}': {e}")
                db.rollback()
        else:
            print(f"✅ Column '{column_name}' already exists")
    
    # Verify the fix
    print("\nVerifying table structure after fix...")
    cursor.execute("DESCRIBE children")
    columns = cursor.fetchall()
    print("\nFinal columns:")
    health_columns_found = []
    for col in columns:
        col_name = col['Field']
        print(f"  - {col_name}: {col['Type']}")
        if col_name in HEALTH_COLUMNS:
            health_columns_found.append(col_name)
    
    print(f"\n✅ Health columns found: {health_columns_found}")
    print(f"✅ Expected health columns: {list(HEALTH_COLUMNS.keys())}")
    
    if set(health_columns_found) == set(HEALTH_COLUMNS.keys()):
        print("\n✅ All health columns are present!")
    else:
        missing = set(HEALTH_COLUMNS.keys()) - set(health_columns_found)
        print(f"\n⚠️  Missing columns: {missing}")
    
    cursor.close()
    db.close()
    print("\n✅ Database check completed!")
    
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

