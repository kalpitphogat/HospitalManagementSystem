from flask import Flask, request, jsonify, abort
from sqlalchemy.exc import SQLAlchemyError
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta, time
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt, get_jwt_identity
)
from flask_cors import CORS
from functools import wraps
from datetime import datetime
from models import db, User, Role, Doctor, Patient, Appointment,DoctorSlot, MedicalRecord
from routes.export_routes import export_bp
from dotenv import load_dotenv
import os
load_dotenv()
def create_app():
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///users.db')
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["broker_url"] = os.getenv('REDIS_URL', "redis://localhost:6379/0")
    app.config["result_backend"] = os.getenv('REDIS_URL', "redis://localhost:6379/0")


    db.init_app(app)
    app.register_blueprint(export_bp)
    with app.app_context():
        import models
        db.create_all()

    return app

app = create_app()
app.config['JWT_SECRET_KEY'] = os.environ['JWT_SECRET_KEY']
bcrypt = Bcrypt(app)
jwt = JWTManager(app)
cors_origins = os.getenv('CORS_ORIGINS', '*')
CORS(app, resources={r"/*": {"origins": cors_origins}})

from datetime import timedelta

app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=12)  # 12 hours

# -------------------------------
# ✅ Database initialization
# -------------------------------
def initialize_database():
    with app.app_context():

        # ✅ Create default roles if not exist
        for role_name, desc in [
            ('admin', 'Administrator'),
            ('doctor', 'Doctor Role'),
            ('patient', 'Patient Role')
        ]:
            if not Role.query.filter_by(name=role_name).first():
                db.session.add(Role(name=role_name, description=desc))
        db.session.commit()

        # Create an admin only when an administrator password is explicitly configured.
        admin_pw = os.getenv('ADMIN_PASSWORD')
        if admin_pw and not User.query.filter_by(email='admin').first():
            hashed_pw = bcrypt.generate_password_hash(admin_pw).decode('utf-8')
            admin_user = User(
                email='admin',
                password=hashed_pw,
                full_name='Hospital Admin',
                dob='1990-01-01',
                roles=[Role.query.filter_by(name='admin').first()]
            )
            db.session.add(admin_user)
            db.session.commit()


# -------------------------------
# ✅ Signup route
# -------------------------------
@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.json

    # 1) Check if email exists
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already exists'}), 400

    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')

    # Default role = patient
    role = Role.query.filter_by(name='patient').first()
    if not role:
        return jsonify({'error': 'Role patient not found'}), 400

    # 2) Create User
    user = User(
        email=data['email'],
        password=hashed_pw,
        full_name=data.get('full_name', ''),
        dob=data.get('dob', None),
        phone=data.get('phone', ''),
        gender=data.get('gender', ''),
        address=data.get('address', ''),
        roles=[role]
    )

    db.session.add(user)
    db.session.commit()

    # 3) Create Patient Profile
    patient = Patient(
        user_id=user.id,
        blood_group=data.get('blood_group', None),
        medical_history=data.get('medical_history', None)
    )

    db.session.add(patient)
    db.session.commit()

    return jsonify({
        'message': 'User registered successfully',
        'user_id': user.id,
        'patient_id': patient.id       # ✅ Return patient_id
    }), 201

# -------------------------------
# ✅ Login route
# -------------------------------
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(email=data['email']).first()

    if not user or not bcrypt.check_password_hash(user.password, data['password']):
        return jsonify({'error': 'Invalid credentials'}), 401

    # ❌ Blocked user check
    if not user.active:
        return jsonify({'error': 'Your account has been blacklisted. Please contact admin.'}), 403

    roles = [role.name for role in user.roles]

    # Default None
    doctor_id = None
    patient_id = None

    # Check doctor
    if "doctor" in roles:
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        doctor_id = doctor.id if doctor else None

    # Check patient
    if "patient" in roles:
        patient = Patient.query.filter_by(user_id=user.id).first()
        patient_id = patient.id if patient else None

    access_token = create_access_token(identity=user.email, additional_claims={"roles": roles})

    return jsonify({
        'access_token': access_token,
        'roles': roles,
        'user_id': user.id,
        'doctor_id': doctor_id,
        'patient_id': patient_id,
        'email': user.email
    })


# -------------------------------
# ✅ Role-based decorator
# -------------------------------
def roles_required(required_role):
    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            claims = get_jwt()
            roles = claims.get('roles', [])
            if required_role not in roles:
                return jsonify({'error': 'Forbidden'}), 403
            return fn(*args, **kwargs)
        return decorator
    return wrapper


def me():
    return User.query.filter_by(email=get_jwt_identity()).first_or_404()


def assert_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.user_id != me().id:
        abort(403)


def assert_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    if doctor.user_id != me().id:
        abort(403)


