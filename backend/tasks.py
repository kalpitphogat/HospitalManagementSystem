# celery_tasks.py
# Place next to your celery_app.py (which must expose `celery` Celery instance)
# Usage: Celery worker/beat will import this module.

import os
import csv
import tempfile
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta, time as dtime
from flask import current_app
from celery.schedules import crontab

# Import your celery instance (adjust the import path if different)
from celery_app import celery

# Import models (ensure models import does not create app context by itself)
from models import db, Appointment, Doctor, MedicalRecord, Patient, User, DoctorSlot

# Environment email config
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")

# -------------------------
# Beat schedule (crontab)
# -------------------------
celery.conf.timezone = "Asia/Kolkata"
celery.conf.beat_schedule = {
    # Development: keep quick reminder check every 2 minutes if desired
    "check-upcoming-every-2-min": {
        "task": "check_upcoming_appointments",
        "schedule": 120.0,
    },

    # Daily patient summary at 07:00 AM
    "daily-patient-summary-07": {
        "task": "daily_patient_summary",
        "schedule": crontab(hour=7, minute=0),
    },

    # Monthly doctor report: 06:00 on day 1 of each month
    "monthly-doctor-report-1st": {
        "task": "monthly_doctor_report",
        "schedule": crontab(hour=6, minute=0, day_of_month='1'),
    }
}

# -------------------------
# Email helper (robust)
# -------------------------
@celery.task(name="send_email_task")
def send_email_task(to_email, subject, body, is_html=False, attachment_path=None):
    """
    Robust email sender using SMTP. Uses MIMEBase for attachments.
    """
    sender_email = EMAIL_USER
    app_password = EMAIL_PASS

    if not sender_email or not app_password:
        raise RuntimeError("EMAIL_USER or EMAIL_PASS environment variables not set")

    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = to_email

    # Attach body
    if is_html:
        msg.attach(MIMEText(body, "html"))
    else:
        msg.attach(MIMEText(body, "plain"))

    # Attach file if provided (safe binary handling)
    if attachment_path and os.path.exists(attachment_path):
        try:
            filename = os.path.basename(attachment_path)
            with open(attachment_path, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f"attachment; filename={filename}")
                msg.attach(part)
        except Exception as e:
            # Log and continue (don't prevent sending email)
            print("Attachment error:", e)

    # Send email via Gmail SMTP (consider switching to SendGrid/Mailgun for prod)
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(sender_email, app_password)
            server.sendmail(sender_email, [to_email], msg.as_string())
    except Exception as e:
        print("Email send failed:", e)
        raise

    return f"Email queued/sent to {to_email}"

# -------------------------
# Check upcoming appointments (reminders)
# -------------------------
@celery.task(name="check_upcoming_appointments")
def check_upcoming_appointments():
    """
    Sends morning and 30-minute reminders to patients.
    Requires Appointment model to have:
      - reminder_sent_morning (bool)
      - reminder_sent_30min (bool)
    """
    with current_app.app_context():
        now = datetime.now()
        today = now.date()
        morning_time = datetime.combine(today, dtime(hour=9, minute=0))
        upcoming_30min = now + timedelta(minutes=30)

        # Only scheduled appointments
        appointments = Appointment.query.filter(Appointment.status == "Scheduled").all()
        count = 0

        for ap in appointments:
            try:
                # skip if appointment_date is None
                if not ap.appointment_date:
                    continue

                patient_user = ap.patient.user if ap.patient else None
                if not patient_user or not patient_user.email:
                    continue

                email = patient_user.email
                name = patient_user.full_name or "Patient"
                ap_time = ap.appointment_date.strftime("%I:%M %p, %d %b %Y")

                # Morning reminder (today, after morning_time)
                if (ap.appointment_date.date() == today and now >= morning_time and not getattr(ap, "reminder_sent_morning", False)):
                    body = (
                        f"Hello {name},\n\n"
                        f"Good morning! You have an appointment today at:\n"
                        f"{ap_time}\n\n"
                        f"Regards,\nHospital Management System"
                    )
                    send_email_task.delay(to_email=email, subject="Appointment Reminder (Today Morning)", body=body)
                    try:
                        ap.reminder_sent_morning = True
                        db.session.commit()
                    except Exception:
                        db.session.rollback()
                    count += 1

                # 30-minute reminder
                if (ap.appointment_date >= now and ap.appointment_date <= upcoming_30min and not getattr(ap, "reminder_sent_30min", False)):
                    body = (
                        f"Hello {name},\n\n"
                        f"This is a reminder for your appointment scheduled at:\n"
                        f"{ap_time}\n\n"
                        f"Regards,\nHospital Management System"
                    )
                    send_email_task.delay(to_email=email, subject="Appointment Reminder (30 Minutes Before)", body=body)
                    try:
                        ap.reminder_sent_30min = True
                        db.session.commit()
                    except Exception:
                        db.session.rollback()
                    count += 1

            except Exception as e:
                # protect loop from failing for a single broken appointment
                print("Error processing appointment id", getattr(ap, "id", None), e)
                db.session.rollback()

        return f"Reminders queued/sent: {count}"

