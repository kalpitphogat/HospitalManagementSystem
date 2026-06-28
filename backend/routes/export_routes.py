from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from models import Patient
from models import User

export_bp = Blueprint("export", __name__)

@export_bp.route("/export/csv", methods=["POST"])
@jwt_required()
def export_csv():
    from tasks import export_treatment_csv   # ⬅ IMPORT INSIDE FUNCTION (FIX)

    data = request.get_json()
    patient_id = data.get("patient_id")

    if not patient_id:
        return jsonify({"error": "patient_id is required"}), 400

    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    user = User.query.get(patient.user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    export_treatment_csv.delay(patient_id)

    return jsonify({
        "message": "Your CSV export has started. You will receive an email when the file is ready."
    }), 200