# -------------------------------
# ✅ Admin only route
# -------------------------------
# 1️⃣ All Users
@app.route('/api/users', methods=['GET'])
@jwt_required()
@roles_required('admin')
def get_users():
    users = User.query.all()
    result = []
    for u in users:
        result.append({
            'id': u.id,
            'email': u.email,
            'full_name': u.full_name,
            'roles': [r.name for r in u.roles],
            'active': u.active   # ✅ include this
        })
    return jsonify(result), 200

@app.route('/api/users/<int:user_id>/status', methods=['PATCH'])
@jwt_required()
@roles_required('admin')
def toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)
    data = request.json

    if 'action' not in data or data['action'] not in ['block', 'unblock']:
        return jsonify({'error': 'Invalid action'}), 400

    user.active = True if data['action'] == 'unblock' else False
    db.session.commit()

    status_text = 'Active' if user.active else 'Blocked'
    return jsonify({'message': f'User {status_text} successfully', 'active': user.active})

# -------------------------------
# Example: Admin creating a doctor
# -------------------------------
@app.route('/api/create-doctor', methods=['POST'])
@jwt_required()
@roles_required('admin')
def create_doctor():
    data = request.json

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'User already exists'}), 400

    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    doctor_role = Role.query.filter_by(name='doctor').first()
    if not doctor_role:
        return jsonify({'error': 'Doctor role missing'}), 400

    user = User(
        email=data['email'],
        password=hashed_pw,
        full_name=data['full_name'],
        dob=data.get('dob', ''),
        phone=data.get('phone', ''),
        gender=data.get('gender', ''),
        address=data.get('address', ''),
        roles=[doctor_role]
    )

    db.session.add(user)
    db.session.commit()

    doctor = Doctor(
        user_id=user.id,
        specialization=data.get('specialization', ''),
        department=data.get('department', ''),
        consultation_fee=data.get('consultation_fee', 0.0)
    )
    db.session.add(doctor)
    db.session.commit()

    # ⭐ Auto create weekly slots
    maintain_doctor_slots(doctor.id)

    return jsonify({'message': 'Doctor created successfully'}), 201


@app.route('/api/admin/dashboard', methods=['GET'])
@jwt_required()
@roles_required('admin')
def admin_dashboard():
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    upcoming_appointments = Appointment.query.filter(Appointment.appointment_date >= datetime.utcnow()).count()
    past_appointments = Appointment.query.filter(Appointment.appointment_date < datetime.utcnow()).count()
    
    return jsonify({
        'total_doctors': total_doctors,
        'total_patients': total_patients,
        'total_appointments': total_appointments,
        'upcoming_appointments': upcoming_appointments,
        'past_appointments': past_appointments
    })

@app.route('/api/doctors', methods=['GET'])
@jwt_required()
@roles_required('admin')
def get_doctors():
    doctors = Doctor.query.all()
    result = []
    for doc in doctors:
        result.append({
            'id': doc.id,
            'full_name': doc.user.full_name,
            'email': doc.user.email,
            'phone': doc.user.phone,
            'dob': doc.user.dob,
            'gender': doc.user.gender,
            'specialization': doc.specialization,
            'department': doc.department,
            'experience_years': doc.experience_years,
            'consultation_fee': doc.consultation_fee
        })
    return jsonify(result)

@app.route('/api/doctors/<int:id>', methods=['PUT'])
@jwt_required()
@roles_required('admin')
def update_doctor(id):
    doctor = Doctor.query.get_or_404(id)
    data = request.json

    doctor.user.full_name = data.get('full_name', doctor.user.full_name)
    doctor.user.phone = data.get('phone', doctor.user.phone)
    doctor.user.dob = data.get('dob', doctor.user.dob)
    doctor.user.gender = data.get('gender', doctor.user.gender)
    doctor.specialization = data.get('specialization', doctor.specialization)
    doctor.department = data.get('department', doctor.department)
    doctor.experience_years = data.get('experience_years', doctor.experience_years)
    doctor.consultation_fee = data.get('consultation_fee', doctor.consultation_fee)

    db.session.commit()
    return jsonify({'message': 'Doctor updated successfully'})

