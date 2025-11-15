# TrackRx – Hospital Management System (Flask + SQLite)

A simple hospital management web application built for the MAD1 course.  
The system focuses on managing appointments between doctors and patients with basic role‑based access control for Admin, Doctor, and Patient.

---

## Features

### Common

- Session‑based authentication (login/logout) using email and password.
- Role‑based access: different dashboards and permissions for Admin, Doctor, and Patient.

### Admin

- View dashboard with total doctors, patients, appointments, and today’s appointments.
- Manage doctors, patients, and departments (basic CRUD).
- Activate/deactivate doctors instead of deleting them.
- View all appointments across the system.

### Doctor

- Dashboard showing navigation to availability, today’s appointments, week’s appointments, and patient list.
- Set availability for the next 7 days only, restricted to 08:00–17:00.
- View all appointments, or filtered views for “Today” and “This Week”.
- Update appointment status from **Scheduled** to **Completed** or **Cancelled** with confirmation prompts.
- Once an appointment is cancelled, it cannot be changed back to completed.
- Add a **single** treatment record per appointment (diagnosis, prescription, notes).
- View full history of any patient they have consulted (past appointments + treatments).

### Patient

- Self‑registration and login.
- Dashboard showing upcoming appointments as reminders.
- Search doctors by specialization/department.
- Book appointments:
  - First choose a doctor, then see only that doctor’s free slots (from availability minus already booked appointments).
  - Booking is restricted to valid slots only, preventing double‑booking.
- Reschedule appointments:
  - Same free‑slot logic as booking.
  - Allowed only while the appointment status is **Scheduled**.
- Cancel appointments only when status is **Scheduled**.
- View past and upcoming appointments with any recorded treatments.
- Edit profile (name, contact, age).

---

## Technology Stack

- **Backend**
  - Python 3
  - Flask
  - Flask‑SQLAlchemy
  - Flask‑Login
  - SQLite (built‑in Python DB)

- **Frontend**
  - HTML5
  - Jinja2 templates (via Flask)
  - Bootstrap 5 (for layout and basic styling)

- **Others**
  - Git and GitHub for version control

---



## Installation and Setup

### 1. Clone the repository
git clone https://github.com/24f2003649/hospital-management-system-mad1.git <br>
cd hospital-management-system-mad1
### 2. Create and activate a virtual environment

**Windows (PowerShell):**

python -m venv .venv<br>
.venv\Scripts\activate

**macOS / Linux:**

python3 -m venv .venv<br>
source .venv/bin/activate
You should now see `(.venv)` in your terminal prompt.

### 3. Install dependencies

pip install -r requirements.txt



The requirements file typically includes:

Flask,
Flask-Login,
Flask-SQLAlchemy,
Werkzeug

## Configuration

For a simple MAD1 project you can keep configuration minimal.

Create a `.env` or use environment variables (optional), for example:

FLASK_APP=run.py<br>
FLASK_ENV=development<br>
SECRET_KEY=some-secret-key



Alternatively, hard‑code a simple `SECRET_KEY` and SQLite URI inside `config.py` or `app/__init__.py` for local use.

Example SQLite URI:

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///hospital.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

## Database Initialization and Seeding

Typically, the app factory in `app/__init__.py` will:

- Create all tables on first run.
- Seed one admin user and some demo data (departments, doctors, sample patients, sample appointments).

## Running the Application

From the project root (with the virtual environment active):

### Option 1: Using `flask run`

Set the FLASK_APP variable (only once per environment):

Windows (PowerShell)<br>
$env:FLASK_APP = "run.py"

macOS / Linux<br>
export FLASK_APP=run.py



Then run:<br>
flask run

### Option 2: Directly with Python

If your entry file is `run.py`:

python run.py


By default, the app runs at:

http://127.0.0.1:5000/


Open this URL in your browser.

---

## Default Demo Credentials

Adjust these to match your seeding logic.

- **Admin**
  - Email: `admin@example.com`
  - Password: `admin123`


Use the admin account first to explore dashboards and verify that basic data (departments, doctors, availability, sample appointments) has been seeded correctly.

---

## How to Use (Quick Walkthrough)

1. **Login as Admin**
   - View summary cards on the dashboard.
   - Manage doctors, patients, and departments.
   - See all appointments across the system.

2. **Login as Doctor**
   - Set availability for the next 7 days (08:00–17:00).
   - View “Today” and “This Week” appointments.
   - Update status to Completed/Cancelled (with confirmation).
   - Add treatment for a completed appointment and view patient history.

3. **Login as Patient**
   - Search for doctors by specialization.
   - Book an appointment:
     - Select a doctor → view available slots → choose a slot.
   - Reschedule or cancel only if the appointment is still Scheduled.
   - View upcoming and past appointments and any treatments added.

---

## Notes and Limitations

- Passwords are stored as hashes but there is no advanced security (no email verification, no rate limiting).
- No external APIs or complex JavaScript frameworks are used; the focus is on Flask, SQLite and simple Bootstrap-based templates.

---

repeated commits for completing the commit milestones

