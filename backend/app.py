from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_jwt_extended.exceptions import JWTDecodeError, NoAuthorizationError, InvalidHeaderError
from auth import auth_bp
from parents import parents_bp
from workers import workers_bp
from notifications import notifications_bp, send_sms
from scheduler import start_scheduler
import threading
import os


app = Flask(__name__)
CORS(app)

app.config["JWT_SECRET_KEY"] = "supersecret"
jwt = JWTManager(app)

# JWT Error Handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({"success": False, "message": "Token has expired. Please log in again."}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({"success": False, "message": f"Invalid token: {str(error)}. Please log in again."}), 422

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({"success": False, "message": "Authorization token is missing. Please log in."}), 401

@jwt.needs_fresh_token_loader
def token_not_fresh_callback(jwt_header, jwt_payload):
    return jsonify({"success": False, "message": "Token is not fresh. Please log in again."}), 401

# register routes
app.register_blueprint(auth_bp)
app.register_blueprint(parents_bp)
app.register_blueprint(workers_bp)
app.register_blueprint(notifications_bp)


@app.route("/")
def home():
    return {"status": "Backend running!"}

print(app.url_map)
if __name__ == "__main__":
    print("🚀 Starting backend...")

    # Run SMS reminder ONCE at startup
    from scheduler import start_scheduler
    start_scheduler()

    print("⏳ Backend running...")

    app.run(debug=True)


    