@app.route('/api/doctors/<int:id>', methods=['DELETE'])
@jwt_required()
@roles_required('admin')
def delete_doctor(id):
    doctor = Doctor.query.get_or_404(id)

    from datetime import datetime, date
    from sqlalchemy import and_, or_

    now_dt = datetime.utcnow()
    today = date.today()
    now_time = now_dt.time()

    # 1) Check for pending future scheduled appointments (do not allow delete)
    pending_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.status == "Scheduled",
        Appointment.appointment_date >= now_dt
    ).count()

    # 2) Check for booked slots in the future (do not allow delete)
    pending_slots = DoctorSlot.query.filter(
        DoctorSlot.doctor_id == doctor.id,
        DoctorSlot.is_booked == True,
        or_(
            DoctorSlot.date > today,
            and_(DoctorSlot.date == today, DoctorSlot.start_time >= now_time)
        )
    ).count()

    if pending_appointments > 0 or pending_slots > 0:
        return jsonify({
            "error": "Doctor cannot be deleted — pending appointments or booked slots exist.",
            "pending_appointments": pending_appointments,
            "pending_booked_slots": pending_slots
        }), 400

    # ---------------------------
    # SAFE DELETE SEQUENCE
    # ---------------------------
    try:
        # 1) Delete doctor slots directly (avoids ORM attempting to set doctor_id = NULL)
        DoctorSlot.query.filter_by(doctor_id=doctor.id).delete(synchronize_session=False)

        # 2) Delete appointments for this doctor (if you want to preserve past history, change this)
        Appointment.query.filter_by(doctor_id=doctor.id).delete(synchronize_session=False)

        # 3) Delete medical records that reference this doctor if desired, or null them out.
        #    If you want to keep medical records but null the doctor_id, do this instead:
        # db.session.query(MedicalRecord).filter(MedicalRecord.doctor_id == doctor.id).update(
        #     {MedicalRecord.doctor_id: None}, synchronize_session=False
        # )
        MedicalRecord.query.filter_by(doctor_id=doctor.id).delete(synchronize_session=False)

        # 4) Finally delete the doctor row itself (this will be clean)
        db.session.delete(doctor)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Failed to delete doctor", "detail": str(e)}), 500

    return jsonify({'message': 'Doctor removed successfully'}), 200


@app.route('/api/patients', methods=['GET'])
@jwt_required()
@roles_required('admin')
def get_patients():
    patient_role = Role.query.filter_by(name='patient').first()
    users = User.query.filter(User.roles.contains(patient_role)).all()

    result = []
    for u in users:
        # Find the Patient record for this user
        patient = Patient.query.filter_by(user_id=u.id).first()
        result.append({
            'id': u.id,
            'full_name': u.full_name,
            'email': u.email,
            'phone': u.phone,
            'dob': u.dob,
            'gender': u.gender,
            'address': u.address,
            'blood_group': patient.blood_group if patient else None,          # ✅ Add blood_group
            'medical_history': patient.medical_history if patient else None   # ✅ Add medical_history
        })
    return jsonify(result)

@app.route('/api/patients/<int:id>', methods=['PUT'])
@jwt_required()
@roles_required('admin')
def update_patient(id):
    user = User.query.get_or_404(id)
    data = request.json

    # Update User fields
    user.full_name = data.get('full_name', user.full_name)
    user.phone = data.get('phone', user.phone)
    user.dob = data.get('dob', user.dob)
    user.gender = data.get('gender', user.gender)
    user.address = data.get('address', user.address)

    # Update Patient fields
    patient = Patient.query.filter_by(user_id=id).first()
    if not patient:
        # Agar Patient record nahi hai, create kar do
        patient = Patient(
            user_id=id,
            blood_group=data.get('blood_group', ''),
            medical_history=data.get('medical_history', '')
        )
        db.session.add(patient)
    else:
        patient.blood_group = data.get('blood_group', patient.blood_group)
        patient.medical_history = data.get('medical_history', patient.medical_history)

    db.session.commit()
    return jsonify({'message': 'Patient updated successfully'})




