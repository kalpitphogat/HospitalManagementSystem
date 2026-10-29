# Hospital Management System (HMS)

A full-stack Hospital Management System: a Flask REST API and a Vue 3 single-page app for doctor slot management, appointment booking and rescheduling, medical records and analytics dashboards.

## Technology Stack

- **Backend**: Flask (Python), SQLAlchemy on SQLite, Celery, Redis
- **Frontend**: Vue.js 3, Vite, Vuex, Vue Router, Chart.js
- **Auth**: JWT-based Authentication, Role-Based Access Control (RBAC)
- **Async Processing**: Celery & Redis for asynchronous job processing and email reporting

## Key Features

- **Admin Dashboard**: Manage users, doctors, and patients. View analytical dashboards, statistics, and monthly revenue/appointments.
- **Doctor Dashboard**: Manage slots (open/close availability), view scheduled and past appointments, and add medical records (diagnoses, treatments, prescriptions).
- **Patient/User Dashboard**: View departments and doctors, book available slots, cancel appointments, view prescription history, and export records as CSV.
- **Automated Notifications**: Asynchronous reminder system utilizing Celery beat and Redis broker.

## Setup Instructions

### Backend Setup
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and set `JWT_SECRET_KEY` (required; the app will not start without it).
5. Initialize the database and run seed data:
   ```bash
   python seed_run.py
   ```
6. Run the Flask development server:
   ```bash
   python app.py
   ```

### Demo logins (local seed data only)

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | admin123 |
| Doctor | doctor@example.com | doctor123 |
| Patient | patient@example.com | patient123 |

These accounts are created by `seed_run.py` for local testing. Do not seed a deployed instance.

### Frontend Setup
1. Navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```
2. Install the node packages:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```

### Running Celery Services (Optional)
To process async tasks, ensure Redis is running and start the Celery services:
```bash
# Start Worker
celery -A celery_app.celery worker --loglevel=info

# Start Beat Scheduler (for daily/monthly reports and reminders)
celery -A celery_app.celery beat --loglevel=info
```
