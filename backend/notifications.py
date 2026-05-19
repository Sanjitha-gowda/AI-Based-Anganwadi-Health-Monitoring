import os
import requests
import re
import logging
from flask import Blueprint, jsonify, request
from db import get_db
from datetime import datetime, timedelta

notifications_bp = Blueprint("notifications", __name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------
# FAST2SMS SMS SENDER FUNCTION
# ---------------------------------------------------------
def send_sms(phone, message, dry_run=False):
    import requests, os, re

    phone = re.sub(r"\D", "", phone)
    api_key = os.getenv("FAST2SMS_API_KEY")

    if not api_key:
        print("❌ FAST2SMS_API_KEY missing")
        return False

    if dry_run:
        print(f"[DRY RUN] SMS to {phone}: {message}")
        return True

    url = "https://www.fast2sms.com/dev/bulkV2"

    payload = {
        'sender_id': 'TXTIND',
        'message': message,
        'language': 'english',
        'route': 'q',
        'numbers': phone
    }

    headers = {
        'authorization': api_key
    }

    try:
        response = requests.post(url, data=payload, headers=headers)
        print("📨 Fast2SMS Raw Response:", response.text)

        data = response.json()

        if response.status_code == 200 and data.get("return") is True:
            print(f"✅ SMS SENT to {phone}")
            return True
        else:
            print(f"❌ SMS FAILED → {data}")
            return False

    except Exception as e:
        print("❌ ERROR sending SMS:", e)
        return False



# ---------------------------------------------------------
# VACCINE REMINDER FUNCTION
# ---------------------------------------------------------
def check_and_send_vaccine_reminders(dry_run=False):
    print("🔥 Reminder checker started...")

    db = None
    cursor = None

    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)

        today = datetime.now().date()
        target_date = today + timedelta(days=3)

        print(f"📅 Checking vaccines due on: {target_date}")

        # Query vaccinations due in 3 days
        cursor.execute("""
            SELECT v.id, v.child_id, v.vaccine_name, v.due_date, 
                   c.name AS child_name,
                   u.name AS parent_name, u.phone
            FROM vaccinations v
            JOIN children c ON v.child_id = c.id
            JOIN users u ON c.parent_id = u.id
            WHERE DATE(v.due_date) = %s
              AND u.phone IS NOT NULL
              AND u.phone != ''
        """, (target_date,))

        rows = cursor.fetchall()

        if not rows:
            print("ℹ️ No vaccines due in 3 days.")
            return 0

        print(f"📌 Found {len(rows)} vaccine(s) due in 3 days")

        sent_count = 0

        for row in rows:
            parent_phone = row["phone"]
            child_name = row["child_name"]
            vaccine_name = row["vaccine_name"]
            due_date = row["due_date"].strftime("%d %b %Y")

            message = (
                f"Reminder: {child_name}'s {vaccine_name} vaccine "
                f"is due on {due_date}. Please visit your Anganwadi center."
            )

            print(f"📤 Sending SMS to {parent_phone}...")
            
            if send_sms(parent_phone, message, dry_run=dry_run):
                sent_count += 1
                print(f"✅ Notification sent to {parent_phone}")
            else:
                print(f"❌ Failed to send to {parent_phone}")

        print(f"📱 TOTAL SMS SENT: {sent_count}")
        return sent_count

    except Exception as e:
        print("❌ ERROR in reminder system:", e)
        return 0

    finally:
        if cursor: cursor.close()
        if db: db.close()


# ---------------------------------------------------------
# TEST ROUTE FOR SMS
# ---------------------------------------------------------
@notifications_bp.route("/test_sms/<phone>")
def test_sms(phone):
    """Send test SMS to verify Fast2SMS setup"""
    msg = "ChotaSuraksha: Test SMS working via Fast2SMS!"
    result = send_sms(phone, msg, dry_run=False)
    return jsonify({"success": result})


# ---------------------------------------------------------
# MANUAL REMINDER TRIGGER (FOR TESTING)
# ---------------------------------------------------------
@notifications_bp.route("/send-reminders", methods=["POST"])
def manual_send_reminders():
    print("🔥 Manual reminder trigger hit")
    count = check_and_send_vaccine_reminders()
    return jsonify({"success": True, "sent": count})