@app.route('/api/patients/<int:id>', methods=['DELETE'])
@jwt_required()
@roles_required('admin')
def delete_patient(id):
    user = User.query.get_or_404(id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': 'Patient removed successfully'})


@app.route('/api/appointments', methods=['GET'])
@jwt_required()
@roles_required('admin')
def get_appointments():
    appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()
    result = []
    for appo in appointments:
        result.append({
            'id': appo.id,
            'doctor_name': appo.doctor.user.full_name,
            'patient_name': appo.patient.user.full_name,
            'appointment_date': appo.appointment_date.strftime('%Y-%m-%d %H:%M'),
            'status': appo.status,
            'notes': appo.notes
        })
    return jsonify(result)


@app.route('/api/doctors/department/<string:dept>', methods=['GET'])
@jwt_required()
@roles_required('patient')
def get_doctors_by_dept(dept):
    doctors = Doctor.query.filter_by(department=dept).all()
    result = []
    for d in doctors:
        result.append({
            "id": d.id,
            "full_name": d.user.full_name,
            "email": d.user.email,
            "gender": d.user.gender,
            "phone": d.user.phone,
            "specialization": d.specialization,
            "consultation_fee": d.consultation_fee
        })
    return jsonify(result)

@app.route('/api/departments', methods=['GET'])
@jwt_required()
@roles_required('patient')
def get_departments():
    departments = db.session.query(Doctor.department).distinct().all()
    dept_list = [d[0] for d in departments if d[0]]
    return jsonify(dept_list)


@app.route('/api/doctors/<int:id>', methods=['GET'])
@jwt_required()
@roles_required('patient')
def get_doctor(id):
    doctor = Doctor.query.get(id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    return jsonify({
        "id": doctor.id,
        "email": doctor.user.email,
        "full_name": doctor.user.full_name,
        "phone": doctor.user.phone,
        "dob": doctor.user.dob,
        "gender": doctor.user.gender,
        "specialization": doctor.specialization,
        "department": doctor.department,
        "consultation_fee": doctor.consultation_fee
    })



@app.route("/api/appointments/book", methods=["POST"])
@jwt_required()
@roles_required('patient')
def book_slot():
    """
    Body expected: { "patient_id": <int>, "slot_id": <int> }
    This endpoint:
      - verifies slot exists and is open and not booked
      - frees a previous scheduled appointment for same patient+doctor (if any), if intended
      - creates the appointment and links slot atomically
    """
    data = request.json or {}
    patient_id = data.get("patient_id")
    slot_id = data.get("slot_id")

    if not patient_id or not slot_id:
        return jsonify({"error": "patient_id and slot_id are required"}), 400
    assert_patient(int(patient_id))

    # Retrieve slot
    slot = DoctorSlot.query.get(slot_id)
    if not slot:
        return jsonify({"error": "Slot not found"}), 404

    # Basic availability checks
    if slot.is_booked:
        return jsonify({"error": "Slot already booked"}), 400
    if not slot.is_open:
        return jsonify({"error": "Slot is closed/unavailable"}), 400

    # Prevent patient from having another Scheduled appointment with same doctor
    existing_appt = Appointment.query.filter_by(
        patient_id=patient_id,
        doctor_id=slot.doctor_id,
        status="Scheduled"
    ).first()

    try:
        # Start a transaction (best-effort with SQLite)
        # Remove previous scheduled appointment for same patient+doctor (if any)
        if existing_appt:
            # Free its linked slot if any
            prev_slot = DoctorSlot.query.filter_by(appointment_id=existing_appt.id).first()
            if prev_slot:
                prev_slot.is_booked = False
                prev_slot.appointment_id = None
                db.session.add(prev_slot)
            db.session.delete(existing_appt)
            db.session.flush()

        # Create new appointment based on slot datetime
        appt_dt = datetime.combine(slot.date, slot.start_time)
        appt = Appointment(
            doctor_id=slot.doctor_id,
            patient_id=patient_id,
            appointment_date=appt_dt,
            status="Scheduled"
        )
        db.session.add(appt)
        db.session.flush()  # ensure appt.id exists

        # Re-check slot (race condition protection)
        refreshed_slot = DoctorSlot.query.with_for_update().get(slot_id) if hasattr(DoctorSlot.query, 'with_for_update') else DoctorSlot.query.get(slot_id)
        if refreshed_slot.is_booked:
            # Somebody else took it in the meantime
            db.session.rollback()
            return jsonify({"error": "Slot was booked by someone else"}), 409

        refreshed_slot.is_booked = True
        refreshed_slot.appointment_id = appt.id
        db.session.add(refreshed_slot)

        db.session.commit()
        return jsonify({
            "success": True,
            "appointment_id": appt.id,
            "message": "Appointment booked successfully"
        }), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database error during booking", "detail": str(e)}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Server error during booking", "detail": str(e)}), 500

def run_daily_slot_maintenance():
    today = datetime.today().date()

    time_slots = [
        (time(9, 0), time(11, 0)),
        (time(11, 0), time(13, 0)),
        (time(13, 0), time(15, 0)),
    ]

    doctors = Doctor.query.all()   # <--- RIGHT QUERY

    for doctor in doctors:

        # Delete old unbooked slots
        DoctorSlot.query.filter(
            DoctorSlot.doctor_id == doctor.id,
            DoctorSlot.date < today,
            DoctorSlot.is_booked == False
        ).delete()

        # Create next 7 days slots
        for day in range(7):
            slot_date = today + timedelta(days=day)

            for start, end in time_slots:

                exists = DoctorSlot.query.filter_by(
                    doctor_id = doctor.id,
                    date = slot_date,
                    start_time = start,
                    end_time = end
                ).first()

                if not exists:
                    new_slot = DoctorSlot(
                        doctor_id = doctor.id,
                        date = slot_date,
                        start_time = start,
                        end_time = end
                    )
                    db.session.add(new_slot)

    db.session.commit()


def maintain_doctor_slots(doctor_id):
    today = datetime.today().date()

    # Fixed timings
    time_slots = [
        (time(9, 0), time(11, 0)),
        (time(11, 0), time(13, 0)),
        (time(13, 0), time(15, 0)),
    ]

    # STEP 1 — Delete old/outdated slots (date < today)
    DoctorSlot.query.filter(
        DoctorSlot.doctor_id == doctor_id,
        DoctorSlot.date < today
    ).delete()

    # STEP 2 — Ensure next 7 days slots exist
    for day in range(7):
        slot_date = today + timedelta(days=day)

        for start, end in time_slots:

            exists = DoctorSlot.query.filter_by(
                doctor_id=doctor_id,
                date=slot_date,
                start_time=start,
                end_time=end
            ).first()

            if not exists:
                new_slot = DoctorSlot(
                    doctor_id=doctor_id,
                    date=slot_date,
                    start_time=start,
                    end_time=end
                )
                db.session.add(new_slot)

    db.session.commit()

