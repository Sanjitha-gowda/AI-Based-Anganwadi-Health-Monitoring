from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from db import get_db
from vaccine_schedule import create_vaccine_schedule_for_child
from datetime import datetime

parents_bp = Blueprint("parents", __name__, url_prefix="/parents")


# ---------------------------------------------------------
# 1️⃣ GET ALL CHILDREN FOR LOGGED-IN PARENT
# ---------------------------------------------------------
@parents_bp.route("/children", methods=["GET"])
@jwt_required()
def get_children():
    parent_id = int(get_jwt_identity())

    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Verify user is parent
        cursor.execute("SELECT role FROM users WHERE id=%s", (parent_id,))
        user = cursor.fetchone()

        if not user or user["role"] != "parent":
            return jsonify({"success": False, "message": "Access denied"}), 403

        # Get children
        cursor.execute(
            "SELECT * FROM children WHERE parent_id=%s ORDER BY dob DESC",
            (parent_id,),
        )
        children = cursor.fetchall()

        # For each child, calculate vaccine counts
        today = datetime.now().date()

        for child in children:
            cid = child["id"]

            cursor.execute("""
                SELECT vaccine_name, due_date, status, date_taken
                FROM vaccinations
                WHERE child_id=%s
            """, (cid,))
            vaccines = cursor.fetchall()

            completed = 0
            missed = 0
            overdue = 0
            upcoming = 0

            for v in vaccines:
                due = v["due_date"]
                taken = v["date_taken"]
                status = v["status"]

                # Convert due date to python date
                if isinstance(due, datetime):
                    due_date = due.date()
                elif isinstance(due, str):
                    try:
                        due_date = datetime.strptime(due.split("T")[0], "%Y-%m-%d").date()
                    except:
                        due_date = None
                else:
                    due_date = due

                if taken:
                    completed += 1

                elif due_date and due_date < today:
                    if status == "missed":
                        missed += 1
                    else:
                        overdue += 1

                else:
                    upcoming += 1

            child["completed_count"] = completed
            child["missed_count"] = missed
            child["overdue_count"] = overdue
            child["upcoming_count"] = upcoming

        return jsonify({"success": True, "children": children})

    except Exception as e:
        print("ERROR:", e)
        return jsonify({"success": False, "message": "Failed to fetch children"}), 500

    finally:
        cursor.close()
        db.close()



# ---------------------------------------------------------
# 2️⃣ ADD CHILD (FOR PARENT)
# ---------------------------------------------------------
@parents_bp.route("/children/<int:child_id>", methods=["GET"])
@jwt_required()
def get_child(child_id):
    parent_id = int(get_jwt_identity())

    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Fetch child + parent details
        cursor.execute("""
            SELECT c.*,
                   u.name AS parent_name,
                   u.email AS parent_email,
                   u.phone AS parent_contact,
                   c.created_at AS profile_created,
                   c.updated_at AS last_updated
            FROM children c
            JOIN users u ON c.parent_id = u.id
            WHERE c.id = %s AND c.parent_id = %s
        """, (child_id, parent_id))

        child = cursor.fetchone()

        if not child:
            return jsonify({"success": False, "message": "Child not found"}), 404

        # Fetch vaccines
        cursor.execute("""
            SELECT vaccine_name, due_date, status, date_taken
            FROM vaccinations
            WHERE child_id = %s
            ORDER BY due_date ASC
        """, (child_id,))
        
        vaccines = cursor.fetchall()

        today = datetime.now().date()
        upcoming = []
        completed = []
        overdue = []
        missed = []

        for v in vaccines:
            due = v["due_date"]
            taken = v["date_taken"]
            status = v["status"]

            if isinstance(due, datetime):
                due_date = due.date()
            elif isinstance(due, str):
                due_date = datetime.strptime(due.split("T")[0], "%Y-%m-%d").date()
            else:
                due_date = due

            record = {
                "vaccine_name": v["vaccine_name"],
                "due_date": str(due_date),
                "date_taken": str(taken) if taken else None,
                "status": status
            }

            if taken:
                completed.append(record)
            elif due_date < today:
                overdue.append(record)
            else:
                upcoming.append(record)

        child["upcoming"] = upcoming
        child["completed"] = completed
        child["overdue"] = overdue
        child["missed"] = missed

        child["completed_count"] = len(completed)
        child["upcoming_count"] = len(upcoming)
        child["overdue_count"] = len(overdue)
        child["total_vaccines"] = len(vaccines)

        return jsonify({"success": True, "child": child})

    except Exception as e:
        print("ERROR:", e)
        return jsonify({"success": False, "message": "Failed to fetch child"}), 500

    finally:
        cursor.close()
        db.close()







# ---------------------------------------------------------
# 4️⃣ GET GROWTH HISTORY
# ---------------------------------------------------------
@parents_bp.route("/children/<int:child_id>/growth", methods=["GET"])
@jwt_required()
def get_growth_history_parent(child_id):
    parent_id = int(get_jwt_identity())

    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Check child belongs to parent
        cursor.execute("SELECT parent_id FROM children WHERE id=%s", (child_id,))
        c = cursor.fetchone()

        if not c or c["parent_id"] != parent_id:
            return jsonify({"success": False, "message": "Access denied"}), 403

        # Fetch growth records
        cursor.execute("""
            SELECT *
            FROM growth_records
            WHERE child_id=%s
            ORDER BY record_date DESC
        """, (child_id,))

        records = cursor.fetchall()

        # Convert dates to string
        for r in records:
            if r.get("record_date"):
                r["record_date"] = str(r["record_date"])

        return jsonify({"success": True, "records": records})

    except Exception as e:
        print("ERROR:", e)
        return jsonify({"success": False, "message": "Failed to fetch growth"}), 500

    finally:
        cursor.close()
        db.close()
