import uuid
from flask_sqlalchemy import SQLAlchemy
from flask_security import UserMixin, RoleMixin
from datetime import datetime, timedelta, time as dtime, date
import random
from datetime import datetime

db = SQLAlchemy()

# -------------------------
# Association Table for User ↔ Role (Many-to-Many)
# -------------------------
roles_users = db.Table(
    'roles_users',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id', ondelete="CASCADE")),
    db.Column('role_id', db.Integer, db.ForeignKey('role.id', ondelete="CASCADE"))
)


# -------------------------
# Role Model
# -------------------------
class Role(db.Model, RoleMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255))


# -------------------------
# User Model (Admin / Doctor / Patient / Staff)
# -------------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    dob = db.Column(db.String(20))
    gender = db.Column(db.String(10))
    address = db.Column(db.String(255))

    active = db.Column(db.Boolean, default=True)
    fs_uniquifier = db.Column(
        db.String(64), unique=True, nullable=False, default=lambda: str(uuid.uuid4())
    )

    roles = db.relationship(
        'Role',
        secondary=roles_users,
        backref=db.backref('users', lazy='dynamic')
    )


# -------------------------
# Doctor Profile
# -------------------------
class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    specialization = db.Column(db.String(100))
    department = db.Column(db.String(100))
    consultation_fee = db.Column(db.Float)
    experience_years = db.Column(db.Integer, default=0)
    user = db.relationship('User', backref=db.backref('doctor', uselist=False, cascade="all, delete-orphan"))


# -------------------------
# Patient Profile
# -------------------------
class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), unique=True, nullable=False)
    blood_group = db.Column(db.String(10))
    medical_history = db.Column(db.Text)

    user = db.relationship('User', backref=db.backref('patient_profile', uselist=False, cascade="all, delete-orphan"))


# -------------------------
# Appointment
# -------------------------
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id', ondelete='CASCADE'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id', ondelete='CASCADE'), nullable=False)

    # time + status + notes
    appointment_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Scheduled")  # Scheduled, Completed, Cancelled
    notes = db.Column(db.Text)

    # Reminder flags (explicitly present so celery tasks can set/check them)
    reminder_sent = db.Column(db.Boolean, default=False)            # legacy / optional
    reminder_sent_morning = db.Column(db.Boolean, default=False)    # morning-of reminder
    reminder_sent_30min = db.Column(db.Boolean, default=False)      # 30-min prior reminder

    # relationships
    doctor = db.relationship('Doctor', backref=db.backref('appointments', cascade="all, delete-orphan"))
    patient = db.relationship('Patient', backref=db.backref('appointments', cascade="all, delete-orphan"))

class DoctorSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id', ondelete="CASCADE"), nullable=False)

    date = db.Column(db.Date, nullable=False)         # Day
    start_time = db.Column(db.Time, nullable=False)   # Start
    end_time = db.Column(db.Time, nullable=False)     # End

    is_booked = db.Column(db.Boolean, default=False)
    is_open = db.Column(db.Boolean, default=True)   # doctor can open/close slot

    appointment_id = db.Column(
        db.Integer,
        db.ForeignKey('appointment.id', ondelete="SET NULL"),
        nullable=True
    )

    doctor = db.relationship("Doctor", backref=db.backref("slots", lazy=True))
    appointment = db.relationship("Appointment", backref="slot", uselist=False)

# -------------------------
# Medical Records
# -------------------------
class MedicalRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id', ondelete='SET NULL'))
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id', ondelete='SET NULL'))  # new
    diagnosis = db.Column(db.Text, nullable=False)
    treatment = db.Column(db.Text)
    prescription = db.Column(db.Text)
    record_date = db.Column(db.DateTime, default=datetime.utcnow)
    patient = db.relationship('Patient', backref=db.backref('medical_records', cascade="all, delete-orphan"))
    doctor = db.relationship('Doctor', backref=db.backref('medical_records', lazy=True))
    appointment = db.relationship('Appointment', backref=db.backref('medical_record', uselist=False))


# -------------------------
# Seeder / Dummy Data Helpers
# -------------------------
# The following code seeds the DB with realistic dummy data.
# Usage (example):
#   from app import create_app
#   from models import seed_db
#   app = create_app()
#   with app.app_context():
#       seed_db(n_doctors=6, n_patients=30)
#
# The seeder is idempotent-ish: it checks for existing roles and a mark-user (admin@example.com)
# before adding duplicate top-level entries; you can re-run safely to add more doctors / patients.

from flask_bcrypt import generate_password_hash

def _rand_name():
    first = random.choice([
        "Aarav","Vivaan","Aditya","Arjun","Ishaan","Maya","Saanvi","Ananya","Ira","Diya",
        "Rohit","Kunal","Sneha","Priya","Aditi","Vikram","Kavya","Rhea","Nikhil","Shreya"
    ])
    last = random.choice([
        "Patel","Sharma","Iyer","Khan","Singh","Verma","Nair","Rao","Joshi","Mehta"
    ])
    return f"{first} {last}"