@app.route("/api/doctors/<int:doc_id>/slots")
@jwt_required()
@roles_required('patient')
def get_slots(doc_id):

    maintain_doctor_slots(doc_id)  # ✅ Ensure slots exist

    slots = DoctorSlot.query.filter_by(
        doctor_id=doc_id, is_booked=False, is_open=True
    ).order_by(DoctorSlot.date, DoctorSlot.start_time).all()

    return jsonify([
        {
            "slot_id": s.id,
            "date": s.date.strftime("%Y-%m-%d"),
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M")
        }
        for s in slots
    ])

# ------------------------- Get Patient Profile -------------------------
@app.route("/api/patient/me", methods=["GET"])
@jwt_required()
def get_patient_me():
    claims = get_jwt()
    email = claims['sub']   # identity = email

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    patient = Patient.query.filter_by(user_id=user.id).first()
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    return jsonify({
        "user_id": user.id,
        "patient_id": patient.id,
        "name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "dob": user.dob,
        "gender": user.gender,
        "address": user.address,
        "blood_group": patient.blood_group,
        "medical_history": patient.medical_history
    })


@app.route('/api/patient/me', methods=['PUT'])
@jwt_required()
@roles_required('patient')
def update_my_profile():
    claims = get_jwt()
    email = claims['sub']

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    patient = Patient.query.filter_by(user_id=user.id).first()
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    data = request.json
    # Update user fields
    user.full_name = data.get('full_name', user.full_name)
    user.phone = data.get('phone', user.phone)
    user.dob = data.get('dob', user.dob)
    user.gender = data.get('gender', user.gender)
    user.address = data.get('address', user.address)

    # Update patient-specific fields
    patient.blood_group = data.get('blood_group', patient.blood_group)
    patient.medical_history = data.get('medical_history', patient.medical_history)

    db.session.commit()
    return jsonify({"message": "Profile updated successfully"})


@app.route('/api/patient/<int:patient_id>/appointments', methods=['GET'])
@jwt_required()
@roles_required('patient')
def get_patient_appointments(patient_id):
    assert_patient(patient_id)
    aps = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.appointment_date.desc()).all()

    response = []
    for a in aps:
        slot = DoctorSlot.query.filter_by(appointment_id=a.id).first()
        doc = Doctor.query.get(a.doctor_id)

        # doctor user
        user = doc.user if doc else None

        response.append({
            "appointment_id": a.id,
            "doctor_id": doc.id if doc else None,        # ✅ Doctor ID added
            "doctor_name": user.full_name if user else None,
            "department": doc.department if doc else None,
            "date": slot.date.strftime("%Y-%m-%d") if slot else a.appointment_date.strftime("%Y-%m-%d"),
            "start_time": slot.start_time.strftime("%H:%M") if slot else None,
            "end_time": slot.end_time.strftime("%H:%M") if slot else None,
            "status": a.status,
            "notes": a.notes
        })

    return jsonify(response)


