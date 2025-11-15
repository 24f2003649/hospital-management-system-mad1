from datetime import date
from flask import Blueprint, render_template
from .models import Appointment, Doctor, Patient
from .utils import role_required

main_bp = Blueprint('main', __name__,template_folder='templates')

@main_bp.route('/')
def home():
    return render_template('home.html')

@main_bp.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    doctor_count = Doctor.query.count()
    patient_count = Patient.query.count()
    appt_count = Appointment.query.count()
    todays_appts = Appointment.query.filter_by(date=date.today()).count()
    return render_template('admin/dashboard.html',
        doctor_count=doctor_count,
        patient_count=patient_count,
        appt_count=appt_count,
        todays_appts=todays_appts)





