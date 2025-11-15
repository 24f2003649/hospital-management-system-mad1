from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from .utils import role_required
from .models import Doctor, Availability, Appointment, Treatment
from . import db
from sqlalchemy.exc import IntegrityError
from datetime import date, datetime

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

def get_free_slots_for_doctor(doctor_id):
    """Return list of free slots for this doctor from today onward."""
    today = date.today()
    slots = []
    # All future availability of this doctor
    for avail in Availability.query.filter(
        Availability.doctor_id == doctor_id,
        Availability.date >= today
    ).order_by(Availability.date, Availability.time).all():
        taken = Appointment.query.filter_by(
            doctor_id=doctor_id,
            date=avail.date,
            time=avail.time
        ).count()
        if not taken:
            slots.append({
                'doctor_id': doctor_id,
                'date': avail.date,
                'time': avail.time
            })
    return slots


@patient_bp.route('/search', methods=['GET'])
@role_required('patient')
def search_doctors():
    spec = request.args.get('spec', '')
    query = Doctor.query.filter_by(is_active=True)
    if spec:
        query = query.filter(Doctor.specialization.ilike(f'%{spec}%'))
    doctors = query.order_by(Doctor.name).all()
    return render_template('patient/search.html', doctors=doctors, spec=spec)

from datetime import datetime, date
from sqlalchemy.exc import IntegrityError

@patient_bp.route('/book', methods=['GET', 'POST'])
@role_required('patient')
def book_appointment():
    if request.method == 'POST':
        # Patient chooses a specific free slot from a dropdown: "doctor_id|YYYY-MM-DD|HH:MM"
        slot_value = request.form.get('slot')
        if not slot_value:
            flash('Please pick a time slot.')
            return redirect(url_for('patient.book_appointment'))

        doctor_id_str, d_str, t_str = slot_value.split('|')

        doctor_id = int(doctor_id_str)
        d_obj = datetime.strptime(d_str.strip(), '%Y-%m-%d').date()
        # Now we expect HH:MM (no seconds) from the template
        t_obj = datetime.strptime(t_str.strip(), '%H:%M').time()

        appt = Appointment(
            patient_id=current_user.patient_profile.id,
            doctor_id=doctor_id,
            date=d_obj,
            time=t_obj,
            status='Scheduled'
        )
        db.session.add(appt)
        try:
            db.session.commit()
            flash('Appointment booked!')
        except IntegrityError:
            db.session.rollback()
            flash('Slot already taken, please pick another.')
        return redirect(url_for('patient.book_appointment'))

    # GET: show form
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.name).all()

    # If a doctor is chosen (?doctor_id=...), show that doctor’s free slots
    selected_doctor_id = request.args.get('doctor_id', type=int)
    today = date.today()
    free_slots = []

    if selected_doctor_id:
        doc = Doctor.query.get(selected_doctor_id)
        if doc and doc.is_active:
            for avail in Availability.query.filter(
                Availability.doctor_id == doc.id,
                Availability.date >= today
            ).order_by(Availability.date, Availability.time).all():
                taken = Appointment.query.filter_by(
                    doctor_id=doc.id,
                    date=avail.date,
                    time=avail.time
                ).count()
                if not taken:
                    free_slots.append({
                        'doctor_id': doc.id,
                        'doctor_name': doc.name,
                        'date': avail.date,
                        'time': avail.time
                    })

    return render_template(
        'patient/book.html',
        doctors=doctors,
        free_slots=free_slots,
        selected_doctor_id=selected_doctor_id
    )


@patient_bp.route('/appointments', methods=['GET'])
@role_required('patient')
def my_appointments():
    appts = Appointment.query.filter_by(patient_id=current_user.patient_profile.id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    # Get treatments per appointment
    treatments = {t.appointment_id: t for t in Treatment.query.filter(Treatment.appointment_id.in_([a.id for a in appts])).all()}
    return render_template('patient/appointments.html', appts=appts, treatments=treatments)



@patient_bp.route('/appointments/<int:appt_id>/edit', methods=['GET', 'POST'])
@role_required('patient')
def edit_appointment(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    if appt.patient_id != current_user.patient_profile.id:
        flash('Not authorized.')
        return redirect(url_for('patient.my_appointments'))

    doctor_id = appt.doctor_id
    today = date.today()

    if request.method == 'POST':
        slot_value = request.form.get('slot')  # "doctor_id|YYYY-MM-DD|HH:MM"
        if not slot_value:
            flash('Please select a slot.')
            return redirect(url_for('patient.edit_appointment', appt_id=appt.id))

        doc_id_str, d_str, t_str = slot_value.split('|')
        # ensure we are rescheduling with same doctor
        if int(doc_id_str) != doctor_id:
            flash('Invalid doctor selection.')
            return redirect(url_for('patient.edit_appointment', appt_id=appt.id))

        new_date = datetime.strptime(d_str, '%Y-%m-%d').date()
        new_time = datetime.strptime(t_str, '%H:%M:%S').time()

        appt.date = new_date
        appt.time = new_time
        try:
            db.session.commit()
            flash('Appointment rescheduled!')
        except IntegrityError:
            db.session.rollback()
            flash('That slot is already taken, please choose another.')
        return redirect(url_for('patient.my_appointments'))

    # GET: build list of selectable slots
    free_slots = get_free_slots_for_doctor(doctor_id)

    # Also include current appointment slot as an option (even if in the past or outside free list)
    current_slot = {
        'doctor_id': doctor_id,
        'date': appt.date,
        'time': appt.time
    }
    # If the current slot isn’t in free_slots, append it
    if not any(s['date'] == appt.date and s['time'] == appt.time for s in free_slots):
        free_slots.insert(0, current_slot)  # put current slot at top

    return render_template(
        'patient/reschedule.html',
        appt=appt,
        free_slots=free_slots
    )

@patient_bp.route('/appointments/<int:appt_id>/cancel', methods=['POST'])
@role_required('patient')
def cancel_appointment(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    if appt.patient_id != current_user.patient_profile.id:
        flash('Not authorized.')
        return redirect(url_for('patient.my_appointments'))
    appt.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled.')
    return redirect(url_for('patient.my_appointments'))



@patient_bp.route('/dashboard')
@role_required('patient')
def patient_dashboard():
    # Only appointments in the future or today, not cancelled
    upcoming = Appointment.query.filter_by(
        patient_id=current_user.patient_profile.id,
        status='Scheduled'
    ).filter(
        Appointment.date >= date.today()
    ).order_by(Appointment.date, Appointment.time).all()
    return render_template('patient/dashboard.html', upcoming=upcoming)

@patient_bp.route('/profile', methods=['GET', 'POST'])
@role_required('patient')
def edit_profile():
    patient = current_user.patient_profile
    if request.method == 'POST':
        patient.name = request.form.get('name')
        patient.age = request.form.get('age')
        patient.contact = request.form.get('contact')
        db.session.commit()
        flash('Profile updated!')
        return redirect(url_for('patient.edit_profile'))
    return render_template('patient/profile.html', patient=patient)