@app.route('/api/appointment/<int:appointment_id>/cancel', methods=['POST'])
@jwt_required()
@roles_required('patient')
def cancel_appointment(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.patient.user_id != me().id:
        abort(403)
    
    # 1. Find doctor slot linked to this appointment
    slot = DoctorSlot.query.filter_by(appointment_id=appt.id).first()
    if slot:
        slot.is_booked = False
        slot.appointment_id = None

    # 2. Delete appointment
    db.session.delete(appt)
    db.session.commit()
    
    return jsonify({"message": "Appointment cancelled and slot freed"})


# --- app.py (partial) ---
@app.route('/api/appointment/<int:appointment_id>/reschedule', methods=['POST'])
@jwt_required()
@roles_required('patient')
def reschedule_appointment(appointment_id):
    """
    Accepts either:
      - {"slot_id": <int>}  -> reschedule to a specific available slot
      - {"date": "YYYY-MM-DD", "time": "HH:MM"} -> reschedule by free-form datetime (slot link removed)
    Maintains slot.is_booked flags appropriately.
    """
    data = request.json or {}
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.patient.user_id != me().id:
        abort(403)

    # keep reference to old slot (if any)
    old_slot = DoctorSlot.query.filter_by(appointment_id=appt.id).first()
    try:
        if "slot_id" in data:
            new_slot = DoctorSlot.query.get(data["slot_id"])
            if not new_slot:
                return jsonify({"error": "New slot not found"}), 404
            if new_slot.is_booked:
                return jsonify({"error": "New slot already booked"}), 400
            if not new_slot.is_open:
                return jsonify({"error": "New slot is closed"}), 400
            # ensure same doctor (optional) — or allow cross-doctor reschedule if UI permits
            if new_slot.doctor_id != appt.doctor_id:
                return jsonify({"error": "Cannot reschedule to a slot of another doctor"}, 400)

            # free old slot
            if old_slot:
                old_slot.is_booked = False
                old_slot.appointment_id = None
                db.session.add(old_slot)

            # link new slot
            appt.appointment_date = datetime.combine(new_slot.date, new_slot.start_time)
            db.session.add(appt)

            new_slot.is_booked = True
            new_slot.appointment_id = appt.id
            db.session.add(new_slot)

            db.session.commit()
            return jsonify({"message": "Appointment rescheduled to selected slot"}), 200

        elif "date" in data and "time" in data:
            # free old slot (if any)
            if old_slot:
                old_slot.is_booked = False
                old_slot.appointment_id = None
                db.session.add(old_slot)
            new_dt = datetime.strptime(f"{data['date']} {data['time']}", "%Y-%m-%d %H:%M")
            appt.appointment_date = new_dt
            db.session.add(appt)
            db.session.commit()
            return jsonify({"message": "Appointment rescheduled to new datetime (slot cleared)"}), 200

        else:
            return jsonify({"error": "Provide slot_id OR date+time"}), 400

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Failed to reschedule", "detail": str(e)}), 500


@app.route('/api/appointments/scheduled', methods=['GET'])
@jwt_required()
@roles_required('admin')
def get_scheduled_appointments():
    appointments = Appointment.query.filter_by(status="Scheduled") \
                                    .order_by(Appointment.appointment_date.desc()).all()

    result = []
    for appo in appointments:
        result.append({
            'id': appo.id,
            'patient_user_id': appo.patient.user.id,
            'doctor_name': appo.doctor.user.full_name,
            'patient_name': appo.patient.user.full_name,
            'appointment_date': appo.appointment_date.strftime('%Y-%m-%d %H:%M'),
            'status': appo.status,
            'notes': appo.notes
        })
    return jsonify(result)


@app.route("/api/appointments/user/<int:user_id>", methods=["GET"])
@jwt_required()
@roles_required('admin')   # 🔥 THIS WAS THE MAIN FIX
def get_user_appointment_history(user_id):

    patient = Patient.query.filter_by(user_id=user_id).first()

    if patient:
        user = patient.user
        patient_info = {
            "id": patient.id,
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "dob": user.dob,
            "gender": user.gender,
            "blood_group": patient.blood_group,
            "medical_history": patient.medical_history
        }

        appointments = Appointment.query.filter_by(patient_id=patient.id) \
                                        .order_by(Appointment.appointment_date.desc()).all()

        appointment_list = []
        for appt in appointments:
            record = MedicalRecord.query.filter_by(appointment_id=appt.id).first()
            appointment_list.append({
                "id": appt.id,
                "patient_id": patient.id,
                "doctor_name": appt.doctor.user.full_name if appt.doctor else "N/A",
                "appointment_date": appt.appointment_date.strftime("%Y-%m-%d %H:%M"),
                "status": appt.status,
                "notes": appt.notes or "",
                "diagnosis": record.diagnosis if record else "",
                "treatment": record.treatment if record else "",
                "prescription": record.prescription if record else ""
            })

        medical_records = MedicalRecord.query.filter_by(patient_id=patient.id) \
                                             .order_by(MedicalRecord.record_date.desc()).all()

        medical_record_list = []
        for rec in medical_records:
            medical_record_list.append({
                "id": rec.id,
                "doctor_name": rec.doctor.user.full_name if rec.doctor else "N/A",
                "diagnosis": rec.diagnosis,
                "treatment": rec.treatment or "",
                "appointment_id": rec.appointment_id,
                "prescription": rec.prescription or "",
                "record_date": rec.record_date.strftime("%Y-%m-%d %H:%M")
            })

    else:
        patient_info = {}
        appointment_list = []
        medical_record_list = []

    return jsonify({
        "patient": patient_info,
        "appointments": appointment_list,
        "medical_records": medical_record_list
    })

@app.route('/api/doctor/<int:doctor_id>/appointments/upcoming', methods=['GET'])
@jwt_required()
@roles_required('doctor')
def get_doctor_upcoming(doctor_id):
    assert_doctor(doctor_id)

    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    now = datetime.utcnow()

    appointments = (
        Appointment.query
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date >= now,
            Appointment.status == "Scheduled"
        )
        .order_by(Appointment.appointment_date.asc())
        .all()
    )

    result = []

    for appt in appointments:

        # Patient user details
        patient_user = appt.patient.user if appt.patient else None

        result.append({
            "appointment_id": appt.id,
            "appointment_date": appt.appointment_date.isoformat(),
            "status": appt.status,
            "notes": appt.notes,

            # Patient info
            "patient_id": appt.patient_id,
            "patient_name": patient_user.full_name if patient_user else None,
            "patient_email": patient_user.email if patient_user else None,
            "patient_phone": patient_user.phone if patient_user else None,
        })

    return jsonify(result), 200