# -------------------------
# Daily patient summary
# -------------------------
@celery.task(name="daily_patient_summary")
def daily_patient_summary():
    """
    Send each patient a daily summary (upcoming 7 days + recent 30-day medical records).
    """
    with current_app.app_context():
        now = datetime.utcnow()
        in_7_days = now + timedelta(days=7)
        recent_since = now - timedelta(days=30)

        patients = Patient.query.all()
        sent = 0

        for patient in patients:
            user = getattr(patient, "user", None)
            if not user or not user.email:
                continue

            # Upcoming appointments (7 days)
            upcoming = Appointment.query.filter(
                Appointment.patient_id == patient.id,
                Appointment.appointment_date >= now,
                Appointment.appointment_date <= in_7_days,
                Appointment.status == "Scheduled"
            ).order_by(Appointment.appointment_date.asc()).all()

            # Recent medical records (30 days)
            records = MedicalRecord.query.filter(
                MedicalRecord.patient_id == patient.id,
                MedicalRecord.record_date >= recent_since
            ).order_by(MedicalRecord.record_date.desc()).all()

            html_parts = []
            html_parts.append(f"<h3>Hello {user.full_name},</h3>")
            html_parts.append("<p>Here is your summary from the Hospital Management System:</p>")

            html_parts.append("<h4>Upcoming appointments (next 7 days)</h4>")
            if upcoming:
                html_parts.append("<ul>")
                for a in upcoming:
                    dt = a.appointment_date.strftime("%d %b %Y, %I:%M %p")
                    doc_name = a.doctor.user.full_name if a.doctor and a.doctor.user else "N/A"
                    html_parts.append(f"<li>{dt} — Dr. {doc_name} — Status: {a.status}</li>")
                html_parts.append("</ul>")
            else:
                html_parts.append("<p>No upcoming appointments in the next 7 days.</p>")

            html_parts.append("<h4>Recent medical records (30 days)</h4>")
            if records:
                html_parts.append("<ul>")
                for r in records:
                    dt = r.record_date.strftime("%d %b %Y") if r.record_date else "-"
                    doc_name = r.doctor.user.full_name if r.doctor and r.doctor.user else "N/A"
                    diag = (r.diagnosis or "")[:200]
                    html_parts.append(f"<li>{dt} — Dr. {doc_name}: {diag}</li>")
                html_parts.append("</ul>")
            else:
                html_parts.append("<p>No new medical records in the last 30 days.</p>")

            html_parts.append("<p>Regards,<br/>Hospital Management System</p>")
            html_body = "\n".join(html_parts)

            try:
                send_email_task.delay(to_email=user.email, subject="Your Daily Patient Summary", body=html_body, is_html=True)
                sent += 1
            except Exception as e:
                print("Failed to queue summary for", user.email, e)

        return f"Patient summaries queued: {sent}"

