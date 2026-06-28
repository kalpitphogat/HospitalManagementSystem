# scripts/reset_passwords.py
from app import create_app
from models import db, User, Role, Doctor, Patient
from flask_bcrypt import Bcrypt

app = create_app()
bcrypt = Bcrypt(app)

with app.app_context():
    users = User.query.all()
    for u in users:
        pw_plain = None
        # choose password based on role (if seeded)
        roles = [r.name for r in u.roles]
        if "doctor" in roles:
            pw_plain = "doctor123"
        elif "patient" in roles:
            pw_plain = "patient123"
        elif "admin" in roles or u.email == "admin@example.com":
            pw_plain = "admin123"
        # If we want to avoid overwriting real users, skip users we don't recognize
        if pw_plain:
            u.password = bcrypt.generate_password_hash(pw_plain).decode('utf-8')
            print(f"Reset password for {u.email} -> {pw_plain}")
    db.session.commit()
    print("Done resetting known seeded user passwords.")
