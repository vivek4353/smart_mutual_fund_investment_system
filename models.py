from extensions import db
from datetime import datetime



# User Model
class User(db.Model):
    __tablename__ = 'users'
    
    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    mobile = db.Column(db.String(20), unique=True, nullable=False)
    pan_number = db.Column(db.String(20), unique=True, nullable=False)
    address = db.Column(db.Text)
    city = db.Column(db.String(50))
    state = db.Column(db.String(50))
    pin_code = db.Column(db.String(10))
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(255), nullable=False)
    registration_date = db.Column(db.DateTime, default=datetime.now)
    kyc_status = db.Column(db.String(20), default='Pending')
    account_status = db.Column(db.String(20), default='Active')
    last_login = db.Column(db.DateTime)
    
    # Additional profile fields
    dob = db.Column(db.Date)
    gender = db.Column(db.String(20))
    occupation = db.Column(db.String(50))
    aadhaar_number = db.Column(db.String(20))
    bank_name = db.Column(db.String(100))
    profile_image = db.Column(db.String(255))
    account_number = db.Column(db.String(30))
    ifsc_code = db.Column(db.String(20))
    account_type = db.Column(db.String(20))
    
    # Relationships
    investments = db.relationship('Investment', backref='user', lazy=True)
    transactions = db.relationship('Transaction', backref='user', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True)

# Admin Model
class Admin(db.Model):
    __tablename__ = 'admins'
    
    admin_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    mobile = db.Column(db.String(20))
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100))
    role = db.Column(db.String(50), default='Admin')
    status = db.Column(db.String(20), default='Active')
    last_login = db.Column(db.DateTime)

# Fund Model
class Fund(db.Model):
    __tablename__ = 'funds'
    
    fund_id = db.Column(db.Integer, primary_key=True)
    fund_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)
    nav = db.Column(db.Float, nullable=False)
    return_1yr = db.Column(db.Float)
    return_3yr = db.Column(db.Float)
    expense_ratio = db.Column(db.Float)
    min_investment = db.Column(db.Float, nullable=False)
    fund_manager = db.Column(db.String(100))
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='Active')
    created_date = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    investments = db.relationship('Investment', backref='fund', lazy=True)
    transactions = db.relationship('Transaction', backref='fund', lazy=True)
    nav_history = db.relationship('NAVHistory', backref='fund', lazy=True)

# Investment Model
class Investment(db.Model):
    __tablename__ = 'investments'
    
    invest_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    fund_id = db.Column(db.Integer, db.ForeignKey('funds.fund_id'), nullable=False)
    units = db.Column(db.Float, nullable=False)
    invested_amount = db.Column(db.Float, nullable=False)
    nav_at_purchase = db.Column(db.Float, nullable=False)
    purchase_date = db.Column(db.DateTime, default=datetime.now)
    
    @property
    def avg_nav(self):
        """Returns the average NAV at which units were purchased"""
        return self.nav_at_purchase
    
    @property
    def current_value(self):
        """Returns the current value of the investment"""
        return self.units * self.fund.nav if self.fund else 0
    
    @property
    def profit_loss(self):
        """Returns the profit/loss of the investment"""
        return self.current_value - self.invested_amount
    
    @property
    def investment_id(self):
        """Returns the investment ID (alias for invest_id)"""
        return self.invest_id

# Transaction Model
class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    transaction_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    fund_id = db.Column(db.Integer, db.ForeignKey('funds.fund_id'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # Buy, Redeem
    investment_type = db.Column(db.String(20))  # Lump Sum, SIP
    amount = db.Column(db.Float, nullable=False)
    units = db.Column(db.Float)
    nav = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50))
    reference_id = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Pending')  # Success, Failed, Pending
    date_time = db.Column(db.DateTime, default=datetime.now)

# OTP Model
class OTP(db.Model):
    __tablename__ = 'otps'
    
    otp_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    mobile = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    otp_code = db.Column(db.String(6), nullable=False)
    expiry_time = db.Column(db.DateTime, nullable=False)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

# NAV History Model
class NAVHistory(db.Model):
    __tablename__ = 'nav_history'
    
    nav_id = db.Column(db.Integer, primary_key=True)
    fund_id = db.Column(db.Integer, db.ForeignKey('funds.fund_id'), nullable=False)
    nav_value = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.now)

# Notification Model
class Notification(db.Model):
    __tablename__ = 'notifications'
    
    notification_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.admin_id'))
    type = db.Column(db.String(50))  # Investment, Redemption, System, User
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    priority = db.Column(db.String(20), default='Low')  # Low, Medium, High
    status = db.Column(db.String(20), default='Unread')  # Read, Unread
    created_at = db.Column(db.DateTime, default=datetime.now)

# Admin Logs Model
class AdminLog(db.Model):
    __tablename__ = 'admin_logs'
    
    log_id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.admin_id'))
    action = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    date_time = db.Column(db.DateTime, default=datetime.now)

# Report Model
class Report(db.Model):
    __tablename__ = 'reports'
    
    report_id = db.Column(db.Integer, primary_key=True)
    report_name = db.Column(db.String(200), nullable=False)
    report_type = db.Column(db.String(50), nullable=False)  # financial, user, transaction, investment, compliance
    report_format = db.Column(db.String(20), nullable=False)  # PDF, Excel, CSV, JSON
    generated_by = db.Column(db.Integer, db.ForeignKey('admins.admin_id'))
    date_range_from = db.Column(db.DateTime)
    date_range_to = db.Column(db.DateTime)
    file_path = db.Column(db.String(500))
    status = db.Column(db.String(20), default='Generated')  # Generated, Scheduled, Processing, Failed
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship
    admin = db.relationship('Admin', backref='reports')

# Scheduled Report Model
class ScheduledReport(db.Model):
    __tablename__ = 'scheduled_reports'
    
    schedule_id = db.Column(db.Integer, primary_key=True)
    schedule_name = db.Column(db.String(200), nullable=False)
    report_type = db.Column(db.String(50), nullable=False)
    frequency = db.Column(db.String(20), nullable=False)  # daily, weekly, monthly, quarterly
    schedule_time = db.Column(db.Time)
    format = db.Column(db.String(20), default='PDF')
    created_by = db.Column(db.Integer, db.ForeignKey('admins.admin_id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    last_run = db.Column(db.DateTime)
    next_run = db.Column(db.DateTime)
    
    # Relationship
    admin = db.relationship('Admin', backref='scheduled_reports')
