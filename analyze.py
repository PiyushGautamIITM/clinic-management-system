# analyze.py
import pandas as pd
import sqlite3
from matplotlib import pyplot as plt
from datetime import datetime

DB = "dental.db"

def load_data():
    conn = sqlite3.connect(DB)
    clinics = pd.read_sql_query("SELECT id, clinic_code, name, location FROM clinics", conn)
    patients = pd.read_sql_query("SELECT * FROM patients", conn, parse_dates=['created_at','dob'])
    conn.close()
    return clinics, patients

def top_clinics_by_patients(clinics, patients, top_n=10):
    counts = patients.groupby('clinic_id').size().reset_index(name='count')
    counts = counts.merge(clinics, left_on='clinic_id', right_on='id', how='left')
    counts = counts.sort_values('count', ascending=False).head(top_n)
    print("Top clinics by patient count:\n", counts[['clinic_code','name','count']])
    # plot
    plt.figure()
    plt.bar(counts['clinic_code'], counts['count'])
    plt.title('Top Clinics by Patient Count')
    plt.xlabel('Clinic Code')
    plt.ylabel('Patients')
    plt.tight_layout()
    plt.savefig('top_clinics.png')
    print('Saved top_clinics.png')

def treatment_distribution(patients):
    t = patients['treatment_type'].value_counts()
    print("\nTreatment counts:\n", t)
    plt.figure()
    t.plot(kind='bar')
    plt.title('Treatment Type Distribution')
    plt.tight_layout()
    plt.savefig('treatments.png')
    print('Saved treatments.png')

def age_distribution(patients):
    patients['age'] = patients['age'].astype('float')
    plt.figure()
    patients['age'].dropna().plot(kind='hist', bins=10)
    plt.title('Age Distribution')
    plt.xlabel('Age')
    plt.tight_layout()
    plt.savefig('age_dist.png')
    print('Saved age_dist.png')

def monthly_trend(patients):
    patients['created_at'] = pd.to_datetime(patients['created_at'])
    patients['month'] = patients['created_at'].dt.to_period('M')
    monthly = patients.groupby('month').size().reset_index(name='count')
    monthly['month'] = monthly['month'].astype(str)
    plt.figure()
    plt.plot(monthly['month'], monthly['count'], marker='o')
    plt.xticks(rotation=45)
    plt.title('Monthly Patient Trend')
    plt.tight_layout()
    plt.savefig('monthly_trend.png')
    print('Saved monthly_trend.png')

if __name__ == "__main__":
    clinics, patients = load_data()
    if patients.empty:
        print("No patients found. Add some patients first in the app.")
    else:
        top_clinics_by_patients(clinics, patients)
        treatment_distribution(patients)
        age_distribution(patients)
        monthly_trend(patients)
        print("Analysis complete. Check generated PNG files.")
