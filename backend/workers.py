from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db import get_db
from vaccine_schedule import create_vaccine_schedule_for_child
from ai_predictor import predict_risks
from notifications import send_sms

from datetime import datetime

workers_bp = Blueprint("workers", __name__, url_prefix="/workers")


def send_vaccination_update_notification(child_id, vaccine_name, status, date_given):
    """Send a short SMS to the parent when a vaccination record is updated."""
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT c.name as child_name, u.phone, u.name as parent_name FROM children c JOIN users u ON c.parent_id = u.id WHERE c.id = %s", (child_id,))
        row = cursor.fetchone()
        if not row:
            return False
        phone = row.get('phone')
        child_name = row.get('child_name')
        if not phone:
            return False

        date_str = str(date_given) if date_given else 'N/A'
        message = f"🔔 ChotaSuraksha: {child_name}'s {vaccine_name} vaccine status updated to {status}. Date: {date_str}."
        return send_sms(phone, message)
    except Exception as e:
        print(f"Warning: could not send vaccination update SMS: {e}")
        return False

# GET ALL CHILDREN (for workers)
@workers_bp.route("/children/all", methods=["GET"])
@jwt_required()
def get_all_children():
    """Get all children in the system (only for workers)"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    
    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch their anganwadi_number if present
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        # DEBUG: print the fetched user record for troubleshooting auth issues
        print("DEBUG: fetched user from DB:", user)

        if not user:
            return jsonify({"success": False, "message": "User not found"}), 404

        if user.get("role") != "worker":
            return jsonify({"success": False, "message": "Access denied. Workers only."}), 403

        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None
        
        # Check if updated_at column exists
        cursor.execute("SHOW COLUMNS FROM children LIKE 'updated_at'")
        has_updated_at = cursor.fetchone() is not None
        
        # Get all children with parent information - restrict by anganwadi_number when possible
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None

        if has_updated_at:
            if children_has_anganwadi and worker_anganwadi:
                cursor.execute("""
                    SELECT c.*, u.name as parent_name, u.email as parent_email
                    FROM children c
                    LEFT JOIN users u ON c.parent_id = u.id
                    WHERE c.anganwadi_number = %s
                    ORDER BY c.updated_at DESC, c.dob DESC
                """, (worker_anganwadi,))
            else:
                cursor.execute("""
                    SELECT c.*, u.name as parent_name, u.email as parent_email
                    FROM children c
                    LEFT JOIN users u ON c.parent_id = u.id
                    ORDER BY c.updated_at DESC, c.dob DESC
                """)
        else:
            if children_has_anganwadi and worker_anganwadi:
                cursor.execute("""
                    SELECT c.*, u.name as parent_name, u.email as parent_email
                    FROM children c
                    LEFT JOIN users u ON c.parent_id = u.id
                    WHERE c.anganwadi_number = %s
                    ORDER BY c.dob DESC
                """, (worker_anganwadi,))
            else:
                cursor.execute("""
                    SELECT c.*, u.name as parent_name, u.email as parent_email
                    FROM children c
                    LEFT JOIN users u ON c.parent_id = u.id
                    ORDER BY c.dob DESC
                """)
        children = cursor.fetchall()
        
        # Calculate vaccination status for each child
        from datetime import datetime
        today = datetime.now().date()
        
        for child in children:
            child_id = child['id']
            
            try:
                # Get all vaccinations for this child
                cursor.execute("""
                    SELECT vaccine_name, due_date, status, date_taken, updated_by, updated_at
                    FROM vaccinations 
                    WHERE child_id = %s
                    ORDER BY due_date ASC
                """, (child_id,))
                all_vaccines = cursor.fetchall()
            except Exception as e:
                print(f"Warning: Could not fetch vaccinations for child {child_id}: {e}")
                all_vaccines = []
            
            completed = 0
            missed = 0
            upcoming = 0
            overdue = 0
            
            for vaccine in all_vaccines:
                try:
                    date_taken = vaccine.get('date_taken')
                    due_date = vaccine.get('due_date')
                    status = vaccine.get('status', 'pending')
                    
                    if date_taken:
                        completed += 1
                    elif due_date:
                        # Parse due date
                        if isinstance(due_date, datetime):
                            due = due_date.date()
                        elif isinstance(due_date, str):
                            try:
                                due = datetime.strptime(due_date, "%Y-%m-%d").date()
                            except:
                                # Try other formats
                                due = datetime.strptime(due_date.split()[0], "%Y-%m-%d").date()
                        else:
                            due = due_date
                        
                        if due < today:
                            if status == 'missed':
                                missed += 1
                            else:
                                overdue += 1
                        else:
                            upcoming += 1
                    else:
                        upcoming += 1
                except Exception as e:
                    print(f"Warning: Error processing vaccine {vaccine.get('vaccine_name', 'unknown')} for child {child_id}: {e}")
                    upcoming += 1
            
            total = len(all_vaccines) if all_vaccines else 8
            
            # Determine overall status
            if missed > 0 or overdue > 0:
                child["vaccination_status"] = "missed"
            elif completed == total and total > 0:
                child["vaccination_status"] = "completed"
            else:
                child["vaccination_status"] = "upcoming"
            
            child["completed_count"] = completed
            child["total_count"] = total
            child["missed_count"] = missed
            child["overdue_count"] = overdue
            child["upcoming_count"] = upcoming
        
        print(f"✅ Successfully fetched {len(children)} children")
        if len(children) > 0:
            print(f"Sample child: {children[0]}")
        
        return jsonify({
            "success": True,
            "children": children
        }), 200
        
    except Exception as e:
        print("ERROR in get_all_children:", e)
        import traceback
        traceback.print_exc()
        error_msg = str(e)
        # Provide more specific error messages
        if "doesn't exist" in error_msg or "Unknown column" in error_msg:
            return jsonify({
                "success": False, 
                "message": f"Database error: {error_msg}. Please check your database schema."
            }), 500
        return jsonify({
            "success": False, 
            "message": f"Failed to fetch children: {error_msg}"
        }), 500
    finally:
        cursor.close()
        db.close()


# GET SINGLE CHILD DETAILS (for workers)
@workers_bp.route("/children/<int:child_id>", methods=["GET"])
@jwt_required()
def get_child_details(child_id):
    """Get a specific child's details with all vaccination records (for workers)"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    
    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        if not user or user.get("role") != "worker":
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None
        
        # Get child basic info
        # Fetch child, restrict by anganwadi if column exists and worker has one
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None

        # Check if users table has a phone column before selecting it
        cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
        users_has_phone = cursor.fetchone() is not None
        parent_fields = "u.name as parent_name, u.email as parent_email"
        if users_has_phone:
            parent_fields += ", u.phone as parent_phone"

        if children_has_anganwadi and worker_anganwadi:
            cursor.execute(f"""
                SELECT c.*, {parent_fields}
                FROM children c
                LEFT JOIN users u ON c.parent_id = u.id
                WHERE c.id = %s AND c.anganwadi_number = %s
            """, (child_id, worker_anganwadi))
        else:
            cursor.execute(f"""
                SELECT c.*, {parent_fields}
                FROM children c
                LEFT JOIN users u ON c.parent_id = u.id
                WHERE c.id = %s
            """, (child_id,))
        child = cursor.fetchone()
        
        if not child:
            return jsonify({"success": False, "message": "Child not found"}), 404
        
        # Get all vaccination records for this child
        cursor.execute("""
            SELECT vaccine_name, due_date, status, date_taken, updated_by, updated_at
            FROM vaccinations 
            WHERE child_id = %s
            ORDER BY due_date ASC
        """, (child_id,))
        all_vaccines = cursor.fetchall()
        
        # Separate into categories
        from datetime import datetime
        today = datetime.now().date()
        
        completed = []
        missed = []
        upcoming = []
        overdue = []
        
        for vaccine in all_vaccines:
            due_date = vaccine.get('due_date')
            date_taken = vaccine.get('date_taken')
            status = vaccine.get('status', 'pending')
            
            vaccine_data = {
                'vaccine_name': vaccine['vaccine_name'],
                'status': status,
                'updated_at': str(vaccine.get('updated_at')) if vaccine.get('updated_at') else None
            }
            
            if date_taken:
                vaccine_data['date_taken'] = str(date_taken)
                completed.append(vaccine_data)
            elif due_date:
                # Parse due date
                if isinstance(due_date, datetime):
                    due = due_date.date()
                elif isinstance(due_date, str):
                    parsed_date = None
                    parse_attempts = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"]
                    for fmt in parse_attempts:
                        try:
                            parsed_date = datetime.strptime(due_date.split("T")[0], fmt).date()
                            break
                        except ValueError:
                            continue
                    due = parsed_date
                else:
                    due = due_date
                
                if due:
                    vaccine_data['due_date'] = str(due)
                    days_until = (due - today).days if due >= today else None
                    vaccine_data['days_until'] = days_until
                    
                    if due < today:
                        if status == 'missed':
                            missed.append(vaccine_data)
                        else:
                            overdue.append(vaccine_data)
                    else:
                        upcoming.append(vaccine_data)
                else:
                    vaccine_data['due_date'] = str(due_date)
                    upcoming.append(vaccine_data)
            else:
                vaccine_data['due_date'] = 'TBD'
                upcoming.append(vaccine_data)
        
        # Add vaccination data to child object
        child['vaccinations'] = {
            'completed': completed,
            'missed': missed,
            'upcoming': upcoming,
            'overdue': overdue,
            'all': all_vaccines
        }
        child['total_vaccines'] = len(all_vaccines)
        child['completed_count'] = len(completed)
        child['missed_count'] = len(missed)
        child['upcoming_count'] = len(upcoming)
        child['overdue_count'] = len(overdue)
        
        return jsonify({
            "success": True,
            "child": child
        }), 200
        
    except Exception as e:
        print("ERROR in get_child_details:", e)
        import traceback
        traceback.print_exc()
        error_msg = str(e)
        # Provide more specific error messages
        if "doesn't exist" in error_msg or "Unknown column" in error_msg:
            return jsonify({
                "success": False, 
                "message": f"Database error: {error_msg}. Please run fix_database_columns.py to add missing columns."
            }), 500
        return jsonify({
            "success": False, 
            "message": f"Failed to fetch child details: {error_msg}"
        }), 500
    finally:
        cursor.close()
        db.close()


