"""
Database setup script for monthly growth records
Run this to create the growth_records table
"""
from db import get_db
import sys

def setup_growth_records():
    """Set up growth_records table for monthly growth tracking"""
    db = None
    cursor = None
    
    try:
        print("🔧 Setting up monthly growth records table...")
        db = get_db()
        cursor = db.cursor()
        
        # Create growth_records table
        print("\n1. Creating growth_records table...")
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS growth_records (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    child_id INT NOT NULL,
                    record_date DATE NOT NULL,
                    weight DECIMAL(5,2),
                    height DECIMAL(5,2),
                    head_circumference DECIMAL(5,2),
                    bmi DECIMAL(4,2),
                    growth_status VARCHAR(50),
                    notes TEXT,
                    recorded_by INT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (child_id) REFERENCES children(id) ON DELETE CASCADE,
                    FOREIGN KEY (recorded_by) REFERENCES users(id) ON DELETE SET NULL,
                    INDEX idx_child_date (child_id, record_date),
                    INDEX idx_record_date (record_date)
                )
            """)
            db.commit()
            print("   ✅ growth_records table created successfully")
        except Exception as e:
            if "already exists" in str(e).lower():
                print("   ℹ️  growth_records table already exists")
            else:
                print(f"   ⚠️  Error creating table: {e}")
                raise
        
        # Verify setup
        print("\n2. Verifying setup...")
        cursor.execute("SHOW TABLES LIKE 'growth_records'")
        table = cursor.fetchone()
        if table:
            print("   ✅ growth_records table verified")
        else:
            print("   ❌ growth_records table not found!")
        
        print("\n✅ Monthly growth records setup completed successfully!")
        print("\n📋 Next steps:")
        print("   1. Workers can now add monthly growth records from child details page")
        print("   2. Growth history will be displayed in the child's report")
        print("   3. Records are automatically sorted by date")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error setting up growth records: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

if __name__ == "__main__":
    success = setup_growth_records()
    sys.exit(0 if success else 1)

