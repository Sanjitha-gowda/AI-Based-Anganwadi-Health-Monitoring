"""
Database setup script for SMS notifications
Run this to set up the phone column and notifications table
"""
from db import get_db
import sys

def setup_sms_database():
    """Set up database tables and columns for SMS notifications"""
    db = None
    cursor = None
    
    try:
        print("🔧 Setting up SMS notification database...")
        db = get_db()
        cursor = db.cursor()
        
        # 1. Add phone column to users table
        print("\n1. Adding phone column to users table...")
        try:
            cursor.execute("""
                ALTER TABLE users 
                ADD COLUMN phone VARCHAR(20) AFTER email
            """)
            db.commit()
            print("   ✅ Phone column added successfully")
        except Exception as e:
            if "Duplicate column name" in str(e):
                print("   ℹ️  Phone column already exists")
            else:
                print(f"   ⚠️  Error adding phone column: {e}")
        
        # 2. Create index on phone
        print("\n2. Creating index on phone column...")
        try:
            cursor.execute("CREATE INDEX idx_user_phone ON users(phone)")
            db.commit()
            print("   ✅ Index created successfully")
        except Exception as e:
            if "Duplicate key name" in str(e):
                print("   ℹ️  Index already exists")
            else:
                print(f"   ⚠️  Error creating index: {e}")
        
        # 3. Create vaccine_notifications table
        print("\n3. Creating vaccine_notifications table...")
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vaccine_notifications (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    child_id INT NOT NULL,
                    vaccine_name VARCHAR(255) NOT NULL,
                    notification_date DATE NOT NULL,
                    notification_type ENUM('sms', 'email', 'push') DEFAULT 'sms',
                    status ENUM('sent', 'failed', 'pending') DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (child_id) REFERENCES children(id) ON DELETE CASCADE,
                    INDEX idx_child_vaccine_date (child_id, vaccine_name, notification_date),
                    INDEX idx_notification_date (notification_date)
                )
            """)
            db.commit()
            print("   ✅ vaccine_notifications table created successfully")
        except Exception as e:
            if "already exists" in str(e).lower():
                print("   ℹ️  vaccine_notifications table already exists")
            else:
                print(f"   ⚠️  Error creating table: {e}")
                raise
        
        # 4. Verify setup
        print("\n4. Verifying setup...")
        cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
        phone_column = cursor.fetchone()
        if phone_column:
            print("   ✅ Phone column verified")
        else:
            print("   ❌ Phone column not found!")
        
        cursor.execute("SHOW TABLES LIKE 'vaccine_notifications'")
        notifications_table = cursor.fetchone()
        if notifications_table:
            print("   ✅ vaccine_notifications table verified")
        else:
            print("   ❌ vaccine_notifications table not found!")
        
        print("\n✅ SMS database setup completed successfully!")
        print("\n📋 Next steps:")
        print("   1. Set up your SMS service credentials (Twilio or Fast2SMS)")
        print("   2. Add phone numbers to parent accounts")
        print("   3. Start the scheduler: python scheduler.py")
        print("   4. Test with: python test_sms.py")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error setting up database: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

if __name__ == "__main__":
    success = setup_sms_database()
    sys.exit(0 if success else 1)