# AI PREDICTION ENDPOINT
@workers_bp.route("/children/<int:child_id>/predict", methods=["GET"])
@jwt_required()
def predict_child_risks(child_id):
    """Return heuristic AI predictions for a child based on available health fields."""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None

    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401

    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Verify user role (worker or parent allowed for their own child)
        cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()
        if not user:
            return jsonify({"success": False, "message": "User not found"}), 404

        # Fetch child
        cursor.execute("SELECT c.*, u.name as parent_name, u.email as parent_email FROM children c LEFT JOIN users u ON c.parent_id = u.id WHERE c.id = %s", (child_id,))
        child = cursor.fetchone()
        if not child:
            return jsonify({"success": False, "message": "Child not found"}), 404

        # If the requester is a parent, ensure it's their child
        if user.get('role') == 'parent' and child.get('parent_id') != worker_id:
            return jsonify({"success": False, "message": "Access denied"}), 403

        # Get vaccination summary counts if table exists
        try:
            cursor.execute("SELECT COUNT(*) as total FROM vaccinations WHERE child_id = %s", (child_id,))
            total_v = cursor.fetchone().get('total')
        except Exception:
            total_v = None

        # Get missed/overdue counts
        missed = 0
        overdue = 0
        try:
            cursor.execute("SELECT status, COUNT(*) as cnt FROM vaccinations WHERE child_id = %s GROUP BY status", (child_id,))
            rows = cursor.fetchall()
            for r in rows:
                st = (r.get('status') or '').lower()
                if st == 'missed':
                    missed += int(r.get('cnt') or 0)
        except Exception:
            pass

        # Get growth/latest health fields from children table (already in `child` dict)
        child_record = child.copy()
        # Add counts to record for predictor
        child_record['missed_count'] = missed
        child_record['overdue_count'] = overdue
        child_record['total_vaccines'] = total_v

        # Also try to include latest growth record if available
        try:
            cursor.execute("SELECT weight, height, bmi, growth_status, notes FROM growth_records WHERE child_id = %s ORDER BY record_date DESC LIMIT 1", (child_id,))
            gr = cursor.fetchone()
            if gr:
                for k, v in gr.items():
                    if k not in child_record or child_record.get(k) in (None, ''):
                        child_record[k] = v
        except Exception:
            pass

        prediction = predict_risks(child_record)
        return jsonify({"success": True, "prediction": prediction}), 200

    except Exception as e:
        print("ERROR in predict_child_risks:", e)
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": f"Prediction failed: {str(e)}"}), 500
    finally:
        cursor.close()
        db.close()


