"""
Quick script to check if vaccine schedules exist for children
Run this: python check_schedules.py
"""
from db import get_db

try:
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    print("=" * 60)
    print("Checking Vaccine Schedules")
    print("=" * 60)
    
    # Get all children
    cursor.execute("SELECT id, name, dob FROM children ORDER BY id DESC")
    children = cursor.fetchall()
    
    if not children:
        print("\n❌ No children found in database")
        print("   Add a child first through the web interface")
    else:
        print(f"\n✅ Found {len(children)} children:")
        
        for child in children:
            child_id = child['id']
            print(f"\n📋 Child: {child['name']} (ID: {child_id}, DOB: {child['dob']})")
            
            # Check schedules
            cursor.execute("""
                SELECT COUNT(*) as count 
                FROM vaccinations 
                WHERE child_id = %s
            """, (child_id,))
            count = cursor.fetchone()['count']
            
            if count > 0:
                print(f"   ✅ Has {count} vaccine schedule entries")
                
                # Show details
                cursor.execute("""
                    SELECT vaccine_name, due_date, status, date_taken
                    FROM vaccinations 
                    WHERE child_id = %s
                    ORDER BY due_date
                """, (child_id,))
                schedules = cursor.fetchall()
                
                print("   Schedule details:")
                for s in schedules:
                    due = s.get('due_date', 'N/A')
                    status = s.get('status', 'N/A')
                    taken = s.get('date_taken', 'Not taken')
                    print(f"     • {s['vaccine_name']}")
                    print(f"       Due: {due}, Status: {status}, Taken: {taken}")
            else:
                print(f"   ⚠️  No vaccine schedules found")
                print(f"   Run: python -c \"from vaccine_schedule import create_vaccine_schedule_for_child; create_vaccine_schedule_for_child({child_id}, '{child['dob']}')\"")
    
    cursor.close()
    db.close()
    
    print("\n" + "=" * 60)
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

