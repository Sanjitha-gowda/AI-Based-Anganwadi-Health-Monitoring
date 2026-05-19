"""
Quick verification script to check if everything is set up correctly
Run this: python verify_setup.py
"""
from db import get_db

print("=" * 60)
print("Verifying Vaccinations Table Setup")
print("=" * 60)

try:
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    # Check table structure
    print("\n1. Checking vaccinations table structure...")
    cursor.execute("DESCRIBE vaccinations")
    columns = cursor.fetchall()
    
    required_columns = ['id', 'child_id', 'vaccine_name', 'due_date', 'status']
    existing_columns = [col['Field'] for col in columns]
    
    print(f"\n   Current columns: {', '.join(existing_columns)}")
    
    missing = [col for col in required_columns if col not in existing_columns]
    if missing:
        print(f"   ❌ Missing columns: {', '.join(missing)}")
        print("   Please run: mysql -u root -p vaccination_db < backend/add_missing_columns.sql")
    else:
        print("   ✅ All required columns exist!")
    
    # Check if there are any children
    print("\n2. Checking for children in database...")
    cursor.execute("SELECT COUNT(*) as count FROM children")
    child_count = cursor.fetchone()['count']
    print(f"   Found {child_count} children in database")
    
    if child_count > 0:
        # Check if any have vaccine schedules
        cursor.execute("SELECT COUNT(*) as count FROM vaccinations")
        schedule_count = cursor.fetchone()['count']
        print(f"   Found {schedule_count} vaccine schedule entries")
        
        if schedule_count == 0:
            print("\n   ⚠️  No vaccine schedules found yet.")
            print("   Next step: Add a child through the web interface to test automatic schedule creation")
        else:
            print("\n   ✅ Vaccine schedules exist!")
            # Show a sample
            cursor.execute("""
                SELECT v.*, c.name as child_name, c.dob
                FROM vaccinations v
                JOIN children c ON v.child_id = c.id
                ORDER BY v.id DESC
                LIMIT 3
            """)
            samples = cursor.fetchall()
            print("\n   Sample schedules:")
            for s in samples:
                print(f"     - {s['child_name']}: {s['vaccine_name']} (Due: {s.get('due_date', 'N/A')}, Status: {s.get('status', 'N/A')})")
    
    cursor.close()
    db.close()
    
    print("\n" + "=" * 60)
    print("Verification Complete!")
    print("=" * 60)
    
    if not missing and child_count == 0:
        print("\n✅ Everything is set up correctly!")
        print("\nNext steps:")
        print("1. Start your backend server: python app.py")
        print("2. Open the web application and log in")
        print("3. Add a child through the 'Add Child' page")
        print("4. The vaccine schedule will be created automatically!")
    elif not missing:
        print("\n✅ Setup looks good!")
        print("\nTo test:")
        print("1. Add a new child through the web interface")
        print("2. Check the backend console for: 'Created X vaccine schedules'")
        print("3. Run this script again to verify schedules were created")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

