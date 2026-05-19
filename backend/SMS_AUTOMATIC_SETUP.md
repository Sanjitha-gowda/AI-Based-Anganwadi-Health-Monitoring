# 📱 Automatic SMS Notifications Setup

## Overview
The system automatically sends SMS notifications to parents **3 days before** a vaccine is due. This happens **automatically** without any worker intervention - it runs daily at 9:00 AM.

## Quick Setup (3 Steps)

### Step 1: Set Up Database
Run this to add the phone column and notifications table:
```bash
cd backend
python setup_sms_database.py
```

Or manually run in MySQL:
```sql
-- Add phone column to users table
ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(20) AFTER email;

-- Create notifications tracking table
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
);
```

### Step 2: Add Phone Numbers to Parent Accounts

**Option A: During Registration**
Parents can add their phone number when registering (the form already has this field).

**Option B: Update Existing Accounts**
```sql
UPDATE users SET phone = '+919876543210' WHERE email = 'parent@example.com';
```

**Phone Format:** Must include country code (e.g., `+919876543210` for India)

### Step 3: Start the Automatic Scheduler

Open a **new terminal** and run:
```bash
cd backend
python scheduler.py
```

**Keep this terminal running** - it will automatically:
- Check every day at 9:00 AM for vaccines due in 3 days
- Send SMS to parents automatically
- Track sent notifications to avoid duplicates

## How It Works

1. **Daily Check (9:00 AM):** The scheduler automatically runs `check_and_send_vaccine_reminders()`
2. **Find Vaccines:** Queries the database for vaccines with `due_date` = today + 3 days
3. **Get Parents:** Finds parent phone numbers for those vaccines
4. **Send SMS:** Automatically sends SMS to each parent
5. **Track:** Records sent notifications to avoid sending duplicates

## SMS Message Format

Parents receive:
```
🔔 ChotaSuraksha Reminder: [Child Name]'s [Vaccine Name] vaccine is due in 3 days (on [Date]). Please visit your Anganwadi center.
```

## Testing

### Test 1: Manual Trigger (Without Waiting for 9 AM)
```bash
# Use curl or Postman
curl -X POST http://localhost:5000/notifications/send-reminders
```

### Test 2: Test SMS Function
```bash
# Test if SMS sending works
curl http://localhost:5000/notifications/test_sms/+919876543210
```

## Requirements

- Fast2SMS API key is already configured in `notifications.py`
- Make sure `APScheduler` is installed: `pip install APScheduler`
- Database must have `due_date` column in `vaccinations` table
- Parents must have phone numbers in the `users` table

## Troubleshooting

**SMS not sending?**
- Check Fast2SMS API key in `notifications.py` (line 10)
- Verify phone numbers have country code (e.g., `+91`)
- Check scheduler terminal for error messages

**Scheduler not running?**
- Make sure `scheduler.py` is running in a separate terminal
- Check if `APScheduler`` is installed: `pip show APScheduler`

**No vaccines found?**
- Verify vaccines have `due_date` set correctly
- Check that `due_date` column exists in `vaccinations` table

## Important Notes

- ✅ **Fully Automatic** - No worker intervention needed
- ✅ **Daily at 9 AM** - Runs automatically every day
- ✅ **3 Days Before** - Sends reminders exactly 3 days before due date
- ✅ **No Duplicates** - Tracks sent notifications to avoid sending twice
- ✅ **Error Handling** - Continues even if some SMS fail

---

**That's it!** Once you start the scheduler, SMS notifications will be sent automatically to parents. 🚀

