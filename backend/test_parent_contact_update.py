"""
Test script for parent contact update endpoint
Tests the PUT /workers/children/<child_id>/parent-contact endpoint
"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

# First, let's login as a worker to get a token
print("=" * 60)
print("STEP 1: Login as Worker")
print("=" * 60)

login_data = {
    "email": "worker1@test.com",
    "password": "password123",
    "role": "worker",
    "anganwadi_number": "AWC-001"
}

login_response = requests.post(
    f"{BASE_URL}/auth/login",
    json=login_data,
    headers={"Content-Type": "application/json"}
)

print(f"Login Status: {login_response.status_code}")
print(f"Login Response: {json.dumps(login_response.json(), indent=2)}")

if login_response.status_code != 200:
    print("\n❌ Login failed! Cannot proceed with testing.")
    exit(1)

token = login_response.json().get("access_token")
print(f"✅ Got token: {token[:20]}...")

# Now test the parent contact update endpoint
print("\n" + "=" * 60)
print("STEP 2: Get a child to update")
print("=" * 60)

# Get all children to find one to test
children_response = requests.get(
    f"{BASE_URL}/workers/children/all",
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
)

print(f"Get Children Status: {children_response.status_code}")
print(f"Response: {json.dumps(children_response.json(), indent=2)}")

if children_response.status_code != 200:
    print("\n❌ Failed to get children! Cannot proceed.")
    exit(1)

children = children_response.json().get("children", [])
if not children:
    print("\n❌ No children found in the system!")
    exit(1)

# Use the first child
test_child = children[0]
child_id = test_child.get("id")
print(f"\n✅ Found child: {test_child.get('name')} (ID: {child_id})")
print(f"   Parent: {test_child.get('parent_name')}")
print(f"   Current Parent Email: {test_child.get('parent_email')}")
print(f"   Current Parent Phone: {test_child.get('parent_phone')}")

# Test the parent contact update endpoint
print("\n" + "=" * 60)
print("STEP 3: Update Parent Contact")
print("=" * 60)

new_email = "updated_parent@example.com"
new_phone = "+919876543210"

update_data = {
    "email": new_email,
    "phone": new_phone
}

print(f"Sending update request with:")
print(f"  - Email: {new_email}")
print(f"  - Phone: {new_phone}")

update_response = requests.put(
    f"{BASE_URL}/workers/children/{child_id}/parent-contact",
    json=update_data,
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
)

print(f"\nUpdate Status: {update_response.status_code}")
print(f"Update Response: {json.dumps(update_response.json(), indent=2)}")

if update_response.status_code != 200:
    print("\n❌ Failed to update parent contact!")
else:
    print("\n✅ Parent contact updated successfully!")

# Verify the update by fetching the child again
print("\n" + "=" * 60)
print("STEP 4: Verify Update")
print("=" * 60)

verify_response = requests.get(
    f"{BASE_URL}/workers/children/{child_id}",
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
)

print(f"Verify Status: {verify_response.status_code}")

if verify_response.status_code == 200:
    child_data = verify_response.json().get("child", {})
    print(f"Updated Parent Email: {child_data.get('parent_email')}")
    print(f"Updated Parent Phone: {child_data.get('parent_phone')}")
    
    if (child_data.get('parent_email') == new_email and 
        child_data.get('parent_phone') == new_phone):
        print("\n✅ SUCCESS! Parent contact was updated correctly!")
    else:
        print("\n⚠️  Update response was OK but values don't match expected.")
else:
    print(f"❌ Failed to verify: {verify_response.status_code}")

# Test validation: try update with invalid email
print("\n" + "=" * 60)
print("STEP 5: Test Validation (Invalid Email)")
print("=" * 60)

invalid_update = {
    "email": "invalid-email-no-at-sign",
    "phone": "+919876543210"
}

invalid_response = requests.put(
    f"{BASE_URL}/workers/children/{child_id}/parent-contact",
    json=invalid_update,
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
)

print(f"Invalid Email Status: {invalid_response.status_code}")
print(f"Response: {json.dumps(invalid_response.json(), indent=2)}")

if invalid_response.status_code == 400:
    print("✅ Validation working correctly - invalid email rejected")
else:
    print("⚠️  Expected 400 status for invalid email")

# Test validation: try update with no fields
print("\n" + "=" * 60)
print("STEP 6: Test Validation (No Fields)")
print("=" * 60)

empty_update = {}

empty_response = requests.put(
    f"{BASE_URL}/workers/children/{child_id}/parent-contact",
    json=empty_update,
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
)

print(f"Empty Request Status: {empty_response.status_code}")
print(f"Response: {json.dumps(empty_response.json(), indent=2)}")

if empty_response.status_code == 400:
    print("✅ Validation working correctly - empty request rejected")
else:
    print("⚠️  Expected 400 status for empty request")

print("\n" + "=" * 60)
print("TESTING COMPLETE!")
print("=" * 60)
