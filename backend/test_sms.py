"""
Test SMS notification setup
Run this to verify your SMS configuration is working
"""
import os
from notifications import send_sms_notification, send_sms_twilio, send_sms_generic
from db import get_db

def test_sms_configuration():
    """Test SMS service configuration"""
    print("🧪 Testing SMS Configuration\n")
    
    # Check environment variables
    print("1. Checking environment variables...")
    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    twilio_phone = os.getenv("TWILIO_PHONE_NUMBER", "")
    sms_api_key = os.getenv("SMS_API_KEY", "")
    sms_api_url = os.getenv("SMS_API_URL", "")
    
    twilio_configured = bool(twilio_sid and twilio_token and twilio_phone)
    generic_configured = bool(sms_api_key and sms_api_url)
    
    if twilio_configured:
        print("   ✅ Twilio configured")
        print(f"      Account SID: {twilio_sid[:10]}...")
        print(f"      Phone Number: {twilio_phone}")
    else:
        print("   ❌ Twilio not configured")
        print("      Missing: TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, or TWILIO_PHONE_NUMBER")
    
    if generic_configured:
        print("   ✅ Generic SMS API configured")
        print(f"      API URL: {sms_api_url}")
    else:
        print("   ❌ Generic SMS API not configured")
        print("      Missing: SMS_API_KEY or SMS_API_URL")
    
    if not twilio_configured and not generic_configured:
        print("\n⚠️  No SMS service configured!")
        print("   Please set up Twilio or Fast2SMS (see SMS_SETUP_COMPLETE.md)")
        return False
    
    return True

def test_database_setup():
    """Test database setup for SMS"""
    print("\n2. Checking database setup...")
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Check phone column
        cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
        phone_column = cursor.fetchone()
        if phone_column:
            print("   ✅ Phone column exists in users table")
        else:
            print("   ❌ Phone column missing in users table")
            print("      Run: python setup_sms_database.py")
            return False
        
        # Check notifications table
        cursor.execute("SHOW TABLES LIKE 'vaccine_notifications'")
        notifications_table = cursor.fetchone()
        if notifications_table:
            print("   ✅ vaccine_notifications table exists")
        else:
            print("   ❌ vaccine_notifications table missing")
            print("      Run: python setup_sms_database.py")
            return False
        
        # Check for parents with phone numbers
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE role = 'parent' AND phone IS NOT NULL AND phone != ''")
        result = cursor.fetchone()
        count = result[0] if isinstance(result, tuple) else result['count']
        print(f"   ℹ️  Parents with phone numbers: {count}")
        
        cursor.close()
        db.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        return False

def test_sms_sending():
    """Test sending an actual SMS"""
    print("\n3. Testing SMS sending...")
    
    # Get test phone number
    test_phone = input("   Enter a phone number to test (with country code, e.g., +919876543210): ").strip()
    
    if not test_phone:
        print("   ⚠️  Skipping SMS test (no phone number provided)")
        return True
    
    if not test_phone.startswith('+'):
        print("   ⚠️  Phone number should start with country code (e.g., +91)")
        proceed = input("   Continue anyway? (y/n): ").strip().lower()
        if proceed != 'y':
            return True
    
    test_message = "🧪 Test message from ChotaSuraksha SMS system. If you receive this, SMS is working correctly!"
    
    print(f"   Sending test SMS to {test_phone}...")
    success = send_sms_notification(test_phone, test_message)
    
    if success:
        print("   ✅ SMS sent successfully! Check the phone for the message.")
    else:
        print("   ❌ Failed to send SMS. Check your configuration and logs.")
    
    return success

def main():
    """Run all tests"""
    print("=" * 60)
    print("SMS Notification System Test")
    print("=" * 60)
    
    # Test 1: Configuration
    config_ok = test_sms_configuration()
    if not config_ok:
        print("\n❌ Configuration test failed. Please set up SMS service first.")
        return
    
    # Test 2: Database
    db_ok = test_database_setup()
    if not db_ok:
        print("\n❌ Database test failed. Please run setup_sms_database.py first.")
        return
    
    # Test 3: Send SMS
    print("\n" + "=" * 60)
    send_test = input("\nDo you want to send a test SMS? (y/n): ").strip().lower()
    if send_test == 'y':
        test_sms_sending()
    
    print("\n" + "=" * 60)
    print("✅ Test completed!")
    print("\n📋 Summary:")
    print("   - Configuration: ✅")
    print("   - Database: ✅")
    print("   - Ready to send SMS notifications!")
    print("\n💡 Next steps:")
    print("   1. Add phone numbers to parent accounts")
    print("   2. Start the scheduler: python scheduler.py")
    print("   3. Test with a real vaccination update")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during test: {e}")
        import traceback
        traceback.print_exc()

