# models.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Clinic(db.Model):
    __tablename__ = "clinics"
    id = db.Column(db.Integer, primary_key=True)
    clinic_code = db.Column(db.String(20), unique=True, nullable=False)  # e.g., CLINIC001
    name = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(200))
    incharge = db.Column(db.String(200))
    login_id = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    patients = db.relationship("Patient", backref="clinic", lazy=True)

class Patient(db.Model):
    __tablename__ = "patients"
    id = db.Column(db.Integer, primary_key=True)
    patient_code = db.Column(db.String(50), unique=True, nullable=False)  # e.g., CLINIC001-P0001
    clinic_id = db.Column(db.Integer, db.ForeignKey("clinics.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    sex = db.Column(db.String(20))
    dob = db.Column(db.Date)
    age = db.Column(db.Integer)
    treatment_type = db.Column(db.String(100))
    mobile_number = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