# ADD CHILD (for workers - links to parent by email)
@workers_bp.route("/children", methods=["POST"])
@jwt_required()
def add_child():
    """Add a new child and link to parent by email (workers only)"""
    try:
        print("=== ADD CHILD REQUEST ===")
        print("Method:", request.method)
        print("Content-Type:", request.content_type)
        print("Headers:", dict(request.headers))
        print("Is JSON:", request.is_json)
        
        worker_id_str = get_jwt_identity()
        worker_id = int(worker_id_str) if worker_id_str else None  # Convert string to int
        print("Worker ID:", worker_id)
        
        if not worker_id:
            return jsonify({"success": False, "message": "Invalid user ID"}), 401
        
        # Check if request has JSON data
        if not request.is_json:
            print("ERROR: Request is not JSON")
            return jsonify({"success": False, "message": "Request must be JSON"}), 400
        
        data = request.get_json(force=True)  # force=True to parse even if content-type is wrong
        print("Received data:", data)
        
        if not data:
            print("ERROR: No data provided")
            return jsonify({"success": False, "message": "No data provided"}), 400
        
        name = data.get("name")
        dob = data.get("dob")
        gender = data.get("gender")
        weight = data.get("weight")
        height = data.get("height")
        head_circumference = data.get("headCircumference") or data.get("head_circumference")
        growth_status = data.get("growthStatus") or data.get("growth_status")
        health_notes = data.get("healthNotes") or data.get("health_notes")
        parent_email = data.get("parentEmail") or data.get("parent_email")
        parent_phone = data.get("parentPhone") or data.get("parent_phone")
        
        if not name or not dob:
            return jsonify({"success": False, "message": "Name and date of birth are required"}), 400
        
        if not parent_email:
            return jsonify({"success": False, "message": "Parent email is required"}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"Error parsing request: {str(e)}"}), 400
    
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
    except Exception as e:
        print("ERROR: Database connection failed:", e)
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": f"Database connection error: {str(e)}"}), 500
    
    try:
        # Verify user is a worker and get anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        if not user:
            return jsonify({"success": False, "message": "User not found"}), 404

        if user.get('role') != 'worker':
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None
        
        # Find parent by email
        cursor.execute("SELECT id FROM users WHERE email = %s AND role = 'parent'", (parent_email,))
        parent = cursor.fetchone()
        
        if not parent:
            return jsonify({"success": False, "message": "Parent not found with this email"}), 404
        
        parent_id = parent.get("id")

        # If a parent phone was provided, update the user's phone column (create column if needed)
        if parent_phone:
            try:
                # Check if phone column exists
                cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
                has_phone = cursor.fetchone() is not None
                if not has_phone:
                    try:
                        cursor.execute("ALTER TABLE users ADD COLUMN phone VARCHAR(100) NULL")
                        db.commit()
                        has_phone = True
                    except Exception as e:
                        print("Warning: could not add phone column:", e)
                        db.rollback()
                        has_phone = False

                if has_phone:
                    # Basic sanitize/trim
                    phone_str = str(parent_phone).strip()
                    cursor.execute("UPDATE users SET phone = %s WHERE id = %s", (phone_str, parent_id))
                    db.commit()
            except Exception as e:
                print("ERROR updating parent phone:", e)
                db.rollback()
        
        # Check which columns exist in children table
        cursor.execute("SHOW COLUMNS FROM children")
        column_results = cursor.fetchall()
        if column_results and isinstance(column_results[0], dict):
            columns = [col['Field'] for col in column_results]
        else:
            columns = [col[0] for col in column_results]
        
        # Build INSERT query dynamically based on available columns
        base_fields = ["name", "dob", "gender", "parent_id"]
        base_values = [name, dob, gender or None, parent_id]
        
        # Add optional health fields if columns exist
        optional_fields = {
            "weight": weight,
            "height": height,
            "head_circumference": head_circumference,
            "growth_status": growth_status,
            "health_notes": health_notes
        }
        
        fields_to_insert = base_fields.copy()
        values_to_insert = base_values.copy()
        
        for field, value in optional_fields.items():
            if field in columns and value is not None:
                fields_to_insert.append(field)
                values_to_insert.append(value)

        # If children table has anganwadi_number and worker has one, set it on new child
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None
        if children_has_anganwadi and worker_anganwadi:
            fields_to_insert.append('anganwadi_number')
            values_to_insert.append(worker_anganwadi)
        
        # Build and execute INSERT query
        placeholders = ", ".join(["%s"] * len(fields_to_insert))
        fields_str = ", ".join(fields_to_insert)
        
        cursor.execute(
            f"""INSERT INTO children ({fields_str}) 
               VALUES ({placeholders})""",
            tuple(values_to_insert)
        )
        db.commit()
        
        child_id = cursor.lastrowid
        print(f"Child inserted successfully with ID: {child_id}")
        
        # Automatically create vaccine schedule based on date of birth
        try:
            schedules_created = create_vaccine_schedule_for_child(child_id, dob)
            print(f"Created {schedules_created} vaccine schedule entries")
        except Exception as e:
            print(f"Warning: Could not create vaccine schedule: {e}")
            # Don't fail the request if schedule creation fails
        
        return jsonify({
            "success": True,
            "message": "Child added successfully with vaccine schedule",
            "child_id": child_id
        }), 201
        
    except Exception as e:
        import traceback
        print("ERROR in add_child (worker):", str(e))
        print("Full traceback:")
        traceback.print_exc()
        if db:
            db.rollback()
        error_msg = str(e)
        # Provide more specific error messages
        if "Table" in error_msg and "doesn't exist" in error_msg:
            return jsonify({"success": False, "message": "Database table 'children' does not exist. Please create it first."}), 500
        elif "parent_id" in error_msg.lower() or "foreign key" in error_msg.lower():
            return jsonify({"success": False, "message": "Database error: Invalid parent reference"}), 500
        elif "Duplicate entry" in error_msg:
            return jsonify({"success": False, "message": "A child with this information already exists"}), 400
        else:
            return jsonify({"success": False, "message": f"Failed to add child: {error_msg}"}), 500
    finally:
        cursor.close()
        db.close()


