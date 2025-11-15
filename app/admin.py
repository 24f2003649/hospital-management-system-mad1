from flask import Blueprint, render_template, request, redirect, url_for, flash
from .utils import role_required
from .models import Department, Doctor, User , Patient, Appointment
from . import db

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# List + search departments
@admin_bp.route('/departments')
@role_required('admin')
def departments_list():
    q = request.args.get('q', '').strip()
    query = Department.query
    if q:
        query = query.filter(Department.name.ilike(f'%{q}%'))  # case-insensitive LIKE
    departments = query.order_by(Department.name.asc()).all()

    # Optional: compute doctors_registered as a simple count per department
    counts = {}
    for d in departments:
        counts[d.id] = Doctor.query.filter_by(department_id=d.id).count()
    return render_template('admin/departments_list.html', departments=departments, counts=counts, q=q)

# Create department
@admin_bp.route('/departments/new', methods=['GET', 'POST'])
@role_required('admin')
def departments_new():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        if not name:
            flash('Name is required.')
            return render_template('admin/department_form.html', mode='new')
        if Department.query.filter_by(name=name).first():
            flash('Department name must be unique.')
            return render_template('admin/department_form.html', mode='new', name=name, description=description)
        d = Department(name=name, description=description)
        db.session.add(d)
        db.session.commit()
        flash('Department created.')
        return redirect(url_for('admin.departments_list'))
    return render_template('admin/department_form.html', mode='new')

# Edit department
@admin_bp.route('/departments/<int:dept_id>/edit', methods=['GET', 'POST'])
@role_required('admin')
def departments_edit(dept_id):
    d = Department.query.get_or_404(dept_id)
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        if not name:
            flash('Name is required.')
            return render_template('admin/department_form.html', mode='edit', dept=d)
        # Ensure uniqueness if name changed
        existing = Department.query.filter(Department.id != d.id, Department.name == name).first()
        if existing:
            flash('Another department with this name already exists.')
            return render_template('admin/department_form.html', mode='edit', dept=d)
        d.name = name
        d.description = description
        db.session.commit()
        flash('Department updated.')
        return redirect(url_for('admin.departments_list'))
    return render_template('admin/department_form.html', mode='edit', dept=d)

# Delete department (simple confirm)
@admin_bp.route('/departments/<int:dept_id>/delete', methods=['POST'])
@role_required('admin')
def departments_delete(dept_id):
    d = Department.query.get_or_404(dept_id)
    db.session.delete(d)
    db.session.commit()
    flash('Department deleted.')
    return redirect(url_for('admin.departments_list'))

@admin_bp.route('/doctors')
@role_required('admin')
def doctors_list():
    q = request.args.get('q', '').strip()
    query = Doctor.query
    if q:
        query = query.filter(Doctor.name.ilike(f'%{q}%'))
    doctors = query.order_by(Doctor.name.asc()).all()
    departments = {d.id: d.name for d in Department.query.all()}
    return render_template('admin/doctors_list.html', doctors=doctors, departments=departments, q=q)

@admin_bp.route('/doctors/new', methods=['GET', 'POST'])
@role_required('admin')
def doctors_new():
    departments = Department.query.order_by(Department.name).all()
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        specialization = request.form.get('specialization', '').strip()
        department_id = request.form.get('department_id')
        # 1. Ensure unique email
        if User.query.filter_by(email=email).first():
            flash('Email already exists.')
            return render_template('admin/doctor_form.html', departments=departments, mode='new')
        # 2. Create User record
        user = User(email=email, role='doctor')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        # 3. Create Doctor record, link User via user_id
        doctor = Doctor(name=name, specialization=specialization, department_id=department_id, is_active=True, user_id=user.id)
        db.session.add(doctor)
        db.session.commit()
        flash('Doctor created.')
        return redirect(url_for('admin.doctors_list'))
    return render_template('admin/doctor_form.html', departments=departments, mode='new')

@admin_bp.route('/doctors/<int:doctor_id>/edit', methods=['GET', 'POST'])
@role_required('admin')
def doctors_edit(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    departments = Department.query.order_by(Department.name).all()
    if request.method == 'POST':
        doctor.name = request.form.get('name', '').strip()
        doctor.specialization = request.form.get('specialization', '').strip()
        doctor.department_id = request.form.get('department_id')
        db.session.commit()
        flash('Doctor updated.')
        return redirect(url_for('admin.doctors_list'))
    return render_template('admin/doctor_form.html', doctor=doctor, departments=departments, mode='edit')


@admin_bp.route('/doctors/<int:doctor_id>/toggle', methods=['POST'])
@role_required('admin')
def doctors_toggle(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.is_active = not doctor.is_active
    db.session.commit()
    status = 'activated' if doctor.is_active else 'deactivated'
    flash(f'Doctor {status}.')
    return redirect(url_for('admin.doctors_list'))


@admin_bp.route('/doctors/<int:doctor_id>/delete', methods=['POST'])
@role_required('admin')
def doctors_delete(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    user = User.query.get(doctor.user_id)
    db.session.delete(doctor)
    if user:
        db.session.delete(user)
    db.session.commit()
    flash('Doctor deleted.')
    return redirect(url_for('admin.doctors_list'))

@admin_bp.route('/patients')
@role_required('admin')
def patients_list():
    patients = Patient.query.order_by(Patient.name).all()
    return render_template('admin/patients_list.html', patients=patients)

@admin_bp.route('/appointments')
@role_required('admin')
def appointments_list():
    appts = Appointment.query.order_by(Appointment.date, Appointment.time).all()
    return render_template('admin/appointments_list.html', appts=appts)


