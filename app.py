# app.py
import os
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, Clinic, Patient
from dotenv import load_dotenv
import secrets
from sqlalchemy import func

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') or 'devkey'
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL') or 'sqlite:///dental.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# -- Utility helpers --
def generate_clinic_code(next_num):
    return f"CLINIC{next_num:04d}"

def generate_login_id(name, next_num):
    prefix = ''.join([c for c in name.upper() if c.isalpha()])[:4] or "CL"
    return f"{prefix}{next_num:03d}"

def generate_password():
    return secrets.token_urlsafe(6)  # short random password

def generate_patient_code(clinic_code, count_for_clinic):
    return f"{clinic_code}-P{count_for_clinic:04d}"

def calculate_age(dob):
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

# -- Routes --
@app.before_request
def create_tables():
    db.create_all()

@app.route('/')
def index():
    # Simple landing: list clinics (admin view)
    clinics = Clinic.query.order_by(Clinic.created_at.desc()).all()
    return render_template('base.html', clinics=clinics)

@app.route('/register_clinic', methods=['GET', 'POST'])
def register_clinic():
    if request.method == 'POST':
        name = request.form['name'].strip()
        location = request.form.get('location','').strip()
        incharge = request.form.get('incharge','').strip()

        # compute next numbers for clinic code and login id
        total = db.session.query(func.count(Clinic.id)).scalar() or 0
        next_num = total + 1
        clinic_code = generate_clinic_code(next_num)
        login_id = generate_login_id(name, next_num)
        password = generate_password()
        pw_hash = generate_password_hash(password)

        clinic = Clinic(
            clinic_code=clinic_code,
            name=name,
            location=location,
            incharge=incharge,
            login_id=login_id,
            password_hash=pw_hash
        )
        db.session.add(clinic)
        db.session.commit()

        # Show clinic_code, login_id and password to user once
        return render_template('clinic_registered.html',
                               clinic_code=clinic_code,
                               login_id=login_id,
                               password=password,
                               name=name)
    return render_template('register_clinic.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_id = request.form['login_id'].strip()
        password = request.form['password'].strip()
        clinic = Clinic.query.filter_by(login_id=login_id).first()
        if clinic and check_password_hash(clinic.password_hash, password):
            session['clinic_id'] = clinic.id
            session['clinic_code'] = clinic.clinic_code
            session['clinic_name'] = clinic.name
            flash('Logged in successfully.', 'success')
            return redirect(url_for('add_patient'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out', 'info')
    return redirect(url_for('index'))

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('clinic_id'):
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/add_patient', methods=['GET', 'POST'])
@login_required
def add_patient():
    if request.method == 'POST':
        clinic_id = session['clinic_id']
        name = request.form['name'].strip()
        sex = request.form.get('sex')
        dob_str = request.form.get('dob')
        treatment_type = request.form.get('treatment_type')
        mobile = request.form.get('mobile_number')

        dob = None
        if dob_str:
            dob = datetime.strptime(dob_str, '%Y-%m-%d').date()

        # count existing patients for this clinic to generate patient code
        count = Patient.query.filter_by(clinic_id=clinic_id).count() or 0
        count_for_clinic = count + 1
        clinic = Clinic.query.get(clinic_id)
        patient_code = generate_patient_code(clinic.clinic_code, count_for_clinic)
        age = calculate_age(dob)

        patient = Patient(
            patient_code=patient_code,
            clinic_id=clinic_id,
            name=name,
            sex=sex,
            dob=dob,
            age=age,
            treatment_type=treatment_type,
            mobile_number=mobile
        )
        db.session.add(patient)
        db.session.commit()
        flash(f'Patient {name} added with ID {patient_code}', 'success')
        return redirect(url_for('patients'))
    return render_template('add_patient.html')

@app.route('/patients')
@login_required
def patients():
    clinic_id = session['clinic_id']
    patients = Patient.query.filter_by(clinic_id=clinic_id).order_by(Patient.created_at.desc()).all()
    return render_template('patients.html', patients=patients)

# Simple route to export clinic data CSV
@app.route('/export_csv')
@login_required
def export_csv():
    import csv
    from flask import Response
    clinic_id = session['clinic_id']
    patients = Patient.query.filter_by(clinic_id=clinic_id).all()
    def generate():
        data = csv.writer()
    # for brevity we return a simple CSV response
    import io
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['patient_code','name','sex','dob','age','treatment_type','mobile_number','created_at'])
    for p in patients:
        cw.writerow([p.patient_code, p.name, p.sex, p.dob, p.age, p.treatment_type, p.mobile_number, p.created_at])
    response = Response(si.getvalue(), mimetype='text/csv')
    response.headers["Content-Disposition"] = f"attachment; filename={session['clinic_code']}_patients.csv"
    return response

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=8000)