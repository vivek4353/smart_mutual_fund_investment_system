from extensions import db
from app import app

with app.app_context():
    # Add missing columns to users table
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN dob DATE'))
        print('Added dob column')
    except:
        print('dob column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN gender VARCHAR(20)'))
        print('Added gender column')
    except:
        print('gender column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN aadhaar_number VARCHAR(20)'))
        print('Added aadhaar_number column')
    except:
        print('aadhaar_number column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN bank_name VARCHAR(100)'))
        print('Added bank_name column')
    except:
        print('bank_name column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN account_number VARCHAR(30)'))
        print('Added account_number column')
    except:
        print('account_number column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN ifsc_code VARCHAR(20)'))
        print('Added ifsc_code column')
    except:
        print('ifsc_code column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN account_type VARCHAR(20)'))
        print('Added account_type column')
    except:
        print('account_type column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN profile_image VARCHAR(255)'))
        print('Added profile_image column')
    except:
        print('profile_image column may already exist')
    
    try:
        db.session.execute(db.text('ALTER TABLE users ADD COLUMN occupation VARCHAR(50)'))
        print('Added occupation column')
    except:
        print('occupation column may already exist')
    
    db.session.commit()
    print('Database migration completed successfully!')