# -------------------------
# Monthly report for doctors
# -------------------------
@celery.task(name="monthly_doctor_report")
def monthly_doctor_report():
    """
    Sends a monthly activity report (previous calendar month) to each doctor.
    """
    with current_app.app_context():
        now_date = datetime.utcnow().date()
        first_of_this_month = now_date.replace(day=1)
        last_of_prev_month = first_of_this_month - timedelta(days=1)
        first_of_prev_month = last_of_prev_month.replace(day=1)

        start_dt = datetime.combine(first_of_prev_month, dtime.min)
        end_dt = datetime.combine(last_of_prev_month, dtime.max)

        doctors = Doctor.query.all()
        sent_count = 0

        for doc in doctors:
            doc_user = getattr(doc, "user", None)
            if not doc_user or not doc_user.email:
                continue

            appts = Appointment.query.filter(
                Appointment.doctor_id == doc.id,
                Appointment.appointment_date >= start_dt,
                Appointment.appointment_date <= end_dt
            ).order_by(Appointment.appointment_date.asc()).all()

            records = MedicalRecord.query.filter(
                MedicalRecord.doctor_id == doc.id,
                MedicalRecord.record_date >= start_dt,
                MedicalRecord.record_date <= end_dt
            ).order_by(MedicalRecord.record_date.asc()).all()

            html_parts = []
            html_parts.append(f"<h2>Monthly Activity Report — {first_of_prev_month.strftime('%B %Y')}</h2>")
            html_parts.append(f"<p><strong>Doctor:</strong> {doc_user.full_name} ({doc_user.email})</p>")
            html_parts.append(f"<p><strong>Total Appointments:</strong> {len(appts)}</p>")
            html_parts.append(f"<p><strong>Total Medical Records:</strong> {len(records)}</p>")
            html_parts.append("<hr />")

            # Appointments table (HTML)
            html_parts.append("<h3>Appointments</h3>")
            if appts:
                html_parts.append("<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse; width:100%;'><thead style='background:#f2f2f2;'><tr><th>ID</th><th>Patient</th><th>Date & Time</th><th>Status</th><th>Notes</th></tr></thead><tbody>")
                for a in appts:
                    patient_name = a.patient.user.full_name if a.patient and a.patient.user else "N/A"
                    dt_str = a.appointment_date.strftime("%d %b %Y, %I:%M %p") if a.appointment_date else "-"
                    notes = a.notes or ""
                    html_parts.append(f"<tr><td>{a.id}</td><td>{patient_name}</td><td>{dt_str}</td><td>{a.status}</td><td>{notes}</td></tr>")
                html_parts.append("</tbody></table>")
            else:
                html_parts.append("<p>No appointments in this period.</p>")

            # Medical records table
            html_parts.append("<h3 style='margin-top:20px;'>Medical Records</h3>")
            if records:
                html_parts.append("<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse; width:100%;'><thead style='background:#f2f2f2;'><tr><th>ID</th><th>Patient</th><th>Appointment ID</th><th>Date</th><th>Diagnosis</th><th>Treatment</th><th>Prescription</th></tr></thead><tbody>")
                for r in records:
                    patient_name = r.patient.user.full_name if r.patient and r.patient.user else "N/A"
                    rec_dt = r.record_date.strftime("%d %b %Y, %I:%M %p") if r.record_date else "-"
                    html_parts.append(f"<tr><td>{r.id}</td><td>{patient_name}</td><td>{r.appointment_id or '-'}</td><td>{rec_dt}</td><td>{(r.diagnosis or '')[:200]}</td><td>{(r.treatment or '')[:200]}</td><td>{(r.prescription or '')[:200]}</td></tr>")
                html_parts.append("</tbody></table>")
            else:
                html_parts.append("<p>No medical records in this period.</p>")

            html_parts.append("<hr /><p>This is an automated monthly report.</p>")
            html_body = "\n".join(html_parts)

            send_email_task.delay(
                to_email=doc_user.email,
                subject=f"Monthly Activity Report — {first_of_prev_month.strftime('%B %Y')}",
                body=html_body,
                is_html=True
            )
            sent_count += 1

        return f"Monthly reports queued for {sent_count} doctors"

# -------------------------
# Export treatment CSV for a patient (on-demand)
# -------------------------
@celery.task(name="export_treatment_csv")
def export_treatment_csv(patient_id):
    """
    Generates CSV for a patient's medical records and emails it to patient.
    """
    # Use application's create_app pattern to ensure DB available if needed
    from app import create_app
    app = create_app()

    with app.app_context():
        patient = Patient.query.get(patient_id)
        if not patient:
            return "Patient not found"

        user = User.query.get(patient.user_id)
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, f"treatment_{patient_id}.csv")

        records = MedicalRecord.query.filter_by(patient_id=patient_id).all()

        with open(file_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["User ID", "User Name", "Doctor", "Appointment Date", "Diagnosis", "Treatment", "Next Visit"])
            for record in records:
                writer.writerow([
                    patient.id,
                    user.full_name,
                    record.doctor.user.full_name if record.doctor else "N/A",
                    record.record_date.strftime("%Y-%m-%d") if record.record_date else "N/A",
                    record.diagnosis,
                    record.treatment,
                    record.appointment.appointment_date.strftime("%Y-%m-%d") if record.appointment else "N/A"
                ])

        # Send email with attachment
        subject = "Your Treatment CSV Export is Ready"
        message = f"Hello {user.full_name},\nYour CSV export is attached below.\n"
        send_email_task.delay(to_email=user.email, subject=subject, body=message, attachment_path=file_path)

        return f"CSV stored at {file_path}"