@app.route("/api/doctor/<int:doctor_id>/appointments/all", methods=["GET"])
@jwt_required()
@roles_required('doctor')
def get_doctor_all_appointments(doctor_id):
    assert_doctor(doctor_id)
    doctor = Doctor.query.get_or_404(doctor_id)

    appointments = (
        db.session.query(Appointment)
        .filter(Appointment.doctor_id == doctor_id)
        .order_by(Appointment.appointment_date.desc())
        .all()
    )

    result = []

    for appt in appointments:
        result.append({
            "appointment_id": appt.id,
            "appointment_date": appt.appointment_date.isoformat(),
            "status": appt.status,
            "notes": appt.notes,
            "patient_id": appt.patient_id,
            "patient_name": appt.patient.user.full_name,
            "patient_phone": appt.patient.user.phone,
        })

    return jsonify(result), 200


@app.route('/api/appointment/<int:appointment_id>/complete', methods=['POST'])
@jwt_required()
@roles_required('doctor')
def mark_appointment_completed(appointment_id):
    data = request.json or {}
    doctor_id = data.get("doctor_id")

    if not doctor_id:
        return jsonify({"error": "doctor_id is required"}), 400

    appointment = Appointment.query.get_or_404(appointment_id)

    assert_doctor(int(doctor_id))
    if appointment.doctor_id != int(doctor_id):
        abort(403)

    appointment.status = "Completed"
    db.session.commit()

    return jsonify({"message": "Appointment marked as completed"})


@app.route('/api/doctor/appointment/<int:appointment_id>/cancel', methods=['POST'])
@jwt_required()
@roles_required('doctor')
def doctor_cancel_appointment(appointment_id):
    data = request.json or {}
    doctor_id = data.get("doctor_id")

    if not doctor_id:
        return jsonify({"error": "doctor_id is required"}), 400

    appointment = Appointment.query.get_or_404(appointment_id)

    assert_doctor(int(doctor_id))
    if appointment.doctor_id != int(doctor_id):
        abort(403)

    appointment.status = "Cancelled"

    if appointment.slot:
        appointment.slot.is_booked = False
        appointment.slot.appointment_id = None

    db.session.commit()
    return jsonify({"message": "Appointment cancelled by doctor"})


@app.route('/api/medical-history/add', methods=['POST'])
@jwt_required()
@roles_required('doctor')
def add_medical_history():
    data = request.json

    if not all(k in data for k in ("appointment_id", "diagnosis", "doctor_id")):
        return jsonify({'error': 'Required fields missing'}), 400

    assert_doctor(int(data["doctor_id"]))
    appointment = Appointment.query.get_or_404(data['appointment_id'])

    # Match doctor
    if appointment.doctor_id != int(data["doctor_id"]):
        return jsonify({"error": "Unauthorized"}), 403

    record = MedicalRecord(
        patient_id=appointment.patient_id,
        doctor_id=data["doctor_id"],
        appointment_id=appointment.id,
        diagnosis=data["diagnosis"],
        treatment=data.get("treatment", ""),
        prescription=data.get("prescription", "")
    )

    db.session.add(record)
    db.session.commit()

    return jsonify({"message": "Medical record added successfully"})

@app.route("/api/doctor/<int:doctor_id>/patient/<int:patient_id>/medical-history", methods=["GET"])
@jwt_required()
@roles_required('doctor')
def get_medical_history(doctor_id, patient_id):
    assert_doctor(doctor_id)

    records = (MedicalRecord.query
               .filter_by(patient_id=patient_id, doctor_id=doctor_id)
               .order_by(MedicalRecord.record_date.desc())   # ✔ FIXED
               .all())

    result = [{
        "id": r.id,
        "diagnosis": r.diagnosis,
        "treatment": r.treatment,
        "prescription": r.prescription,
        "record_date": r.record_date   # ✔ FIXED
    } for r in records]

    return jsonify(result)

@app.route('/api/doctor/<int:doctor_id>/slots')
@jwt_required()
@roles_required('doctor')
def get_doctor_slots(doctor_id):
    assert_doctor(doctor_id)
    slots = DoctorSlot.query.filter_by(doctor_id=doctor_id).order_by(
        DoctorSlot.date, DoctorSlot.start_time
    ).all()

    return jsonify([
        {
            "id": s.id,
            "date": s.date.isoformat(),
            "start_time": str(s.start_time),
            "end_time": str(s.end_time),
            "is_booked": s.is_booked,
            "is_open": s.is_open
        }
        for s in slots
    ])