def _rand_phone():
    return f"+91{random.randint(6000000000, 9999999999)}"

def _rand_gender():
    return random.choice(["Male", "Female", "Other"])

def _rand_blood():
    return random.choice(["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])

SPECIALIZATIONS = [
    "General Physician", "Cardiology", "Orthopedics", "Dermatology",
    "Pediatrics", "Gynecology", "Neurology", "ENT", "Ophthalmology"
]

DEPARTMENTS = [
    "Outpatient", "Inpatient", "Emergency", "Diagnostics"
]

def _random_datetime_near(days_range=30, minutes_spread=480):
    """Pick a datetime within +/- days_range days from now, and +/- minutes_spread minutes from 9am to 5pm."""
    base = datetime.utcnow()
    day_offset = random.randint(-days_range//2, days_range//2)
    chosen_day = base + timedelta(days=day_offset)
    # choose hour between 9 and 16
    hour = random.randint(9, 16)
    minute = random.choice([0, 15, 30, 45])
    return datetime(chosen_day.year, chosen_day.month, chosen_day.day, hour, minute)

def seed_db(n_doctors=5, n_patients=20, create_admin=True):
    """
    Seeds the database with dummy data.
    - n_doctors: number of doctor profiles to create
    - n_patients: number of patient profiles to create
    - create_admin: create a single admin user if not present
    """
    # Basic idempotency: do not duplicate roles
    existing_roles = {r.name for r in Role.query.all()}
    roles_to_add = []
    for rname, desc in [("admin", "System administrator"), ("doctor", "Medical doctor"), ("patient", "Patient user")]:
        if rname not in existing_roles:
            roles_to_add.append(Role(name=rname, description=desc))
    if roles_to_add:
        db.session.add_all(roles_to_add)
        db.session.commit()

    role_admin = Role.query.filter_by(name="admin").first()
    role_doc = Role.query.filter_by(name="doctor").first()
    role_patient = Role.query.filter_by(name="patient").first()

    # Create admin user if requested and not exists
    if create_admin:
        admin_email = "admin@example.com"
        if not User.query.filter_by(email=admin_email).first():
            u = User(
                email=admin_email,
                password=generate_password_hash("admin123").decode("utf-8"),
                full_name="System Administrator",
                phone=_rand_phone(),
                dob="1990-01-01",
                gender="Other",
                address="Head Office"
            )
            u.roles.append(role_admin)
            db.session.add(u)
            db.session.commit()

    # Create doctors
    existing_doc_count = Doctor.query.count()
    doctors_created = 0
    for i in range(n_doctors):
        # create user first
        name = _rand_name()
        email = f"dr_{name.lower().replace(' ', '_')}_{random.randint(100,999)}@example.com"
        # the first seeded doctor gets a fixed demo login
        if i == 0 and not User.query.filter_by(email="doctor@example.com").first():
            email = "doctor@example.com"
        # avoid duplicate emails
        if User.query.filter_by(email=email).first():
            continue

        user = User(
            email=email,
            password=generate_password_hash("doctor123").decode("utf-8"),
            full_name=f"Dr. {name}",
            phone=_rand_phone(),
            dob=f"{random.randint(1965, 1995)}-0{random.randint(1,9)}-{random.randint(10,28)}",
            gender=_rand_gender(),
            address=f"{random.randint(10,250)} Medical Lane"
        )
        user.roles.append(role_doc)
        db.session.add(user)
        db.session.commit()

        doc = Doctor(
            user_id=user.id,
            specialization=random.choice(SPECIALIZATIONS),
            department=random.choice(DEPARTMENTS),
            consultation_fee=round(random.uniform(200.0, 1500.0), 2),
            experience_years=random.randint(1, 30)
        )
        db.session.add(doc)
        db.session.commit()
        doctors_created += 1

        # create some slots for the next 7 days for this doctor
                # create some slots for the next 7 days for this doctor (idempotent: only create if not exists)
        for day_offset in range(0, 7):
            slot_date = (date.today() + timedelta(days=day_offset))
            # each day 4 slots: 9-10, 11-12, 14-15, 16-17
            slot_times = [
                (dtime(hour=9, minute=0), dtime(hour=10, minute=0)),
                (dtime(hour=11, minute=0), dtime(hour=12, minute=0)),
                (dtime(hour=14, minute=0), dtime(hour=15, minute=0)),
                (dtime(hour=16, minute=0), dtime(hour=17, minute=0)),
            ]
            for st, et in slot_times:
                # Check if identical slot already exists (prevents duplicates with maintain_doctor_slots)
                exists = DoctorSlot.query.filter_by(
                    doctor_id=doc.id,
                    date=slot_date,
                    start_time=st,
                    end_time=et
                ).first()
                if not exists:
                    ds = DoctorSlot(
                        doctor_id=doc.id,
                        date=slot_date,
                        start_time=st,
                        end_time=et,
                        is_booked=False,
                        is_open=True
                    )
                    db.session.add(ds)
        # commit after adding slots for this doctor
        db.session.commit()


    # Create patients
    patients_created = 0
    for i in range(n_patients):
        name = _rand_name()
        email = f"{name.lower().replace(' ', '.')}.{random.randint(100,999)}@example.com"
        # the first seeded patient gets a fixed demo login
        if i == 0 and not User.query.filter_by(email="patient@example.com").first():
            email = "patient@example.com"
        if User.query.filter_by(email=email).first():
            continue

        user = User(
            email=email,
            password=generate_password_hash("patient123").decode("utf-8"),
            full_name=name,
            phone=_rand_phone(),
            dob=f"{random.randint(1970, 2002)}-0{random.randint(1,9)}-{random.randint(10,28)}",
            gender=_rand_gender(),
            address=f"{random.randint(1,500)} Resident Street"
        )
        user.roles.append(role_patient)
        db.session.add(user)
        db.session.commit()

        patient = Patient(
            user_id=user.id,
            blood_group=_rand_blood(),
            medical_history="No known major illnesses."
        )
        db.session.add(patient)
        db.session.commit()
        patients_created += 1

    # Create appointments by matching random patients to random doctors/slots
    doctors = Doctor.query.all()
    patients = Patient.query.all()
    doctor_slots = DoctorSlot.query.filter_by(is_booked=False, is_open=True).all()

    # make sure some appointments are in future and some in past
    appts_created = 0
    for _ in range(min(len(doctor_slots), int(len(patients) * 0.6))):
        slot = random.choice(doctor_slots)
        if slot.is_booked:
            continue
        patient = random.choice(patients)
        # build appointment datetime from slot
        appt_dt = datetime.combine(slot.date, slot.start_time)
        # randomize between exactly slot start and +30 minutes occasionally
        appt_dt = appt_dt + timedelta(minutes=random.choice([0, 0, 15, 30]))

        status = random.choices(["Scheduled", "Completed", "Cancelled"], weights=[60, 30, 10], k=1)[0]
        notes = random.choice([
            "Regular checkup", "Follow-up", "First visit", "Reports review", "Prescription renewal"
        ])

        ap = Appointment(
            doctor_id=slot.doctor_id,
            patient_id=patient.id,
            appointment_date=appt_dt,
            status=status,
            notes=notes
        )
        db.session.add(ap)
        db.session.commit()

        # link to slot
        slot.is_booked = True
        slot.appointment_id = ap.id
        db.session.commit()

        # create medical record if completed
        if status == "Completed":
            mr = MedicalRecord(
                patient_id=patient.id,
                doctor_id=slot.doctor_id,
                appointment_id=ap.id,
                diagnosis=random.choice([
                    "Acute viral infection", "Hypertension", "Minor injury", "Allergic rhinitis", "Gastritis"
                ]),
                treatment=random.choice([
                    "Bed rest and hydration", "Antihypertensives", "Physiotherapy", "Antihistamines", "Antacids"
                ]),
                prescription="Take as directed. Follow-up after 7 days.",
                record_date=appt_dt + timedelta(minutes=30)
            )
            db.session.add(mr)
            db.session.commit()
            appts_created += 1

    # A few extra medical records not tied to slots (historic)
    for _ in range(5):
        patient = random.choice(patients)
        doctor = random.choice(doctors)
        rec_dt = datetime.utcnow() - timedelta(days=random.randint(3, 200))
        mr = MedicalRecord(
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_id=None,
            diagnosis=random.choice(["Chronic cough", "Anxiety", "Back pain", "Dermatitis"]),
            treatment="Conservative management and review",
            prescription="As per doctor's advice",
            record_date=rec_dt
        )
        db.session.add(mr)
    db.session.commit()

    summary = {
        "roles_added": len(roles_to_add),
        "doctors_created": doctors_created,
        "patients_created": patients_created,
        "appointments_created": Appointment.query.count(),
        "medical_records": MedicalRecord.query.count()
    }
    return summary


# ---------------------------------------------------------
# Example convenience: when run as a script (optional)
# ---------------------------------------------------------
# 
# Uncomment / edit the lines below to use this as a quick seeder script.
#
# if __name__ == "__main__":
#     # Example (edit to fit your project layout):
#     # from app import create_app
#     # app = create_app()
#     # with app.app_context():
#     #     print("Seeding DB...")
#     #     result = seed_db(n_doctors=6, n_patients=30)
#     #     print("Seeding complete:", result)
#     pass
