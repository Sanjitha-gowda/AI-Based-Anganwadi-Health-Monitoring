from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from db import get_db

import bcrypt

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

# REGISTER
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.json
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")
    phone = data.get("phone")  # Optional phone number for SMS notifications
    anganwadi_number = data.get("anganwadi_number")

    # Hash password and store as string for consistent retrieval
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode('utf-8')

    db = get_db()
    cursor = db.cursor()

    try:
        # Basic validation
        if not name or not email or not password or not role:
            return jsonify({"success": False, "message": "Missing required fields"}), 400

        # Check if email already exists to provide a clear error
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone() is not None:
            return jsonify({"success": False, "message": "Email already registered"}), 400

        # Determine which optional columns exist in the users table
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        has_anganwadi = cursor.fetchone() is not None
        cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
        has_phone = cursor.fetchone() is not None

        # Choose INSERT statement depending on available columns and provided data
        if has_anganwadi and has_phone:
            # both phone and anganwadi exist
            cursor.execute(
                "INSERT INTO users (name, email, password, role, phone, anganwadi_number) VALUES (%s, %s, %s, %s, %s, %s)",
                (name, email, hashed, role, phone, anganwadi_number)
            )
        elif has_anganwadi and not has_phone:
            # only anganwadi column exists
            cursor.execute(
                "INSERT INTO users (name, email, password, role, anganwadi_number) VALUES (%s, %s, %s, %s, %s)",
                (name, email, hashed, role, anganwadi_number)
            )
        elif has_phone and not has_anganwadi:
            # only phone exists
            cursor.execute(
                "INSERT INTO users (name, email, password, role, phone) VALUES (%s, %s, %s, %s, %s)",
                (name, email, hashed, role, phone)
            )
        else:
            # minimal users table
            cursor.execute(
                "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                (name, email, hashed, role)
            )
        db.commit()
        return jsonify({"success": True, "message": "User registered successfully"}), 201
    except Exception as e:
        # Log full error server-side for debugging and return a helpful message
        print("ERROR during registration:", repr(e))
        return jsonify({"success": False, "message": "Registration failed: see server logs"}), 500


# LOGIN
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password").encode()
    anganwadi_number = data.get("anganwadi_number")

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()

    if not user:
        return jsonify({"success": False, "message": "Invalid email"}), 401

    if bcrypt.checkpw(password, user["password"].encode()):
        # If user is a worker, validate anganwadi_number if the column exists
        try:
            cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
            has_anganwadi = cursor.fetchone() is not None
            user_anganwadi = user.get('anganwadi_number') if isinstance(user, dict) else None
        except Exception:
            has_anganwadi = False
            user_anganwadi = None

        if user.get('role') == 'worker' and has_anganwadi:
            # Require client to supply anganwadi_number and match what's stored
            if not anganwadi_number:
                return jsonify({"success": False, "message": "Anganwadi number required for worker login"}), 401
            if str(anganwadi_number).strip() != str(user_anganwadi).strip():
                return jsonify({"success": False, "message": "Anganwadi number does not match records"}), 403

        # Convert user ID to string (Flask-JWT-Extended requires string identity)
        # Include role and anganwadi_number as additional claims for easier enforcement
        additional_claims = {"role": user.get("role")}
        if has_anganwadi:
            additional_claims["anganwadi_number"] = user_anganwadi

        token = create_access_token(identity=str(user["id"]), additional_claims=additional_claims)
        # Return anganwadi_number in response when available
        resp = {"success": True, "token": token, "role": user["role"]}
        if has_anganwadi:
            resp["anganwadi_number"] = user_anganwadi
        return jsonify(resp), 200

    return jsonify({"success": False, "message": "Incorrect password"}), 401
