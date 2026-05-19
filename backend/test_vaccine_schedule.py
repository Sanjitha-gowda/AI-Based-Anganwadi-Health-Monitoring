"""
Test script to verify vaccine schedule creation
Run this: python test_vaccine_schedule.py
"""
from db import get_db
from vaccine_schedule import create_vaccine_schedule_for_child, get_vaccine_schedule
from datetime import datetime, timedelta

def test_vaccine_schedule():
    print("=" * 60)
    print("Testing Vaccine Schedule Functionality")
    print("=" * 60)
    
    # Step 1: Check if vaccinations table exists
    print("\n1. Checking if vaccinations table exists...")
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SHOW TABLES LIKE 'vaccinations'")
        table_exists = cursor.fetchone()
        
        if table_exists:
            print("✅ Vaccinations table exists")
            
            # Check table structure
            cursor.execute("DESCRIBE vaccinations")
            columns = cursor.fetchall()
            print("\n   Table structure:")
            for col in columns:
                print(f"     - {col['Field']}: {col['Type']}")
        else:
            print("❌ Vaccinations table does NOT exist!")
            print("   Please run: mysql -u root -p vaccination_db < backend/create_vaccinations_table.sql")
            cursor.close()
            db.close()
            return
        
        cursor.close()
        db.close()
    except Exception as e:
        print(f"❌ Error checking table: {e}")
        return
    
    # Step 2: Check if there are any children in the database
    print("\n2. Checking for children in database...")
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT id, name, dob FROM children ORDER BY id DESC LIMIT 5")
        children = cursor.fetchall()
        
        if children:
            print(f"✅ Found {len(children)} recent children:")
            for child in children:
                print(f"     - ID: {child['id']}, Name: {child['name']}, DOB: {child['dob']}")
        else:
            print("⚠️  No children found in database")
            print("   You need to add a child first through the web interface")
            cursor.close()
            db.close()
            return
        
        cursor.close()
        db.close()
    except Exception as e:
        print(f"❌ Error checking children: {e}")
        return
    
    # Step 3: Check vaccine schedules for existing children
    print("\n3. Checking vaccine schedules for existing children...")
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        
        # Check if status column exists
        cursor.execute("SHOW COLUMNS FROM vaccinations LIKE 'status'")
        has_status = cursor.fetchone()
        
        for child in children:
            child_id = child['id']
            
            if has_status:
                # Query with status column
                cursor.execute("""
                    SELECT COUNT(*) as count, 
                           SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
                           SUM(CASE WHEN status = 'overdue' THEN 1 ELSE 0 END) as overdue,
                           SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed
                    FROM vaccinations 
                    WHERE child_id = %s
                """, (child_id,))
                stats = cursor.fetchone()
                
                if stats['count'] > 0:
                    print(f"\n   Child ID {child_id} ({child['name']}):")
                    print(f"     - Total schedules: {stats['count']}")
                    print(f"     - Pending: {stats['pending']}")
                    print(f"     - Overdue: {stats['overdue']}")
                    print(f"     - Completed: {stats['completed']}")
                    
                    # Show first few vaccines
                    cursor.execute("""
                        SELECT vaccine_name, due_date, status 
                        FROM vaccinations 
                        WHERE child_id = %s 
                        ORDER BY due_date 
                        LIMIT 3
                    """, (child_id,))
                    vaccines = cursor.fetchall()
                    print("     - First 3 vaccines:")
                    for v in vaccines:
                        print(f"       • {v['vaccine_name']} - Due: {v['due_date']} ({v['status']})")
                else:
                    print(f"\n   ⚠️  Child ID {child_id} ({child['name']}) has no vaccine schedules")
            else:
                # Query without status column
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM vaccinations 
                    WHERE child_id = %s
                """, (child_id,))
                stats = cursor.fetchone()
                
                if stats['count'] > 0:
                    print(f"\n   Child ID {child_id} ({child['name']}):")
                    print(f"     - Total schedules: {stats['count']}")
                    print(f"     ⚠️  Note: 'status' column doesn't exist in table")
                    
                    # Show first few vaccines
                    cursor.execute("""
                        SELECT vaccine_name, due_date
                        FROM vaccinations 
                        WHERE child_id = %s 
                        ORDER BY due_date 
                        LIMIT 3
                    """, (child_id,))
                    vaccines = cursor.fetchall()
                    print("     - First 3 vaccines:")
                    for v in vaccines:
                        print(f"       • {v['vaccine_name']} - Due: {v['due_date']}")
                else:
                    print(f"\n   ⚠️  Child ID {child_id} ({child['name']}) has no vaccine schedules")
        
        cursor.close()
        db.close()
    except Exception as e:
        print(f"❌ Error checking schedules: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 4: Test creating a schedule for a sample child
    print("\n4. Testing schedule creation function...")
    try:
        # Use the first child from the list
        test_child = children[0]
        child_id = test_child['id']
        dob = test_child['dob']
        
        print(f"   Testing with Child ID {child_id} (DOB: {dob})...")
        
        # Check if schedules already exist
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as count FROM vaccinations WHERE child_id = %s", (child_id,))
        existing = cursor.fetchone()
        cursor.close()
        db.close()
        
        if existing['count'] > 0:
            print(f"   ℹ️  Child already has {existing['count']} vaccine schedules")
            print("   (Skipping creation to avoid duplicates)")
        else:
            print("   Creating vaccine schedule...")
            schedules_created = create_vaccine_schedule_for_child(child_id, dob)
            if schedules_created > 0:
                print(f"   ✅ Successfully created {schedules_created} vaccine schedules!")
            else:
                print("   ⚠️  No schedules were created (check for errors above)")
        
    except Exception as e:
        print(f"❌ Error testing schedule creation: {e}")
        import traceback
        traceback.print_exc()
    
    # Step 5: Show the standard vaccine schedule
    print("\n5. Standard Vaccine Schedule:")
    print("   " + "-" * 50)
    schedule = get_vaccine_schedule()
    for i, vaccine in enumerate(schedule, 1):
        age_weeks = vaccine['age_days'] / 7
        age_months = vaccine['age_days'] / 30
        if age_weeks < 1:
            age_str = "At birth"
        elif age_weeks < 4:
            age_str = f"{int(age_weeks)} weeks"
        elif age_months < 12:
            age_str = f"{int(age_months)} months"
        else:
            age_years = age_months / 12
            age_str = f"{int(age_years)} years"
        
        print(f"   {i}. {vaccine['name']} - {age_str} ({vaccine['age_days']} days)")
    
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)
    print("\nTo test with a new child:")
    print("1. Add a child through the web interface (add-child.html)")
    print("2. The vaccine schedule will be created automatically")
    print("3. Run this script again to verify the schedules were created")

if __name__ == "__main__":
    test_vaccine_schedule()