@app.route('/api/doctor/slot/<int:slot_id>/toggle', methods=['POST'])
@jwt_required()
@roles_required('doctor')
def toggle_slot(slot_id):
    data = request.json
    doctor_id = data.get("doctor_id")
    new_status = data.get("is_open")  # true/false

    if not doctor_id:
        return jsonify({"error": "doctor_id is required"}), 400
    assert_doctor(int(doctor_id))
    slot = DoctorSlot.query.filter_by(id=slot_id, doctor_id=doctor_id).first()

    if not slot:
        return jsonify({"error": "Slot not found"}), 404

    if slot.is_booked:
        return jsonify({"error": "Cannot close a booked slot"}), 400

    slot.is_open = new_status
    db.session.commit()

    return jsonify({"message": "Slot updated"})

from sqlalchemy import func, String
from datetime import datetime
@app.route("/api/doctor/<int:doctor_id>/stats", methods=["GET"])
@jwt_required()
@roles_required('doctor')
def doctor_stats(doctor_id):
    assert_doctor(doctor_id)
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    # ----- SUMMARY -----
    total_appointments = Appointment.query.filter_by(doctor_id=doctor_id).count()
    patients_treated = Appointment.query.filter_by(
        doctor_id=doctor_id, status="Completed"
    ).count()

    revenue = (
        db.session.query(func.sum(Doctor.consultation_fee))
        .join(Appointment, Appointment.doctor_id == Doctor.id)
        .filter(Appointment.doctor_id == doctor_id, Appointment.status == "Completed")
        .scalar()
    ) or 0

    summary = {
        "totalAppointments": total_appointments,
        "patientsTreated": patients_treated,
        "revenue": revenue,
    }

    # ----- WEEKLY APPOINTMENTS -----
    last_7 = datetime.utcnow() - timedelta(days=7)

    weekly = (
        db.session.query(
            func.strftime("%w", Appointment.appointment_date).label("day_number"),
            func.count(Appointment.id).label("count")
        )
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date >= last_7
        )
        .group_by("day_number")
        .all()
    )

    days_map = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    weekly_appointments = [
        {"day": days_map[int(row.day_number)], "count": row.count} for row in weekly
    ]

    # ----- SLOT STATS -----
    slots = (
        db.session.query(
            (DoctorSlot.start_time.cast(String) + "-" + DoctorSlot.end_time.cast(String)).label("slot"),
            func.count(Appointment.id).label("count")
        )
        .join(Appointment, Appointment.id == DoctorSlot.appointment_id)
        .filter(DoctorSlot.doctor_id == doctor_id)
        .group_by(DoctorSlot.start_time, DoctorSlot.end_time)
        .all()
    )

    slot_stats = [{"slot": s.slot, "count": s.count} for s in slots]

    return jsonify({
        "summary": summary,
        "weeklyAppointments": weekly_appointments,
        "slotStats": slot_stats
    })
from flask import jsonify
from sqlalchemy import func
from datetime import datetime, timedelta
@app.route("/api/admin/stats", methods=["GET"])
@jwt_required()
@roles_required('admin')
def admin_stats():
    # --- Summary counts ---
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()

    # --- Revenue based on doctor consultation fee ---
    revenue = (
        db.session.query(func.coalesce(func.sum(Doctor.consultation_fee), 0))
        .join(Appointment, Appointment.doctor_id == Doctor.id)
        .scalar()
    )

    summary = {
        "totalDoctors": total_doctors,
        "totalPatients": total_patients,
        "totalAppointments": total_appointments,
        "revenue": revenue
    }

    # --- Weekly Appointments --- last 7 days
    last_7 = datetime.utcnow() - timedelta(days=7)
    weekly = (
        db.session.query(
            func.strftime("%Y-%m-%d", Appointment.appointment_date).label("day"),
            func.count(Appointment.id).label("count")
        )
        .filter(Appointment.appointment_date >= last_7)
        .group_by("day")
        .order_by("day")
        .all()
    )
    weekly_appointments = [{"day": w.day, "count": w.count} for w in weekly]

    # --- Appointments per doctor ---
    doctor_counts = (
        db.session.query(
            User.full_name.label("doctor"),
            func.count(Appointment.id).label("count")
        )
        .join(Doctor, Doctor.user_id == User.id)
        .join(Appointment, Appointment.doctor_id == Doctor.id)
        .group_by(User.full_name)
        .all()
    )
    doctor_stats = [{"doctor": d.doctor, "count": d.count} for d in doctor_counts]

    return jsonify({
        "summary": summary,
        "weeklyAppointments": weekly_appointments,
        "doctorStats": doctor_stats
    })


if __name__ == "__main__":
    with app.app_context():
        initialize_database()
        run_daily_slot_maintenance()

    app.run(debug=os.getenv('FLASK_DEBUG') == '1', port=5005)
