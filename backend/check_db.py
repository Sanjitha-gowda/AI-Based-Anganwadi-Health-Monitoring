from db import get_db

db = get_db()
cursor = db.cursor(dictionary=True)

# Get all users
print("=" * 60)
print("Available users in database:")
print("=" * 60)
cursor.execute('SELECT id, email, role FROM users')
users = cursor.fetchall()
for user in users:
    print(f"ID: {user['id']}, Email: {user['email']}, Role: {user['role']}")

print("\n" + "=" * 60)
print("Available children:")
print("=" * 60)
cursor.execute('SELECT id, name, parent_id FROM children LIMIT 10')
children = cursor.fetchall()
for child in children:
    print(f"ID: {child['id']}, Name: {child['name']}, Parent ID: {child['parent_id']}")

cursor.close()
db.close()
