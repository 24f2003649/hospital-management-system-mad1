from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required
from .models import User, Patient
from . import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        contact = request.form.get('contact')
        age = request.form.get('age')

        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email address already exists.')
            return redirect(url_for('auth.register'))

        new_user = User(email=email, role='patient')
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()  #commiting to get new_user.id

        new_patient = Patient(
            name=name,
            contact=contact,
            age=age,
            user_id=new_user.id
        )
        db.session.add(new_patient)
        db.session.commit()

        flash('Registration successful! Please log in.')
        return redirect(url_for('auth.login'))

    return render_template('register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Please check your login details and try again.')
            return render_template('login.html')

        login_user(user)

        next_url = request.args.get('next')
        if next_url:
            return redirect(next_url)

        if user.role == 'admin':
            return redirect(url_for('main.admin_dashboard'))
        elif user.role == 'doctor':
            return redirect(url_for('doctor.doctor_dashboard'))
        else:  # patient
            return redirect(url_for('patient.patient_dashboard'))

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.home'))