# UPDATE CHILD VACCINATION (for workers)
@workers_bp.route("/children/<int:child_id>/vaccination", methods=["POST"])
@jwt_required()
def update_vaccination(child_id):
    """Update vaccination record for a child (workers only)"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    data = request.json
    
    vaccine_name = data.get("vaccine_name")
    date_given = data.get("date_given")
    status = data.get("status", "completed")  # 'completed', 'missed', etc. - defaults to completed
    
    if not vaccine_name:
        return jsonify({"success": False, "message": "Vaccine name is required"}), 400
    
    # If status is 'missed', date_given is optional
    if status != "missed" and not date_given:
        return jsonify({"success": False, "message": "Date is required for completed vaccines"}), 400
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        if not user or user.get('role') != 'worker':
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None

        # Check if child exists and belongs to worker's anganwadi if column exists
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None
        if children_has_anganwadi and worker_anganwadi:
            cursor.execute("SELECT id FROM children WHERE id = %s AND anganwadi_number = %s", (child_id, worker_anganwadi))
        else:
            cursor.execute("SELECT id FROM children WHERE id = %s", (child_id,))
        child_check = cursor.fetchone()
        if not child_check:
            return jsonify({"success": False, "message": "Child not found or access denied"}), 404
        
        # Check which columns exist in the vaccinations table
        cursor.execute("SHOW COLUMNS FROM vaccinations")
        column_results = cursor.fetchall()
        # Handle both tuple and dict results
        if column_results and isinstance(column_results[0], dict):
            columns = [col['Field'] for col in column_results]
        else:
            columns = [col[0] for col in column_results]
        
        # Use date_taken if date_given doesn't exist (your table has date_taken)
        date_column = 'date_given' if 'date_given' in columns else 'date_taken' if 'date_taken' in columns else None
        
        # Insert or update vaccination record
        if date_column and 'status' in columns and 'updated_by' in columns:
            # Full table structure
            cursor.execute(f"""
                INSERT INTO vaccinations (child_id, vaccine_name, {date_column}, status, updated_by)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                {date_column} = VALUES({date_column}),
                status = VALUES(status),
                updated_by = VALUES(updated_by)
            """, (child_id, vaccine_name, date_given, status, worker_id))
        elif date_column and 'status' in columns:
            # Without updated_by
            cursor.execute(f"""
                INSERT INTO vaccinations (child_id, vaccine_name, {date_column}, status)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                {date_column} = VALUES({date_column}),
                status = VALUES(status)
            """, (child_id, vaccine_name, date_given, status))
        elif date_column:
            # Only date column
            cursor.execute(f"""
                INSERT INTO vaccinations (child_id, vaccine_name, {date_column})
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                {date_column} = VALUES({date_column})
            """, (child_id, vaccine_name, date_given))
        else:
            # Minimal structure - just child_id and vaccine_name
            cursor.execute("""
                INSERT INTO vaccinations (child_id, vaccine_name)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE
                vaccine_name = VALUES(vaccine_name)
            """, (child_id, vaccine_name))
        
        db.commit()
        
        # Send SMS notification to parent if status is provided
        if status:
            try:
                # Parse date_given if it's a string
                date_given_obj = None
                if date_given:
                    if isinstance(date_given, str):
                        date_given_obj = datetime.strptime(date_given, "%Y-%m-%d").date()
                    else:
                        date_given_obj = date_given
                
                # Send notification (this will handle errors internally)
                send_vaccination_update_notification(child_id, vaccine_name, status, date_given_obj)
            except Exception as e:
                # Don't fail the update if SMS fails
                print(f"Note: Could not send SMS notification: {e}")
        
        return jsonify({
            "success": True,
            "message": "Vaccination record updated successfully"
        }), 200
        
    except Exception as e:
        print("ERROR:", e)
        db.rollback()
        return jsonify({"success": False, "message": "Failed to update vaccination"}), 500
    finally:
        cursor.close()
        db.close()


# UPDATE CHILD HEALTH DETAILS (height, weight, etc.)
@workers_bp.route("/children/<int:child_id>/health", methods=["PUT"])
@jwt_required()
def update_child_health(child_id):
    """Update child health details like height, weight, etc. (workers only)"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    data = request.json
    
    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        if not user or user.get('role') != 'worker':
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None

        # Check if child exists and belongs to worker's anganwadi if column exists
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None
        if children_has_anganwadi and worker_anganwadi:
            cursor.execute("SELECT id FROM children WHERE id = %s AND anganwadi_number = %s", (child_id, worker_anganwadi))
        else:
            cursor.execute("SELECT id FROM children WHERE id = %s", (child_id,))
        child_check = cursor.fetchone()
        if not child_check:
            return jsonify({"success": False, "message": "Child not found or access denied"}), 404
        
        # Check which columns exist in children table
        try:
            cursor.execute("SHOW COLUMNS FROM children")
            column_results = cursor.fetchall()
            if not column_results:
                print("ERROR: No columns returned from SHOW COLUMNS query")
                return jsonify({"success": False, "message": "Database error: Could not retrieve table structure"}), 500
            
            if isinstance(column_results[0], dict):
                columns = [col['Field'] for col in column_results]
            else:
                columns = [col[0] for col in column_results]
            
            # Debug: Log available columns and received data
            print(f"Available columns: {columns}")
            print(f"Received data: {data}")
            
            if not columns:
                print("ERROR: Columns list is empty")
                return jsonify({"success": False, "message": "Database error: No columns found in children table"}), 500
                
        except Exception as e:
            print(f"ERROR: Failed to get columns: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({"success": False, "message": f"Database error: {str(e)}"}), 500
        
        # Build update query dynamically based on existing columns
        updates = []
        values = []
        
        # Validate and add weight
        if 'weight' in columns and 'weight' in data:
            weight_value = data.get("weight")
            if weight_value is not None and weight_value != "":
                try:
                    weight_float = float(weight_value)
                    if weight_float > 0:
                        updates.append("weight = %s")
                        values.append(weight_float)
                except (ValueError, TypeError):
                    pass  # Invalid weight value, skip it
        
        # Validate and add height
        if 'height' in columns and 'height' in data:
            height_value = data.get("height")
            if height_value is not None and height_value != "":
                try:
                    height_float = float(height_value)
                    if height_float > 0:
                        updates.append("height = %s")
                        values.append(height_float)
                except (ValueError, TypeError):
                    pass  # Invalid height value, skip it
        
        # Add other health fields if they exist
        health_fields = ['head_circumference', 'bmi']
        for field in health_fields:
            if field in columns and field in data:
                field_value = data.get(field)
                if field_value is not None and field_value != "":
                    try:
                        field_float = float(field_value)
                        if field_float > 0:
                            updates.append(f"{field} = %s")
                            values.append(field_float)
                    except (ValueError, TypeError):
                        pass  # Invalid value, skip it
        
        # Add growth_status (string field)
        if 'growth_status' in columns and 'growth_status' in data:
            growth_status = data.get("growth_status")
            if growth_status is not None and growth_status != "":
                updates.append("growth_status = %s")
                values.append(str(growth_status))
        
        # Add health_notes (string field)
        if 'health_notes' in columns and 'health_notes' in data:
            health_notes = data.get("health_notes")
            if health_notes is not None and health_notes != "":
                updates.append("health_notes = %s")
                values.append(str(health_notes))
        
        # Debug: Log what was processed
        print(f"Updates to be applied: {updates}")
        print(f"Values to be set: {values}")
        
        if not updates:
            # Check which health columns are missing
            required_columns = ['weight', 'height', 'head_circumference', 'growth_status', 'health_notes']
            missing_columns = [col for col in required_columns if col not in columns]
            received_fields = list(data.keys()) if data else []
            valid_columns_found = [col for col in required_columns if col in columns]
            
            error_msg = "No valid health fields to update. "
            if missing_columns:
                error_msg += f"Missing database columns: {missing_columns}. "
                error_msg += "Please run the SQL script 'backend/add_health_columns_simple.sql' to add missing columns. "
            error_msg += f"Received fields: {received_fields}. "
            error_msg += f"Available columns in database: {valid_columns_found}"
            
            print(f"ERROR: {error_msg}")
            return jsonify({"success": False, "message": error_msg}), 400
        
        # Add updated_at if column exists
        if 'updated_at' in columns:
            updates.append("updated_at = CURRENT_TIMESTAMP")
        
        values.append(child_id)
        
        # Execute update
        query = f"UPDATE children SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(query, values)
        db.commit()
        
        return jsonify({
            "success": True,
            "message": "Child health details updated successfully"
        }), 200
        
    except Exception as e:
        print("ERROR:", e)
        import traceback
        traceback.print_exc()
        db.rollback()
        return jsonify({"success": False, "message": f"Failed to update health details: {str(e)}"}), 500
    finally:
        cursor.close()
        db.close()


# UPDATE PARENT CONTACT INFORMATION
@workers_bp.route("/children/<int:child_id>/parent-contact", methods=["PUT"])
@jwt_required()
def update_parent_contact(child_id):
    """Update parent's phone and email information (workers only)"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    data = request.json
    
    print(f"DEBUG: update_parent_contact called for child_id={child_id}, worker_id={worker_id}")
    print(f"DEBUG: Request data: {data}")
    
    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    # Validate request has at least one field to update
    phone = data.get("phone") if data else None
    email = data.get("email") if data else None
    
    print(f"DEBUG: phone={phone}, email={email}")
    
    if not phone and not email:
        return jsonify({"success": False, "message": "At least one field (phone or email) is required"}), 400
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        print(f"DEBUG: Worker user: {user}")

        if not user or user.get('role') != 'worker':
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None

        # Check if child exists and belongs to worker's anganwadi
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None
        if children_has_anganwadi and worker_anganwadi:
            cursor.execute("SELECT parent_id FROM children WHERE id = %s AND anganwadi_number = %s", (child_id, worker_anganwadi))
        else:
            cursor.execute("SELECT parent_id FROM children WHERE id = %s", (child_id,))
        child = cursor.fetchone()
        
        print(f"DEBUG: Child: {child}")
        
        if not child:
            return jsonify({"success": False, "message": "Child not found or access denied"}), 404
        
        parent_id = child.get("parent_id")
        if not parent_id:
            return jsonify({"success": False, "message": "Child has no parent assigned"}), 400
        
        print(f"DEBUG: parent_id={parent_id}")
        
        # Build update query for parent user
        updates = []
        values = []
        
        # Validate and add phone if provided
        if phone is not None and phone != "":
            # Basic phone validation: should contain only digits, spaces, +, -, ()
            phone_str = str(phone).strip()
            if len(phone_str) >= 10:  # Minimum phone length
                updates.append("phone = %s")
                values.append(phone_str)
                print(f"DEBUG: Adding phone update: {phone_str}")
            else:
                return jsonify({"success": False, "message": "Phone number must be at least 10 characters"}), 400
        
        # Validate and add email if provided
        if email is not None and email != "":
            # Basic email validation
            email_str = str(email).strip()
            if "@" in email_str and "." in email_str:
                updates.append("email = %s")
                values.append(email_str)
                print(f"DEBUG: Adding email update: {email_str}")
            else:
                return jsonify({"success": False, "message": "Invalid email format"}), 400
        
        if not updates:
            return jsonify({"success": False, "message": "No valid fields to update"}), 400
        
        # Check if phone column exists in users table
        cursor.execute("SHOW COLUMNS FROM users LIKE 'phone'")
        has_phone_column = cursor.fetchone() is not None

        # If phone column is missing but a phone update was requested, try to add the column
        if not has_phone_column and phone:
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN phone VARCHAR(100) NULL")
                db.commit()
                has_phone_column = True
            except Exception as e:
                print("ERROR: Could not add phone column:", e)
                db.rollback()
                return jsonify({"success": False, "message": "Phone column not available and could not be created automatically. Please add 'phone' column to users table."}), 500
        
        # Execute update
        values.append(parent_id)
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = %s"
        print(f"DEBUG: Executing query: {query} with values: {values}")
        cursor.execute(query, tuple(values))
        db.commit()
        
        print(f"DEBUG: Update successful!")
        
        return jsonify({
            "success": True,
            "message": "Parent contact information updated successfully"
        }), 200
        
    except Exception as e:
        print("ERROR in update_parent_contact:", e)
        import traceback
        traceback.print_exc()
        db.rollback()
        return jsonify({"success": False, "message": f"Failed to update parent contact: {str(e)}"}), 500
    finally:
        cursor.close()
        db.close()


# UPDATE CHILD PERSONAL DETAILS (name, dob, gender)
@workers_bp.route("/children/<int:child_id>/personal-details", methods=["PUT"])
@jwt_required()
def update_personal_details(child_id):
    """Update child personal details like name, DOB, gender (workers only)"""
    print(f"\n🔍 DEBUG: update_personal_details called for child_id={child_id}")
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    data = request.json
    print(f"🔍 DEBUG: worker_id={worker_id}, data={data}")
    
    if not worker_id:
        print("🔍 DEBUG: worker_id is empty - returning 401")
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        print(f"🔍 DEBUG: users_has_anganwadi={users_has_anganwadi}")
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()
        print(f"🔍 DEBUG: user fetched={user}")

        if not user or user.get('role') != 'worker':
            print(f"🔍 DEBUG: Access check failed - user={user}")
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None
        print(f"🔍 DEBUG: worker_anganwadi={worker_anganwadi}")

        # Check if child exists and belongs to worker's anganwadi if column exists
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None
        print(f"🔍 DEBUG: children_has_anganwadi={children_has_anganwadi}")
        if children_has_anganwadi and worker_anganwadi:
            cursor.execute("SELECT id FROM children WHERE id = %s AND anganwadi_number = %s", (child_id, worker_anganwadi))
        else:
            cursor.execute("SELECT id FROM children WHERE id = %s", (child_id,))
        child_check = cursor.fetchone()
        print(f"🔍 DEBUG: child_check={child_check}")
        if not child_check:
            print(f"🔍 DEBUG: Child not found")
            return jsonify({"success": False, "message": "Child not found or access denied"}), 404
        
        # Extract fields from request
        name = data.get("name") if data else None
        dob = data.get("dob") if data else None
        gender = data.get("gender") if data else None
        print(f"🔍 DEBUG: extracted name={name}, dob={dob}, gender={gender}")
        
        # Validate at least one field is provided
        if not name and not dob and not gender:
            print(f"🔍 DEBUG: No fields provided")
            return jsonify({"success": False, "message": "At least one field (name, dob, or gender) is required"}), 400
        
        # Build update query
        updates = []
        values = []
        
        if name and isinstance(name, str) and name.strip():
            updates.append("name = %s")
            values.append(name.strip())
        
        if dob and isinstance(dob, str) and dob.strip():
            # Validate date format (YYYY-MM-DD)
            try:
                from datetime import datetime
                datetime.strptime(dob.strip(), "%Y-%m-%d")
                updates.append("dob = %s")
                values.append(dob.strip())
            except ValueError:
                return jsonify({"success": False, "message": "Invalid date format. Use YYYY-MM-DD"}), 400
        
        if gender and isinstance(gender, str) and gender.strip() in ["Male", "Female", "Other"]:
            updates.append("gender = %s")
            values.append(gender.strip())
        elif gender and isinstance(gender, str) and gender.strip():
            return jsonify({"success": False, "message": "Gender must be Male, Female, or Other"}), 400
        
        if not updates:
            print(f"🔍 DEBUG: No valid fields to update")
            return jsonify({"success": False, "message": "No valid fields to update"}), 400
        
        # Add updated_at timestamp if column exists
        cursor.execute("SHOW COLUMNS FROM children LIKE 'updated_at'")
        has_updated_at = cursor.fetchone() is not None
        if has_updated_at:
            updates.append("updated_at = CURRENT_TIMESTAMP")
        
        values.append(child_id)
        print(f"🔍 DEBUG: updates={updates}, values={values}")
        
        # Execute update
        query = f"UPDATE children SET {', '.join(updates)} WHERE id = %s"
        print(f"🔍 DEBUG: Executing query: {query}")
        cursor.execute(query, tuple(values))
        db.commit()
        print(f"🔍 DEBUG: ✅ Update successful!")
        
        return jsonify({
            "success": True,
            "message": "Personal details updated successfully"
        }), 200
        
    except Exception as e:
        print("ERROR in update_personal_details:", e)
        import traceback
        traceback.print_exc()
        db.rollback()
        return jsonify({"success": False, "message": f"Failed to update personal details: {str(e)}"}), 500
    finally:
        cursor.close()
        db.close()



# ADD MONTHLY GROWTH RECORD
@workers_bp.route("/children/<int:child_id>/growth", methods=["POST"])
@jwt_required()
def add_growth_record(child_id):
    """Add a monthly growth record for a child (workers only)"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    data = request.json
    
    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker and fetch anganwadi if available
        cursor.execute("SHOW COLUMNS FROM users LIKE 'anganwadi_number'")
        users_has_anganwadi = cursor.fetchone() is not None
        if users_has_anganwadi:
            cursor.execute("SELECT role, anganwadi_number FROM users WHERE id = %s", (worker_id,))
        else:
            cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()

        if not user or user.get('role') != 'worker':
            return jsonify({"success": False, "message": "Access denied"}), 403
        worker_anganwadi = user.get('anganwadi_number') if users_has_anganwadi else None

        # Check if child exists and belongs to worker's anganwadi if column exists
        cursor.execute("SHOW COLUMNS FROM children LIKE 'anganwadi_number'")
        children_has_anganwadi = cursor.fetchone() is not None
        if children_has_anganwadi and worker_anganwadi:
            cursor.execute("SELECT id FROM children WHERE id = %s AND anganwadi_number = %s", (child_id, worker_anganwadi))
        else:
            cursor.execute("SELECT id FROM children WHERE id = %s", (child_id,))
        child_check = cursor.fetchone()
        if not child_check:
            return jsonify({"success": False, "message": "Child not found or access denied"}), 404
        
        # Get data
        record_date = data.get("record_date") or datetime.now().date().isoformat()
        weight = data.get("weight")
        height = data.get("height")
        head_circumference = data.get("head_circumference")
        growth_status = data.get("growth_status")
        notes = data.get("notes")
        
        # Calculate BMI if weight and height are provided
        bmi = None
        if weight and height and height > 0:
            # BMI = weight (kg) / (height (m))^2
            height_in_meters = float(height) / 100
            bmi = round(float(weight) / (height_in_meters ** 2), 2)
        
        # Check if growth_records table exists
        cursor.execute("SHOW TABLES LIKE 'growth_records'")
        has_table = cursor.fetchone() is not None
        
        if not has_table:
            return jsonify({
                "success": False,
                "message": "Growth records table not found. Please run create_growth_records_table.sql"
            }), 500
        
        # Insert growth record
        cursor.execute("""
            INSERT INTO growth_records 
            (child_id, record_date, weight, height, head_circumference, bmi, growth_status, notes, recorded_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            child_id, 
            record_date, 
            weight, 
            height, 
            head_circumference, 
            bmi, 
            growth_status, 
            notes, 
            worker_id
        ))
        
        db.commit()
        record_id = cursor.lastrowid
        
        # Also update the child's current health details if provided
        if weight or height or growth_status:
            updates = []
            values = []
            
            if weight:
                updates.append("weight = %s")
                values.append(weight)
            if height:
                updates.append("height = %s")
                values.append(height)
            if growth_status:
                updates.append("growth_status = %s")
                values.append(growth_status)
            
            if updates:
                cursor.execute("SHOW COLUMNS FROM children")
                column_results = cursor.fetchall()
                if column_results and isinstance(column_results[0], dict):
                    columns = [col['Field'] for col in column_results]
                else:
                    columns = [col[0] for col in column_results]
                
                # Only update if columns exist
                final_updates = []
                final_values = []
                for i, update in enumerate(updates):
                    field = update.split('=')[0].strip()
                    if field in columns:
                        final_updates.append(update)
                        final_values.append(values[i])
                
                if final_updates:
                    final_values.append(child_id)
                    query = f"UPDATE children SET {', '.join(final_updates)} WHERE id = %s"
                    cursor.execute(query, tuple(final_values))
                    db.commit()
        
        return jsonify({
            "success": True,
            "message": "Growth record added successfully",
            "record_id": record_id
        }), 201
        
    except Exception as e:
        print("ERROR:", e)
        import traceback
        traceback.print_exc()
        db.rollback()
        return jsonify({"success": False, "message": f"Failed to add growth record: {str(e)}"}), 500
    finally:
        cursor.close()
        db.close()


# GET GROWTH HISTORY
@workers_bp.route("/children/<int:child_id>/growth", methods=["GET"])
@jwt_required()
def get_growth_history(child_id):
    """Get growth history for a child"""
    worker_id_str = get_jwt_identity()
    worker_id = int(worker_id_str) if worker_id_str else None
    
    if not worker_id:
        return jsonify({"success": False, "message": "Invalid user ID"}), 401
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        # Verify user is a worker or parent
        cursor.execute("SELECT role FROM users WHERE id = %s", (worker_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({"success": False, "message": "User not found"}), 404
        
        # Check if child exists and user has access
        cursor.execute("SELECT parent_id FROM children WHERE id = %s", (child_id,))
        child = cursor.fetchone()
        
        if not child:
            return jsonify({"success": False, "message": "Child not found"}), 404
        
        # If user is parent, verify they own this child
        if user.get("role") == "parent" and child.get("parent_id") != worker_id:
            return jsonify({"success": False, "message": "Access denied"}), 403
        
        # Check if growth_records table exists
        cursor.execute("SHOW TABLES LIKE 'growth_records'")
        has_table = cursor.fetchone() is not None
        
        if not has_table:
            return jsonify({
                "success": True,
                "records": [],
                "message": "Growth records table not found"
            }), 200
        
        # Get growth records
        cursor.execute("""
            SELECT gr.*, u.name as recorded_by_name
            FROM growth_records gr
            LEFT JOIN users u ON gr.recorded_by = u.id
            WHERE gr.child_id = %s
            ORDER BY gr.record_date DESC
        """, (child_id,))
        
        records = cursor.fetchall()
        
        # Convert dates to strings for JSON serialization
        for record in records:
            if record.get('record_date'):
                record['record_date'] = str(record['record_date'])
            if record.get('created_at'):
                record['created_at'] = str(record['created_at'])
        
        return jsonify({
            "success": True,
            "records": records
        }), 200
        
    except Exception as e:
        print("ERROR:", e)
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": f"Failed to fetch growth history: {str(e)}"}), 500
    finally:
        cursor.close()
        db.close()

