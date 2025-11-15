from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from .utils import role_required
from .models import Availability, Treatment, Appointment, Patient
from . import db
from datetime import date, timedelta,datetime,time as dtime

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

@doctor_bp.route('/dashboard')
@role_required('doctor')
def doctor_dashboard():
    return render_template('doctor/dashboard.html')

from datetime import datetime, date, time as dtime, timedelta

@doctor_bp.route('/availability', methods=['GET', 'POST'])
@role_required('doctor')
def set_availability():
    today = date.today()
    max_day = today + timedelta(days=7)  # limit to next 7 days
    start_time = dtime(8, 0)   # 08:00
    end_time = dtime(17, 0)    # 17:00

    if request.method == 'POST':
        dates = request.form.getlist('date')
        times = request.form.getlist('time')

        added_any = False

        for d_str, t_str in zip(dates, times):
            if not d_str or not t_str:
                continue

            # Convert form strings to date/time
            d_obj = datetime.strptime(d_str, '%Y-%m-%d').date()
            t_obj = datetime.strptime(t_str, '%H:%M').time()

            # Rule 1: date must be today or later
            if d_obj < today:
                continue

            # Rule 2: date must not be more than 7 days from today
            if d_obj > max_day:
                continue

            # Rule 3: time must be between 08:00 and 17:00
            if t_obj < start_time or t_obj > end_time:
                continue

            # Prevent duplicate slots
            exists = Availability.query.filter_by(
                doctor_id=current_user.doctor_profile.id,
                date=d_obj,
                time=t_obj
            ).first()
            if not exists:
                avail = Availability(
                    doctor_id=current_user.doctor_profile.id,
                    date=d_obj,
                    time=t_obj
                )
                db.session.add(avail)
                added_any = True

        if added_any:
            db.session.commit()
            flash('Availability updated.')
        else:
            flash('No valid slots were added. Use dates from today up to the next 7 days, and times between 08:00 and 17:00.')

        return redirect(url_for('doctor.set_availability'))

    # GET: show only current and upcoming slots within the 7‑day window
    slots = Availability.query.filter(
        Availability.doctor_id == current_user.doctor_profile.id,
        Availability.date >= today,
        Availability.date <= max_day
    ).order_by(Availability.date, Availability.time).all()

    today_str = today.strftime('%Y-%m-%d')
    max_day_str = max_day.strftime('%Y-%m-%d')

    return render_template(
        'doctor/availability.html',
        slots=slots,
        today_str=today_str,
        max_day_str=max_day_str
    )



@doctor_bp.route('/appointments')
@role_required('doctor')
def doctor_appointments():
    appts = Appointment.query.filter_by(
        doctor_id=current_user.doctor_profile.id
    ).order_by(Appointment.date, Appointment.time).all()

    # Map appointment_id -> treatment
    treatments = {t.appointment_id: t for t in Treatment.query.filter(
        Treatment.appointment_id.in_([a.id for a in appts])
    ).all()}

    return render_template('doctor/appointments.html', appts=appts, treatments=treatments)


@doctor_bp.route('/appointments/<int:appt_id>/status', methods=['POST'])
@role_required('doctor')
def set_appointment_status(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    new_status = request.form.get('status')  # 'Completed' or 'Cancelled'

    # If already cancelled, do not change
    if appt.status == 'Cancelled':
        flash('This appointment is already cancelled and cannot be changed.')
        return redirect(url_for('doctor.week_appointments'))

    # Only allow valid transitions from Scheduled
    if appt.status == 'Scheduled' and new_status in ['Completed', 'Cancelled']:
        appt.status = new_status
        db.session.commit()
        flash(f'Status updated to {new_status}.')
    else:
        flash('Invalid status change.')

    return redirect(url_for('doctor.week_appointments'))


@doctor_bp.route('/appointments/<int:appt_id>/treatment', methods=['GET', 'POST'])
@role_required('doctor')
def add_treatment(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    existing = Treatment.query.filter_by(appointment_id=appt.id).first()

    # If treatment already exists, do not allow another
    if existing:
        flash('Treatment is already recorded for this appointment.')
        return redirect(url_for('doctor.doctor_appointments'))

    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        notes = request.form.get('notes')
        treatment = Treatment(
            appointment_id=appt.id,
            diagnosis=diagnosis,
            prescription=prescription,
            notes=notes
        )
        db.session.add(treatment)
        db.session.commit()
        flash('Treatment saved.')
        return redirect(url_for('doctor.doctor_appointments'))

    return render_template('doctor/treatment_form.html', appt=appt)


@doctor_bp.route('/appointments/today')
@role_required('doctor')
def today_appointments():
    today = date.today()
    appts = Appointment.query.filter_by(
        doctor_id=current_user.doctor_profile.id,
        date=today
    ).order_by(Appointment.time).all()
    return render_template('doctor/appointments.html', appts=appts, title='Today\'s Appointments')


@doctor_bp.route('/appointments/week')
@role_required('doctor')
def week_appointments():
    today = date.today()
    week_later = today + timedelta(days=7)
    appts = Appointment.query.filter(
        Appointment.doctor_id == current_user.doctor_profile.id,
        Appointment.date >= today,
        Appointment.date <= week_later
    ).order_by(Appointment.date, Appointment.time).all()
    return render_template('doctor/appointments.html', appts=appts, title='This Week\'s Appointments')


@doctor_bp.route('/patients')
@role_required('doctor')
def doctor_patients():
    # All appointments for this doctor
    appts = Appointment.query.filter_by(
        doctor_id=current_user.doctor_profile.id
    ).all()

    # Collect unique patient_ids
    patient_ids = sorted({a.patient_id for a in appts})

    # Load those patients
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).order_by(Patient.name).all()

    return render_template('doctor/patients.html', patients=patients)

@doctor_bp.route('/patients/<int:patient_id>/history')
@role_required('doctor')
def patient_history(patient_id):
    # Safety: patient must be one this doctor has actually seen
    doctor_id = current_user.doctor_profile.id

    patient = Patient.query.get_or_404(patient_id)

    # All appointments between this doctor and this patient
    appts = Appointment.query.filter_by(
        doctor_id=doctor_id,
        patient_id=patient_id
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).all()

    # Map appointment_id -> treatment (if any)
    treatments = {
        t.appointment_id: t
        for t in Treatment.query.filter(
            Treatment.appointment_id.in_([a.id for a in appts])
        ).all()
    }

    return render_template(
        'doctor/patient_history.html',
        patient=patient,
        appts=appts,
        treatments=treatments
    )
