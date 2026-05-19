#!/usr/bin/env python3
"""
Test script to verify personal details endpoint works end-to-end.
Usage: python test_personal_details_update.py
"""

import requests
import json

API_BASE = "http://127.0.0.1:5000"

# Step 1: Login as worker to get a valid token
print("=" * 60)
print("Step 1: Logging in as worker...")
print("=" * 60)

login_data = {
    "email": "anu@gmail.com",  # Worker account
    "password": "password123",  # Update with actual password
    "role": "worker"
}

resp = requests.post(f"{API_BASE}/auth/login", json=login_data)
print(f"Login Status: {resp.status_code}")
print(f"Login Response: {resp.text}\n")

if resp.status_code != 200:
    print("❌ Login failed! Check email/password and try again.")
    exit(1)

result = resp.json()
if not result.get("success"):
    print(f"❌ Login error: {result.get('message')}")
    exit(1)

token = result.get("token")
print(f"✅ Got token: {token[:50]}...\n")

# Step 2: Test personal details update
print("=" * 60)
print("Step 2: Testing personal details update endpoint...")
print("=" * 60)

child_id = 5  # Update with an actual child ID
update_data = {
    "name": "Updated Child Name",
    "dob": "2020-06-20",
    "gender": "Female"
}

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

print(f"PUT /workers/children/{child_id}/personal-details")
print(f"Headers: {headers}")
print(f"Body: {json.dumps(update_data, indent=2)}\n")

resp = requests.put(
    f"{API_BASE}/workers/children/{child_id}/personal-details",
    headers=headers,
    json=update_data
)

print(f"Status: {resp.status_code}")
print(f"Response: {resp.text}\n")

if resp.status_code == 200:
    print("✅ SUCCESS! Personal details updated.")
else:
    print(f"❌ FAILED with status {resp.status_code}")
    print("Possible causes:")
    print("  - 401: Invalid token or not authenticated")
    print("  - 403: Not a worker or anganwadi mismatch")
    print("  - 404: Child not found")
    print("  - 400: Invalid input (check DOB format and gender)")
    print("  - 500: Server error - check Flask logs")
