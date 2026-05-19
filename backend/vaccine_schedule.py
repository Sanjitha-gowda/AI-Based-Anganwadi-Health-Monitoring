"""
Vaccine schedule management functions
"""
from datetime import datetime, timedelta
from db import get_db

def get_vaccine_schedule():
    """Returns the standard vaccine schedule with age in days"""
    return [
        {"name": "BCG, OPV-0, Hep-B1", "age_days": 0},
        {"name": "OPV-1, DPT-1, Hep-B2", "age_days": 42},  # 6 weeks
        {"name": "OPV-2, DPT-2", "age_days": 70},  # 10 weeks
        {"name": "OPV-3, DPT-3", "age_days": 98},  # 14 weeks
        {"name": "Measles", "age_days": 270},  # 9 months
        {"name": "DPT-Booster, OPV-Booster", "age_days": 540},  # 18 months
        {"name": "DPT", "age_days": 1825},  # 5 years
        {"name": "TT", "age_days": 3650},  # 10 years
    ]


def create_vaccine_schedule_for_child(child_id, dob):
    """
    Create vaccine schedule entries for a child based on their date of birth
    Returns the number of vaccine schedules created
    """
    if not child_id or not dob:
        print("ERROR: child_id and dob are required")
        return 0
    
    try:
        # Parse the date of birth
        if isinstance(dob, str):
            birth_date = datetime.strptime(dob, "%Y-%m-%d").date()
        else:
            birth_date = dob if isinstance(dob, datetime) else dob.date()
        
        db = get_db()
        cursor = db.cursor()
        
        vaccine_schedule = get_vaccine_schedule()
        schedules_created = 0
        today = datetime.now().date()
        
        print(f"Creating vaccine schedule for child_id={child_id}, dob={dob}, birth_date={birth_date}")
        print(f"Total vaccines to create: {len(vaccine_schedule)}")
        
        for vaccine in vaccine_schedule:
            due_date = birth_date + timedelta(days=vaccine["age_days"])
            
            # Determine initial status
            if due_date < today:
                status = 'overdue'
            else:
                status = 'pending'
            
            try:
                # Check which columns exist (only once, not in the loop)
                if 'columns' not in locals():
                    cursor.execute("SHOW COLUMNS FROM vaccinations")
                    column_results = cursor.fetchall()
                    # Handle both tuple and dict results
                    if column_results and isinstance(column_results[0], dict):
                        columns = [col['Field'] for col in column_results]
                    else:
                        columns = [col[0] for col in column_results]
                    print(f"Available columns in vaccinations table: {columns}")
                
                # Build INSERT statement based on available columns
                if 'due_date' in columns and 'status' in columns:
                    # Full structure with due_date and status
                    cursor.execute("""
                        INSERT INTO vaccinations (child_id, vaccine_name, due_date, status)
                        VALUES (%s, %s, %s, %s)
                    """, (child_id, vaccine["name"], due_date, status))
                    print(f"  ✓ Inserted: {vaccine['name']} - Due: {due_date} - Status: {status}")
                elif 'due_date' in columns:
                    # Only due_date, no status
                    cursor.execute("""
                        INSERT INTO vaccinations (child_id, vaccine_name, due_date)
                        VALUES (%s, %s, %s)
                    """, (child_id, vaccine["name"], due_date))
                    print(f"  ✓ Inserted: {vaccine['name']} - Due: {due_date}")
                else:
                    # Minimal structure - just child_id and vaccine_name
                    cursor.execute("""
                        INSERT INTO vaccinations (child_id, vaccine_name)
                        VALUES (%s, %s)
                    """, (child_id, vaccine["name"]))
                    print(f"  ✓ Inserted: {vaccine['name']}")
                schedules_created += 1
            except Exception as e:
                error_msg = str(e)
                # If duplicate entry or table doesn't exist, skip it
                if "Duplicate" in error_msg or "doesn't exist" in error_msg or "Unknown column" in error_msg:
                    if "doesn't exist" in error_msg:
                        print(f"⚠️  Vaccinations table doesn't exist. Please run: backend/create_vaccinations_table.sql")
                    elif "Unknown column" in error_msg:
                        print(f"⚠️  Table structure mismatch. Please run: backend/create_vaccinations_table.sql")
                    # Skip duplicate entries silently
                    pass
                else:
                    print(f"Error inserting vaccine {vaccine['name']}: {e}")
        
        db.commit()
        print(f"✅ Created {schedules_created} vaccine schedules for child ID {child_id}")
        return schedules_created
        
    except Exception as e:
        print(f"ERROR creating vaccine schedule: {e}")
        import traceback
        traceback.print_exc()
        if db:
            db.rollback()
        return 0
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

