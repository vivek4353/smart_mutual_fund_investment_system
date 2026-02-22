
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import datetime as dt
from datetime import datetime, timedelta
import random
import string
import os



from extensions import db

app = Flask(__name__)
app.secret_key = 'mutual_fund_secret_key_2024'

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Import models
from models import *

# Create database tables
with app.app_context():
    db.create_all()

# Home Page
@app.route('/')
def home():
    funds = Fund.query.filter_by(status='Active').limit(6).all()
    return render_template('home.html', funds=funds)

# Login Page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_type = request.form.get('login_type')
        
        if login_type == 'password':
            email = request.form.get('email')
            password = request.form.get('password')
            
            user = User.query.filter_by(email=email).first()
            if user and check_password_hash(user.password, password):
                if user.account_status == 'Active':
                    session['user_id'] = user.user_id
                    session['email'] = user.email
                    session['name'] = user.full_name
                    return redirect(url_for('dashboard'))
                else:
                    flash('Your account is blocked. Please contact support.', 'error')
            else:
                flash('Invalid email or password.', 'error')
        
        elif login_type == 'otp':
            mobile = request.form.get('mobile')
            otp = request.form.get('otp')
            
            # Verify OTP
            otp_record = OTP.query.filter_by(mobile=mobile, otp_code=otp, is_verified=False).first()
            if otp_record and otp_record.expiry_time > datetime.now():
                otp_record.is_verified = True
                db.session.commit()
                
                user = User.query.filter_by(mobile=mobile).first()
                if user and user.account_status == 'Active':
                    session['user_id'] = user.user_id
                    session['email'] = user.email
                    session['name'] = user.full_name
                    return redirect(url_for('dashboard'))
                else:
                    flash('User not found or account blocked.', 'error')
            else:
                flash('Invalid or expired OTP.', 'error')
    
    return render_template('login.html')

# Send OTP
@app.route('/send_otp', methods=['POST'])
def send_otp():
    data = request.json
    mobile = data.get('mobile')
    
    # Generate 6-digit OTP
    otp_code = ''.join(random.choices(string.digits, k=6))
    
    # Delete old OTPs for this mobile
    OTP.query.filter_by(mobile=mobile, is_verified=False).delete()
    
    # Create new OTP
    expiry_time = datetime.now() + timedelta(minutes=2)
    new_otp = OTP(mobile=mobile, otp_code=otp_code, expiry_time=expiry_time)
    db.session.add(new_otp)
    db.session.commit()
    
    # For demo purposes, show OTP in console
    print(f"OTP for {mobile}: {otp_code}")
    
    return jsonify({'success': True, 'message': f'OTP sent successfully! (Demo: {otp_code})'})

# Register Page
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        mobile = request.form.get('mobile')
        pan_number = request.form.get('pan_number')
        address = request.form.get('address')
        city = request.form.get('city')
        state = request.form.get('state')
        pin_code = request.form.get('pin_code')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(mobile=mobile).first():
            flash('Mobile number already registered.', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(pan_number=pan_number).first():
            flash('PAN number already registered.', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'error')
            return redirect(url_for('register'))
        
        # OTP Verification removed
        
        # Create user
        hashed_password = generate_password_hash(password)
        new_user = User(
            full_name=full_name,
            email=email,
            mobile=mobile,
            pan_number=pan_number,
            address=address,
            city=city,
            state=state,
            pin_code=pin_code,
            username=username,
            password=hashed_password,
            kyc_status='Verified',
            account_status='Active'
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

# Dashboard Page
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    # Get investments
    investments = Investment.query.filter_by(user_id=user_id).all()
    
    total_invested = sum(inv.invested_amount for inv in investments)
    
    # Calculate current value
    current_value = 0
    equity_count = 0
    debt_count = 0
    hybrid_count = 0
    
    for inv in investments:
        fund = Fund.query.get(inv.fund_id)
        if fund:
            current_value += inv.units * fund.nav
            # Count by category
            if fund.category == 'Equity':
                equity_count += 1
            elif fund.category == 'Debt':
                debt_count += 1
            elif fund.category == 'Hybrid':
                hybrid_count += 1
    
    profit_loss = current_value - total_invested
    
    # Get recent transactions
    transactions = Transaction.query.filter_by(user_id=user_id).order_by(Transaction.date_time.desc()).limit(5).all()
    
    # Get notifications (all, not just unread)
    notifications = Notification.query.filter_by(user_id=user_id).order_by(Notification.created_at.desc()).limit(10).all()
    
    # Get last login time
    last_login = user.last_login.strftime('%Y-%m-%d %H:%M') if user.last_login else 'First Login'
    
    return render_template('dashboard.html', 
                         user=user,
                         investments=investments,
                         total_invested=total_invested,
                         current_value=current_value,
                         profit_loss=profit_loss,
                         transactions=transactions,
                         notifications=notifications,
                         equity_count=equity_count,
                         debt_count=debt_count,
                         hybrid_count=hybrid_count,
                         last_login=last_login)

# Profile Page
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_all':
            # Update user profile
            user.full_name = request.form.get('full_name')
            user.email = request.form.get('email')
            user.mobile = request.form.get('mobile')
            user.dob = request.form.get('dob')
            user.gender = request.form.get('gender')
            user.pan_number = request.form.get('pan_number')
            user.aadhaar_number = request.form.get('aadhaar_number')
            user.bank_name = request.form.get('bank_name')
            user.account_number = request.form.get('account_number')
            user.ifsc_code = request.form.get('ifsc_code')
            user.account_type = request.form.get('account_type')
            user.address = request.form.get('address')
            user.city = request.form.get('city')
            user.state = request.form.get('state')
            user.pin_code = request.form.get('pin_code')
            
            # Handle profile image upload
            if 'profile_image' in request.files:
                profile_image = request.files['profile_image']
                if profile_image.filename:
                    # Save the image
                    import os
                    from werkzeug.utils import secure_filename
                    
                    # Create uploads directory if it doesn't exist
                    upload_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads', 'profile')
                    os.makedirs(upload_folder, exist_ok=True)
                    
                    # Save file with unique name
                    filename = f"user_{user.user_id}_{secure_filename(profile_image.filename)}"
                    filepath = os.path.join(upload_folder, filename)
                    profile_image.save(filepath)
                    
                    # Update user profile image path
                    user.profile_image = f'/static/uploads/profile/{filename}'
            
            db.session.commit()
            
            # Update session
            session['name'] = user.full_name
            session['email'] = user.email
            
            return jsonify({'success': True, 'message': 'Profile updated successfully!'})
        
        elif action == 'change_password':
            current_password = request.form.get('current_password')
            new_password = request.form.get('new_password')
            
            if not check_password_hash(user.password, current_password):
                return jsonify({'success': False, 'message': 'Current password is incorrect!'})
            
            user.password = generate_password_hash(new_password)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Password changed successfully!'})
    
    # Get registration date for display
    registration_date = user.registration_date.strftime('%B %Y') if user.registration_date else 'N/A'
    
    # Add to session for dropdown display
    session['registration_date'] = registration_date
    
    return render_template('profile.html', user=user)

# Fund Selection Page
@app.route('/funds')
def funds():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Get filter parameters
    category = request.args.get('category')
    risk_level = request.args.get('risk_level')
    search = request.args.get('search')
    sort = request.args.get('sort', 'return_1yr_desc')
    
    query = Fund.query.filter_by(status='Active')
    
    if category:
        query = query.filter_by(category=category)
    if risk_level:
        query = query.filter_by(risk_level=risk_level)
    if search:
        query = query.filter(Fund.fund_name.ilike(f'%{search}%'))
    
    # Sorting
    if sort == 'return_1yr_desc':
        query = query.order_by(Fund.return_1yr.desc())
    elif sort == 'return_1yr_asc':
        query = query.order_by(Fund.return_1yr.asc())
    elif sort == 'nav_asc':
        query = query.order_by(Fund.nav.asc())
    elif sort == 'nav_desc':
        query = query.order_by(Fund.nav.desc())
    elif sort == 'name_asc':
        query = query.order_by(Fund.fund_name.asc())
    
    all_funds = query.all()
    
    return render_template('funds.html', funds=all_funds)

# Fund Details Page
@app.route('/fund/<int:fund_id>')
def fund_details(fund_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    fund = Fund.query.get(fund_id)
    if not fund:
        flash('Fund not found.', 'error')
        return redirect(url_for('funds'))
    
    # Get NAV history
    nav_history = NAVHistory.query.filter_by(fund_id=fund_id).order_by(NAVHistory.date.desc()).limit(30).all()
    
    return render_template('fund_details.html', fund=fund, nav_history=nav_history)

# Investment Page
@app.route('/invest/<int:fund_id>', methods=['GET', 'POST'])
def invest(fund_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    fund = Fund.query.get(fund_id)
    if not fund:
        flash('Fund not found.', 'error')
        return redirect(url_for('funds'))
    
    if request.method == 'POST':
        investment_type = request.form.get('investment_type')
        amount = float(request.form.get('amount'))
        payment_method = request.form.get('payment_method')
        
        # Validation
        if amount < fund.min_investment:
            flash(f'Minimum investment amount is ₹{fund.min_investment}', 'error')
            return redirect(url_for('invest', fund_id=fund_id))
        
        # Calculate units
        units = amount / fund.nav
        
        # Generate transaction ID
        transaction_id = 'TXN' + datetime.now().strftime('%Y%m%d%H%M%S') + str(random.randint(1000, 9999))
        
        # Create transaction
        transaction = Transaction(
            user_id=session['user_id'],
            fund_id=fund_id,
            transaction_type='Buy',
            investment_type=investment_type,
            amount=amount,
            units=units,
            nav=fund.nav,
            payment_method=payment_method,
            reference_id=transaction_id,
            status='Success'
        )
        db.session.add(transaction)
        
        # Create investment
        investment = Investment(
            user_id=session['user_id'],
            fund_id=fund_id,
            units=units,
            invested_amount=amount,
            nav_at_purchase=fund.nav
        )
        db.session.add(investment)
        
        # Create notification
        notification = Notification(
            user_id=session['user_id'],
            type='Investment',
            title='Investment Successful',
            description=f'Your investment of ₹{amount} in {fund.fund_name} was successful.',
            priority='Medium'
        )
        db.session.add(notification)
        
        db.session.commit()
        
        # Update session for success page
        session['last_transaction'] = {
            'transaction_id': transaction_id,
            'fund_name': fund.fund_name,
            'amount': amount,
            'units': units,
            'nav': fund.nav,
            'investment_type': investment_type,
            'payment_method': payment_method
        }
        
        return redirect(url_for('investment_success'))
    
    return render_template('invest.html', fund=fund)

# Investment Success Page
@app.route('/investment_success')
def investment_success():
    if 'user_id' not in session or 'last_transaction' not in session:
        return redirect(url_for('dashboard'))
    
    transaction = session.pop('last_transaction')
    return render_template('investment_success.html', transaction=transaction, now=datetime.now())

# Portfolio Page
@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    investments = Investment.query.filter_by(user_id=user_id).all()
    
    total_invested = 0
    current_value = 0
    portfolio_data = []
    
    for inv in investments:
        fund = Fund.query.get(inv.fund_id)
        if fund:
            inv_current_value = inv.units * fund.nav
            inv_profit_loss = inv_current_value - inv.invested_amount
            
            # Convert fund to dictionary for JSON serialization
            fund_dict = {
                'fund_id': fund.fund_id,
                'fund_name': fund.fund_name,
                'category': fund.category,
                'nav': fund.nav,
                'risk_level': fund.risk_level
            }
            
            portfolio_data.append({
                'fund': fund_dict,
                'units': inv.units,
                'avg_nav': inv.nav_at_purchase,
                'invested_amount': inv.invested_amount,
                'current_value': inv_current_value,
                'profit_loss': inv_profit_loss,
                'invest_id': inv.invest_id
            })
            
            total_invested += inv.invested_amount
            current_value += inv_current_value
    
    total_profit_loss = current_value - total_invested
    
    # Calculate allocation for pie chart
    equity = 0
    debt = 0
    hybrid = 0
    
    for item in portfolio_data:
        if item['fund']['category'] == 'Equity':
            equity += item['current_value']
        elif item['fund']['category'] == 'Debt':
            debt += item['current_value']
        elif item['fund']['category'] == 'Hybrid':
            hybrid += item['current_value']
    
    allocation = {
        'Equity': equity,
        'Debt': debt,
        'Hybrid': hybrid
    }
    
    return render_template('portfolio.html',
                         portfolio_data=portfolio_data,
                         investments=investments,
                         total_invested=total_invested,
                         current_value=current_value,
                         total_profit_loss=total_profit_loss,
                         total_profit=total_profit_loss,
                         allocation=allocation)

# Redeem Page
@app.route('/redeem/<int:investment_id>', methods=['GET', 'POST'])
def redeem(investment_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    investment = Investment.query.get(investment_id)
    if not investment or investment.user_id != session['user_id']:
        flash('Investment not found.', 'error')
        return redirect(url_for('portfolio'))
    
    fund = Fund.query.get(investment.fund_id)
    
    if request.method == 'POST':
        redeem_type = request.form.get('redeem_type')
        
        if redeem_type == 'full':
            units_to_redeem = investment.units
        else:
            units_to_redeem = float(request.form.get('units'))
        
        if units_to_redeem > investment.units:
            flash('Insufficient units.', 'error')
            return redirect(url_for('redeem', investment_id=investment_id))
        
        # Calculate amount
        redeem_amount = units_to_redeem * fund.nav
        
        # Update investment
        investment.units -= units_to_redeem
        investment.invested_amount -= (units_to_redeem * investment.nav_at_purchase)
        
        if investment.units <= 0:
            db.session.delete(investment)
        
        # Create transaction
        transaction = Transaction(
            user_id=session['user_id'],
            fund_id=investment.fund_id,
            transaction_type='Redeem',
            investment_type='Lump Sum',
            amount=redeem_amount,
            units=units_to_redeem,
            nav=fund.nav,
            payment_method='Net Banking',
            reference_id='RXN' + datetime.now().strftime('%Y%m%d%H%M%S') + str(random.randint(1000, 9999)),
            status='Success'
        )
        db.session.add(transaction)
        
        # Create notification
        notification = Notification(
            user_id=session['user_id'],
            type='Redemption',
            title='Redemption Successful',
            description=f'Your redemption of {units_to_redeem:.2f} units from {fund.fund_name} was successful.',
            priority='Medium'
        )
        db.session.add(notification)
        
        db.session.commit()
        
        flash('Redemption successful!', 'success')
        return redirect(url_for('portfolio'))
    
    return render_template('redeem.html', investment=investment, fund=fund)

# Transaction History Page
@app.route('/transactions')
def transactions():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # Get filter parameters
    transaction_type = request.args.get('type')
    status = request.args.get('status')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    query = Transaction.query.filter_by(user_id=user_id)
    
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    if status:
        query = query.filter_by(status=status)
    if date_from:
        query = query.filter(Transaction.date_time >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Transaction.date_time <= datetime.strptime(date_to, '%Y-%m-%d'))
    
    transactions_list = query.order_by(Transaction.date_time.desc()).all()
    
    # Calculate totals
    total_investment = sum(t.amount for t in transactions_list if t.transaction_type == 'Buy' and t.status == 'Success')
    total_redemption = sum(t.amount for t in transactions_list if t.transaction_type == 'Redeem' and t.status == 'Success')
    
    return render_template('transactions.html',
                         transactions=transactions_list,
                         total_investment=total_investment,
                         total_redemption=total_redemption)

# Email Portfolio Report
@app.route('/email_portfolio_report', methods=['POST'])
def email_portfolio_report():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please login first'})
    
    # In a real application, this would send an email with the portfolio report
    # For demo purposes, we'll just return success
    return jsonify({'success': True, 'message': 'Portfolio report sent to your email!'})

# Export Portfolio as PDF
@app.route('/export_portfolio_pdf')
def export_portfolio_pdf():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    import io
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    investments = Investment.query.filter_by(user_id=user_id).all()
    
    # Calculate totals
    total_invested = sum(inv.invested_amount for inv in investments)
    current_value = sum(inv.units * inv.fund.nav for inv in investments if inv.fund)
    total_profit = current_value - total_invested
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=18, spaceAfter=20)
    elements.append(Paragraph("Smart Mutual Fund - Portfolio Report", title_style))
    elements.append(Paragraph(f"Generated for: {user.full_name}", styles['Normal']))
    elements.append(Paragraph(f"Email: {user.email}", styles['Normal']))
    elements.append(Paragraph(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 20))
    
    # Summary
    elements.append(Paragraph("Portfolio Summary", styles['Heading2']))
    summary_data = [
        ['Total Invested', f'Rs.{total_invested:,.2f}'],
        ['Current Value', f'Rs.{current_value:,.2f}'],
        ['Profit/Loss', f'Rs.{total_profit:,.2f}'],
        ['Total Funds', str(len(investments))]
    ]
    summary_table = Table(summary_data, colWidths=[2*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))
    
    # Holdings
    elements.append(Paragraph("Holdings", styles['Heading2']))
    holdings_data = [['Fund Name', 'Category', 'Units', 'Avg NAV', 'Current NAV', 'Invested', 'Current Value', 'P/L']]
    
    for inv in investments:
        if inv.fund:
            curr_val = inv.units * inv.fund.nav
            pnl = curr_val - inv.invested_amount
            holdings_data.append([
                inv.fund.fund_name[:25],
                inv.fund.category,
                f'{inv.units:.3f}',
                f'Rs.{inv.nav_at_purchase:.2f}',
                f'Rs.{inv.fund.nav:.2f}',
                f'Rs.{inv.invested_amount:,.0f}',
                f'Rs.{curr_val:,.0f}',
                f'Rs.{pnl:,.0f}'
            ])
    
    holdings_table = Table(holdings_data, colWidths=[1.5*inch, 0.7*inch, 0.6*inch, 0.7*inch, 0.8*inch, 0.8*inch, 0.9*inch, 0.7*inch])
    holdings_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
    ]))
    elements.append(holdings_table)
    
    # Footer
    elements.append(Spacer(1, 30))
    elements.append(Paragraph("This is a computer-generated document. No signature is required.", styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name='portfolio_report.pdf', mimetype='application/pdf')

# Export Portfolio as Excel
@app.route('/export_portfolio_excel')
def export_portfolio_excel():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    import io
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    investments = Investment.query.filter_by(user_id=user_id).all()
    
    # Calculate totals
    total_invested = sum(inv.invested_amount for inv in investments)
    current_value = sum(inv.units * inv.fund.nav for inv in investments if inv.fund)
    total_profit = current_value - total_invested
    
    # Create Excel workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Portfolio Report"
    
    # Styles
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
    header_alignment = Alignment(horizontal='center', vertical='center')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Title
    ws.merge_cells('A1:H1')
    ws['A1'] = 'Smart Mutual Fund - Portfolio Report'
    ws['A1'].font = Font(bold=True, size=16)
    ws['A1'].alignment = Alignment(horizontal='center')
    
    ws['A2'] = f'Generated for: {user.full_name}'
    ws['A3'] = f'Email: {user.email}'
    ws['A4'] = f'Date: {datetime.now().strftime("%Y-%m-%d %H:%M")}'
    
    # Summary
    ws['A6'] = 'Portfolio Summary'
    ws['A6'].font = Font(bold=True, size=14)
    
    summary_labels = ['Total Invested', 'Current Value', 'Profit/Loss', 'Total Funds']
    summary_values = [f'Rs.{total_invested:,.2f}', f'Rs.{current_value:,.2f}', f'Rs.{total_profit:,.2f}', str(len(investments))]
    
    for i, (label, value) in enumerate(zip(summary_labels, summary_values), start=7):
        ws[f'A{i}'] = label
        ws[f'A{i}'].font = Font(bold=True)
        ws[f'B{i}'] = value
    
    # Holdings header
    ws['A11'] = 'Fund Name'
    ws['B11'] = 'Category'
    ws['C11'] = 'Units'
    ws['D11'] = 'Avg NAV'
    ws['E11'] = 'Current NAV'
    ws['F11'] = 'Invested'
    ws['G11'] = 'Current Value'
    ws['H11'] = 'Profit/Loss'
    
    for cell in ws['A11:H11'][0]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border
    
    # Holdings data
    row = 12
    for inv in investments:
        if inv.fund:
            curr_val = inv.units * inv.fund.nav
            pnl = curr_val - inv.invested_amount
            
            ws[f'A{row}'] = inv.fund.fund_name
            ws[f'B{row}'] = inv.fund.category
            ws[f'C{row}'] = round(inv.units, 3)
            ws[f'D{row}'] = round(inv.nav_at_purchase, 2)
            ws[f'E{row}'] = round(inv.fund.nav, 2)
            ws[f'F{row}'] = round(inv.invested_amount, 2)
            ws[f'G{row}'] = round(curr_val, 2)
            ws[f'H{row}'] = round(pnl, 2)
            
            # Apply border to all cells
            for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
                ws[f'{col}{row}'].border = thin_border
            
            row += 1
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 12
    ws.column_dimensions['C'].width = 10
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 14
    ws.column_dimensions['H'].width = 12
    
    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name='portfolio_report.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# ================== ADMIN ROUTES ==================

# Admin Login
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['admin_id'] = admin.admin_id
            session['admin_username'] = admin.username
            session['admin_role'] = admin.role
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials.', 'error')
    
    return render_template('admin_login.html')

# Admin Dashboard
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    # Statistics
    total_users = User.query.count()
    total_funds = Fund.query.count()
    total_investments = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success').scalar() or 0
    total_transactions = Transaction.query.count()
    success_transactions = Transaction.query.filter_by(status='Success').count()
    failed_transactions = Transaction.query.filter_by(status='Failed').count()
    pending_transactions = Transaction.query.filter_by(status='Pending').count()
    
    # Recent transactions
    recent_transactions = Transaction.query.order_by(Transaction.date_time.desc()).limit(10).all()
    
    # Recent users
    recent_users = User.query.order_by(User.registration_date.desc()).limit(5).all()
    
    # Top funds
    top_funds = Fund.query.filter_by(status='Active').order_by(Fund.return_1yr.desc()).limit(5).all()
    
    # Get investment distribution by category
    equity_investments = db.session.query(db.func.sum(Transaction.amount)).join(Fund).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success', Fund.category == 'Equity').scalar() or 0
    debt_investments = db.session.query(db.func.sum(Transaction.amount)).join(Fund).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success', Fund.category == 'Debt').scalar() or 0
    hybrid_investments = db.session.query(db.func.sum(Transaction.amount)).join(Fund).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success', Fund.category == 'Hybrid').scalar() or 0
    elss_investments = db.session.query(db.func.sum(Transaction.amount)).join(Fund).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success', Fund.category == 'ELSS').scalar() or 0
    
    # Monthly investment data for chart
    from sqlalchemy import func
    monthly_data = db.session.query(
        func.strftime('%Y-%m', Transaction.date_time).label('month'),
        func.sum(Transaction.amount).label('total')
    ).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success').group_by('month').order_by('month').limit(6).all()
    
    months = [m.month for m in monthly_data] if monthly_data else []
    monthly_totals = [float(m.total) if m.total else 0 for m in monthly_data] if monthly_data else []
    
    # Activity logs
    admin_logs = AdminLog.query.order_by(AdminLog.date_time.desc()).limit(10).all() if AdminLog.query.first() else []
    
    return render_template('admin_dashboard.html',
                         total_users=total_users,
                         total_funds=total_funds,
                         total_investments=total_investments,
                         total_transactions=total_transactions,
                         success_transactions=success_transactions,
                         failed_transactions=failed_transactions,
                         pending_transactions=pending_transactions,
                         recent_transactions=recent_transactions,
                         recent_users=recent_users,
                         top_funds=top_funds,
                         equity_investments=equity_investments,
                         debt_investments=debt_investments,
                         hybrid_investments=hybrid_investments,
                         elss_investments=elss_investments,
                         months=months,
                         monthly_totals=monthly_totals,
                         admin_logs=admin_logs)

# Fund Management (Admin)
@app.route('/admin/funds', methods=['GET', 'POST'])
def admin_funds():
    if 'admin_id' not in session:
        # Check if it's an AJAX request
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'Please login first'}), 401
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        try:
            if action == 'add':
                new_fund = Fund(
                    fund_name=request.form.get('fund_name'),
                    category=request.form.get('category'),
                    risk_level=request.form.get('risk_level'),
                    nav=float(request.form.get('nav')) if request.form.get('nav') else 0,
                    return_1yr=float(request.form.get('return_1yr')) if request.form.get('return_1yr') else 0,
                    return_3yr=float(request.form.get('return_3yr')) if request.form.get('return_3yr') else 0,
                    expense_ratio=float(request.form.get('expense_ratio')) if request.form.get('expense_ratio') else 0,
                    min_investment=float(request.form.get('min_investment')) if request.form.get('min_investment') else 0,
                    fund_manager=request.form.get('fund_manager'),
                    description=request.form.get('description'),
                    status='Active'
                )
                db.session.add(new_fund)
                db.session.commit()
                
                # Check if it's an AJAX request
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': True, 'message': 'Fund added successfully!'})
                flash('Fund added successfully!', 'success')
                return redirect(url_for('admin_funds'))
            
            elif action == 'edit':
                fund_id = request.form.get('fund_id')
                fund = Fund.query.get(fund_id)
                if fund:
                    fund.fund_name = request.form.get('fund_name')
                    fund.category = request.form.get('category')
                    fund.risk_level = request.form.get('risk_level')
                    fund.nav = float(request.form.get('nav')) if request.form.get('nav') else 0
                    fund.return_1yr = float(request.form.get('return_1yr')) if request.form.get('return_1yr') else 0
                    fund.return_3yr = float(request.form.get('return_3yr')) if request.form.get('return_3yr') else 0
                    fund.expense_ratio = float(request.form.get('expense_ratio')) if request.form.get('expense_ratio') else 0
                    fund.min_investment = float(request.form.get('min_investment')) if request.form.get('min_investment') else 0
                    fund.fund_manager = request.form.get('fund_manager')
                    fund.description = request.form.get('description')
                    db.session.commit()
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': True, 'message': 'Fund updated successfully!'})
                    flash('Fund updated successfully!', 'success')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': False, 'message': 'Fund not found'})
                    flash('Fund not found!', 'error')
            
            elif action == 'delete':
                fund_id = request.form.get('fund_id')
                fund = Fund.query.get(fund_id)
                if fund:
                    fund.status = 'Inactive'
                    db.session.commit()
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': True, 'message': 'Fund deactivated successfully!'})
                    flash('Fund deactivated successfully!', 'success')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': False, 'message': 'Fund not found'})
                    flash('Fund not found!', 'error')
            
            elif action == 'update_nav':
                fund_id = request.form.get('fund_id')
                new_nav = float(request.form.get('new_nav'))
                fund = Fund.query.get(fund_id)
                if fund:
                    # Save to NAV history
                    nav_history = NAVHistory(
                        fund_id=fund_id,
                        nav_value=fund.nav,
                        date=datetime.now()
                    )
                    db.session.add(nav_history)
                    
                    fund.nav = new_nav
                    db.session.commit()
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': True, 'message': 'NAV updated successfully!'})
                    flash('NAV updated successfully!', 'success')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return jsonify({'success': False, 'message': 'Fund not found'})
                    flash('Fund not found!', 'error')
                    
        except Exception as e:
            db.session.rollback()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': f'Error: {str(e)}'})
            flash(f'Error: {str(e)}', 'error')
        
        return redirect(url_for('admin_funds'))
    
    # Filter by status - show only Active funds by default to match explore funds page
    # Users can see inactive funds by passing status parameter
    status_filter = request.args.get('status', 'Active')
    if status_filter and status_filter != 'all':
        funds = Fund.query.filter_by(status=status_filter).all()
    else:
        funds = Fund.query.all()
    
    # Convert funds to list of dictionaries for JSON serialization
    funds_list = []
    for fund in funds:
        funds_list.append({
            'fund_id': fund.fund_id,
            'fund_name': fund.fund_name,
            'fund_code': fund.fund_code if hasattr(fund, 'fund_code') else 'N/A',
            'category': fund.category,
            'risk_level': fund.risk_level,
            'nav': float(fund.nav) if fund.nav else 0,
            'return_1yr': float(fund.return_1yr) if fund.return_1yr else 0,
            'return_3yr': float(fund.return_3yr) if fund.return_3yr else 0,
            'return_5yr': float(fund.return_5yr) if hasattr(fund, 'return_5yr') and fund.return_5yr else 0,
            'expense_ratio': float(fund.expense_ratio) if fund.expense_ratio else 0,
            'min_investment': float(fund.min_investment) if fund.min_investment else 0,
            'fund_manager': fund.fund_manager if hasattr(fund, 'fund_manager') else '',
            'description': fund.description if hasattr(fund, 'description') else '',
            'status': fund.status,
            'aum': float(fund.aum) if hasattr(fund, 'aum') and fund.aum else 0,
            'investors': 0
        })
    
    # Calculate statistics for the template
    total_aum = db.session.query(db.func.sum(Investment.units * Fund.nav)).join(Fund).scalar() or 0
    
    # Calculate average returns
    active_funds = Fund.query.filter_by(status='Active').all()
    if active_funds:
        returns = [f.return_1yr for f in active_funds if f.return_1yr]
        avg_returns = sum(returns) / len(returns) if returns else 0
    else:
        avg_returns = 0
    
    # Get total investors (unique users with investments)
    total_investors = db.session.query(Investment.user_id).distinct().count()
    
    return render_template('admin_funds.html', 
                         funds=funds_list, 
                         total_aum=total_aum, 
                         avg_returns=avg_returns, 
                         total_investors=total_investors)

# User Management (Admin)
@app.route('/admin/users', methods=['GET', 'POST'])
def admin_users():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        user_id = request.form.get('user_id')
        action = request.form.get('action')
        
        user = User.query.get(user_id)
        if user:
            if action == 'activate':
                user.account_status = 'Active'
                flash('User activated successfully!', 'success')
            elif action == 'deactivate':
                user.account_status = 'Inactive'
                flash('User deactivated successfully!', 'success')
            elif action == 'block':
                user.account_status = 'Blocked'
                flash('User blocked successfully!', 'success')
            elif action == 'verify_kyc':
                user.kyc_status = 'Verified'
                flash('KYC verified successfully!', 'success')
            
            db.session.commit()
        
        return redirect(url_for('admin_users'))
    
    users = User.query.all()
    # Calculate total investment for each user
    users_with_investment = []
    for user in users:
        total_investment = db.session.query(db.func.sum(Investment.invested_amount)).filter(
            Investment.user_id == user.user_id
        ).scalar() or 0
        users_with_investment.append({
            'user': user,
            'total_investment': total_investment
        })
    
    return render_template('admin_users.html', users=users_with_investment)

# Transaction Management (Admin)
@app.route('/admin/transactions')
def admin_transactions():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    # Get filters
    transaction_type = request.args.get('type')
    status = request.args.get('status')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    query = Transaction.query
    
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    if status:
        query = query.filter_by(status=status)
    if date_from:
        query = query.filter(Transaction.date_time >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Transaction.date_time <= datetime.strptime(date_to, '%Y-%m-%d'))
    
    transactions_list = query.order_by(Transaction.date_time.desc()).all()
    
    # Statistics
    total_transactions = Transaction.query.count()
    success_transactions = Transaction.query.filter_by(status='Success').count()
    failed_transactions = Transaction.query.filter_by(status='Failed').count()
    pending_transactions = Transaction.query.filter_by(status='Pending').count()
    
    total_volume = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.status == 'Success').scalar() or 0
    total_investment = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success').scalar() or 0
    total_redemption = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Redeem', Transaction.status == 'Success').scalar() or 0
    
    return render_template('admin_transactions.html',
                         transactions=transactions_list,
                         total_transactions=total_transactions,
                         success_transactions=success_transactions,
                         failed_transactions=failed_transactions,
                         pending_transactions=pending_transactions,
                         total_volume=total_volume,
                         total_investment=total_investment,
                         total_redemption=total_redemption)

# Approve Transaction (API)
@app.route('/admin/transactions/<int:transaction_id>/approve', methods=['POST'])
def approve_transaction(transaction_id):
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'message': 'Transaction not found'}), 404
    
    transaction.status = 'Success'
    db.session.commit()
    
    # Create notification for user
    notification = Notification(
        user_id=transaction.user_id,
        type='Transaction',
        title='Transaction Approved',
        description=f'Your transaction {transaction.reference_id} has been approved.',
        priority='Medium'
    )
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Transaction approved successfully'})

# Refund Transaction (API)
@app.route('/admin/transactions/<int:transaction_id>/refund', methods=['POST'])
def refund_transaction(transaction_id):
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'message': 'Transaction not found'}), 404
    
    transaction.status = 'Refunded'
    db.session.commit()
    
    # Create notification for user
    notification = Notification(
        user_id=transaction.user_id,
        type='Transaction',
        title='Transaction Refunded',
        description=f'Your transaction {transaction.reference_id} has been refunded.',
        priority='High'
    )
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Transaction refunded successfully'})

# Cancel Transaction (API)
@app.route('/admin/transactions/<int:transaction_id>/cancel', methods=['POST'])
def cancel_transaction(transaction_id):
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'message': 'Transaction not found'}), 404
    
    transaction.status = 'Failed'
    db.session.commit()
    
    # Create notification for user
    notification = Notification(
        user_id=transaction.user_id,
        type='Transaction',
        title='Transaction Cancelled',
        description=f'Your transaction {transaction.reference_id} has been cancelled.',
        priority='High'
    )
    db.session.add(notification)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Transaction cancelled successfully'})

# Reports (Admin)
@app.route('/admin/reports')
def admin_reports():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    # Get filter parameters
    report_type = request.args.get('type', 'investment')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    
    query = Transaction.query
    
    if date_from:
        query = query.filter(Transaction.date_time >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Transaction.date_time <= datetime.strptime(date_to, '%Y-%m-%d'))
    
    if report_type == 'investment':
        query = query.filter_by(transaction_type='Buy')
    elif report_type == 'redemption':
        query = query.filter_by(transaction_type='Redeem')
    
    transactions = query.order_by(Transaction.date_time.desc()).all()
    
    # Real Statistics from Database
    total_users = User.query.count()
    active_users = User.query.filter_by(account_status='Active').count()
    total_funds = Fund.query.filter_by(status='Active').count()
    
    # Investment stats
    total_investments = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success').scalar() or 0
    total_redemptions = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Redeem', Transaction.status == 'Success').scalar() or 0
    
    # Today's stats
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    generated_today = Report.query.filter(Report.created_at >= today_start).count()
    
    # Scheduled reports
    scheduled_reports = ScheduledReport.query.filter_by(is_active=True).count()
    
    # Failed reports
    failed_reports = Report.query.filter_by(status='Failed').count()
    
    # Get all generated reports
    reports = Report.query.order_by(Report.created_at.desc()).limit(20).all()
    
    # Get scheduled reports
    scheduled = ScheduledReport.query.order_by(ScheduledReport.created_at.desc()).all()
    
    return render_template('admin_reports.html',
                         transactions=transactions,
                         report_type=report_type,
                         total_users=total_users,
                         active_users=active_users,
                         total_funds=total_funds,
                         total_investments=total_investments,
                         total_redemptions=total_redemptions,
                         generated_today=generated_today,
                         scheduled_reports=scheduled_reports,
                         failed_reports=failed_reports,
                         reports=reports,
                         scheduled=scheduled)

# Generate Report API
@app.route('/admin/reports/generate', methods=['POST'])
def generate_report():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    data = request.json
    report_name = data.get('report_name')
    report_type = data.get('report_type')
    date_range = data.get('date_range')
    format_type = data.get('format', 'PDF')
    
    # Calculate date range
    now = datetime.now()
    if date_range == 'today':
        date_from = now.replace(hour=0, minute=0, second=0, microsecond=0)
        date_to = now
    elif date_range == 'week':
        date_from = now - timedelta(days=7)
        date_to = now
    elif date_range == 'month':
        date_from = now - timedelta(days=30)
        date_to = now
    elif date_range == 'quarter':
        date_from = now - timedelta(days=90)
        date_to = now
    elif date_range == 'year':
        date_from = now - timedelta(days=365)
        date_to = now
    else:
        date_from = None
        date_to = None
    
    # Create report record
    report = Report(
        report_name=report_name,
        report_type=report_type,
        report_format=format_type,
        generated_by=session['admin_id'],
        date_range_from=date_from,
        date_range_to=date_to,
        status='Generated'
    )
    db.session.add(report)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Report generated successfully!', 'report_id': report.report_id})

# Schedule Report API
@app.route('/admin/reports/schedule', methods=['POST'])
def schedule_report():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    data = request.json
    schedule_name = data.get('schedule_name')
    report_type = data.get('report_type')
    frequency = data.get('frequency')
    schedule_time = data.get('schedule_time')
    format_type = data.get('format', 'PDF')
    
    # Parse time
    if schedule_time:
        time_obj = datetime.strptime(schedule_time, '%H:%M').time()
    else:
        time_obj = datetime.time(9, 0)
    
    # Calculate next run
    now = datetime.now()
    if frequency == 'daily':
        next_run = now + timedelta(days=1)
    elif frequency == 'weekly':
        next_run = now + timedelta(days=7)
    elif frequency == 'monthly':
        next_run = now + timedelta(days=30)
    elif frequency == 'quarterly':
        next_run = now + timedelta(days=90)
    else:
        next_run = now + timedelta(days=1)
    
    scheduled = ScheduledReport(
        schedule_name=schedule_name,
        report_type=report_type,
        frequency=frequency,
        schedule_time=time_obj,
        format=format_type,
        created_by=session['admin_id'],
        is_active=True,
        next_run=next_run
    )
    db.session.add(scheduled)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Report scheduled successfully!'})

# Export Report API
@app.route('/admin/reports/export/<int:report_id>')
def export_report(report_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    report = Report.query.get(report_id)
    if not report:
        flash('Report not found.', 'error')
        return redirect(url_for('admin_reports'))
    
    # Get data based on report type
    if report.report_type == 'transaction':
        data = Transaction.query.all()
    elif report.report_type == 'investment':
        data = Investment.query.all()
    elif report.report_type == 'user':
        data = User.query.all()
    else:
        data = []
    
    # Export based on format
    if report.report_format == 'CSV':
        return export_to_csv(data, report.report_name)
    elif report.report_format == 'Excel':
        return export_to_excel(data, report.report_name)
    else:
        # Default to CSV
        return export_to_csv(data, report.report_name)

# Export All Transaction Data API
@app.route('/admin/reports/export_all')
def export_all_transactions():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    # Get filter parameters
    report_type = request.args.get('type', 'transaction')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    format_type = request.args.get('format', 'csv')
    
    query = Transaction.query
    
    if date_from:
        query = query.filter(Transaction.date_time >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Transaction.date_time <= datetime.strptime(date_to, '%Y-%m-%d'))
    
    if report_type == 'investment':
        query = query.filter_by(transaction_type='Buy')
    elif report_type == 'redemption':
        query = query.filter_by(transaction_type='Redeem')
    
    transactions = query.order_by(Transaction.date_time.desc()).all()
    
    if format_type.lower() == 'excel':
        return export_transactions_to_excel(transactions, 'all_transactions')
    else:
        return export_transactions_to_csv(transactions, 'all_transactions')

# Export transactions to CSV helper
def export_transactions_to_csv(transactions, report_name):
    import io
    import csv
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['Transaction ID', 'User', 'Fund', 'Type', 'Amount', 'Units', 'NAV', 'Payment Method', 'Reference ID', 'Status', 'Date'])
    
    # Write data
    for t in transactions:
        writer.writerow([
            t.reference_id or f'TXN-{t.transaction_id}',
            t.user.full_name if t.user else 'N/A',
            t.fund.fund_name if t.fund else 'N/A',
            t.transaction_type,
            t.amount,
            t.units if t.units else 0,
            t.nav,
            t.payment_method or 'N/A',
            t.reference_id or 'N/A',
            t.status,
            t.date_time.strftime('%Y-%m-%d %H:%M:%S') if t.date_time else 'N/A'
        ])
    
    output.seek(0)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'{report_name}.csv'
    )

# Export transactions to Excel helper
def export_transactions_to_excel(transactions, report_name):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    import io
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Transactions"
    
    # Styles
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
    header_alignment = Alignment(horizontal='center', vertical='center')
    
    # Header
    headers = ['Transaction ID', 'User', 'Fund', 'Type', 'Amount', 'Units', 'NAV', 'Payment Method', 'Reference ID', 'Status', 'Date']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    # Data
    for row_idx, t in enumerate(transactions, 2):
        ws.cell(row=row_idx, column=1, value=t.reference_id or f'TXN-{t.transaction_id}')
        ws.cell(row=row_idx, column=2, value=t.user.full_name if t.user else 'N/A')
        ws.cell(row=row_idx, column=3, value=t.fund.fund_name if t.fund else 'N/A')
        ws.cell(row=row_idx, column=4, value=t.transaction_type)
        ws.cell(row=row_idx, column=5, value=t.amount)
        ws.cell(row=row_idx, column=6, value=t.units if t.units else 0)
        ws.cell(row=row_idx, column=7, value=t.nav)
        ws.cell(row=row_idx, column=8, value=t.payment_method or 'N/A')
        ws.cell(row=row_idx, column=9, value=t.reference_id or 'N/A')
        ws.cell(row=row_idx, column=10, value=t.status)
        ws.cell(row=row_idx, column=11, value=t.date_time.strftime('%Y-%m-%d %H:%M:%S') if t.date_time else 'N/A')
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 30
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 12
    ws.column_dimensions['H'].width = 15
    ws.column_dimensions['I'].width = 20
    ws.column_dimensions['J'].width = 12
    ws.column_dimensions['K'].width = 20
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'{report_name}.xlsx'
    )

# Export to CSV helper
def export_to_csv(data, report_name):
    import io
    import csv
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header based on data type
    if data and hasattr(data[0], '__dict__'):
        # Get attributes
        attrs = list(data[0].__dict__.keys())
        attrs = [a for a in attrs if not a.startswith('_')]
        writer.writerow(attrs)
        
        # Write data
        for item in data:
            row = [getattr(item, a, '') for a in attrs]
            # Convert datetime objects
            row = [str(v) if isinstance(v, (dt.datetime, dt.date)) else v for v in row]
            writer.writerow(row)
    
    output.seek(0)
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'{report_name}.csv'
    )

# Export to Excel helper
def export_to_excel(data, report_name):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment
    import io
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    
    if data and hasattr(data[0], '__dict__'):
        # Get attributes
        attrs = list(data[0].__dict__.keys())
        attrs = [a for a in attrs if not a.startswith('_')]
        
        # Header
        for col, attr in enumerate(attrs, 1):
            cell = ws.cell(row=1, column=col, value=attr)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')
        
        # Data
        for row_idx, item in enumerate(data, 2):
            for col_idx, attr in enumerate(attrs, 1):
                value = getattr(item, attr, '')
                if isinstance(value, (dt.datetime, dt.date)):
                    value = value.strftime('%Y-%m-%d %H:%M')
                ws.cell(row=row_idx, column=col_idx, value=value)
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'{report_name}.xlsx'
    )

# Get Chart Data API
@app.route('/admin/reports/chart_data')
def report_chart_data():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    period = request.args.get('period', 'week')
    
    now = datetime.now()
    if period == 'week':
        start_date = now - timedelta(days=7)
        date_format = '%a'
    elif period == 'month':
        start_date = now - timedelta(days=30)
        date_format = '%d %b'
    elif period == 'year':
        start_date = now - timedelta(days=365)
        date_format = '%b'
    else:
        start_date = now - timedelta(days=7)
        date_format = '%a'
    
    # Get transaction data
    transactions = Transaction.query.filter(
        Transaction.date_time >= start_date,
        Transaction.status == 'Success'
    ).all()
    
    # Group by date
    data_dict = {}
    for t in transactions:
        if period == 'year':
            key = t.date_time.strftime('%b')
        elif period == 'month':
            key = t.date_time.strftime('%d %b')
        else:
            key = t.date_time.strftime('%a')
        
        if key not in data_dict:
            data_dict[key] = {'generated': 0, 'scheduled': 0}
        
        if t.transaction_type == 'Buy':
            data_dict[key]['generated'] += 1
        else:
            data_dict[key]['scheduled'] += 1
    
    labels = list(data_dict.keys())
    generated = [data_dict[k]['generated'] for k in labels]
    scheduled = [data_dict[k]['scheduled'] for k in labels]
    
    return jsonify({
        'success': True,
        'labels': labels,
        'generated': generated,
        'scheduled': scheduled
    })

# Delete Report API
@app.route('/admin/reports/delete/<int:report_id>', methods=['POST'])
def delete_report(report_id):
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    report = Report.query.get(report_id)
    if not report:
        return jsonify({'success': False, 'message': 'Report not found'}), 404
    
    db.session.delete(report)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Report deleted successfully!'})

# Generate All Reports API
@app.route('/admin/reports/generate_all', methods=['POST'])
def generate_all_reports():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    data = request.json or {}
    date_range = data.get('date_range', 'month')
    format_type = data.get('format', 'PDF')
    
    # Calculate date range
    now = datetime.now()
    if date_range == 'today':
        date_from = now.replace(hour=0, minute=0, second=0, microsecond=0)
        date_to = now
    elif date_range == 'week':
        date_from = now - timedelta(days=7)
        date_to = now
    elif date_range == 'month':
        date_from = now - timedelta(days=30)
        date_to = now
    elif date_range == 'quarter':
        date_from = now - timedelta(days=90)
        date_to = now
    elif date_range == 'year':
        date_from = now - timedelta(days=365)
        date_to = now
    else:
        date_from = None
        date_to = None
    
    # Report types to generate
    report_types = [
        {'name': 'Financial Summary', 'type': 'financial'},
        {'name': 'User Analytics Report', 'type': 'user'},
        {'name': 'Transaction Report', 'type': 'transaction'},
        {'name': 'Investment Performance', 'type': 'investment'},
        {'name': 'Compliance Report', 'type': 'compliance'}
    ]
    
    generated_reports = []
    
    for report_info in report_types:
        # Create report record
        report = Report(
            report_name=report_info['name'],
            report_type=report_info['type'],
            report_format=format_type,
            generated_by=session['admin_id'],
            date_range_from=date_from,
            date_range_to=date_to,
            status='Generated'
        )
        db.session.add(report)
        generated_reports.append(report_info['name'])
    
    db.session.commit()
    
    return jsonify({
        'success': True, 
        'message': f'Successfully generated {len(generated_reports)} reports!',
        'reports': generated_reports
    })

# Update All Reports API
@app.route('/admin/reports/update_all', methods=['POST'])
def update_all_reports():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    # Recalculate statistics
    total_users = User.query.count()
    active_users = User.query.filter_by(account_status='Active').count()
    total_funds = Fund.query.filter_by(status='Active').count()
    
    # Investment stats
    total_investments = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Buy', Transaction.status == 'Success').scalar() or 0
    total_redemptions = db.session.query(db.func.sum(Transaction.amount)).filter(Transaction.transaction_type == 'Redeem', Transaction.status == 'Success').scalar() or 0
    
    # Transaction stats
    total_transactions = Transaction.query.count()
    success_transactions = Transaction.query.filter_by(status='Success').count()
    pending_transactions = Transaction.query.filter_by(status='Pending').count()
    failed_transactions = Transaction.query.filter_by(status='Failed').count()
    
    # Get today's stats
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    generated_today = Report.query.filter(Report.created_at >= today_start).count()
    
    # Scheduled reports
    scheduled_reports = ScheduledReport.query.filter_by(is_active=True).count()
    
    # Failed reports count
    failed_reports = Report.query.filter_by(status='Failed').count()
    
    # Refresh NAV for all funds (simulate NAV update)
    funds = Fund.query.filter_by(status='Active').all()
    nav_updated_count = 0
    for fund in funds:
        # Simulate small NAV fluctuation for demonstration
        if fund.nav:
            # Random fluctuation between -0.5% and +0.5%
            fluctuation = 1 + (random.uniform(-0.005, 0.005))
            fund.nav = round(fund.nav * fluctuation, 2)
            nav_updated_count += 1
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'All reports and data updated successfully!',
        'stats': {
            'total_users': total_users,
            'active_users': active_users,
            'total_funds': total_funds,
            'total_investments': float(total_investments) if total_investments else 0,
            'total_redemptions': float(total_redemptions) if total_redemptions else 0,
            'total_transactions': total_transactions,
            'success_transactions': success_transactions,
            'pending_transactions': pending_transactions,
            'failed_transactions': failed_transactions,
            'generated_today': generated_today,
            'scheduled_reports': scheduled_reports,
            'failed_reports': failed_reports,
            'nav_updated': nav_updated_count
        }
    })

# Notifications (Admin)
@app.route('/admin/notifications')
def admin_notifications():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    notifications = Notification.query.order_by(Notification.created_at.desc()).all()
    
    # Statistics
    total_notifications = Notification.query.count()
    unread_notifications = Notification.query.filter_by(status='Unread').count()
    high_priority = Notification.query.filter_by(priority='High').count()
    
    return render_template('admin_notifications.html',
                         notifications=notifications,
                         total_notifications=total_notifications,
                         unread_notifications=unread_notifications,
                         high_priority=high_priority)

# Mark notification as read
@app.route('/admin/notifications/mark_read/<int:notification_id>')
def mark_notification_read(notification_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    notification = Notification.query.get(notification_id)
    if notification:
        notification.status = 'Read'
        db.session.commit()
    
    return redirect(url_for('admin_notifications'))

# Admin Profile/Settings
@app.route('/admin/profile', methods=['GET', 'POST'])
def admin_profile():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    admin = Admin.query.get(session['admin_id'])
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_profile':
            admin.full_name = request.form.get('full_name')
            admin.email = request.form.get('email')
            admin.mobile = request.form.get('mobile')
            flash('Profile updated successfully!', 'success')
        
        elif action == 'change_password':
            old_password = request.form.get('old_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            if not check_password_hash(admin.password, old_password):
                flash('Old password is incorrect.', 'error')
            elif new_password != confirm_password:
                flash('New passwords do not match.', 'error')
            else:
                admin.password = generate_password_hash(new_password)
                flash('Password changed successfully!', 'success')
        
        db.session.commit()
        return redirect(url_for('admin_profile'))
    
    return render_template('admin_profile.html', admin=admin)

# Admin Logout
@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('home'))

# ================== HELPER FUNCTIONS ==================

def seed_data():
    """Seed initial data for the application"""
    
    # Check if admin exists
    if not Admin.query.first():
        admin = Admin(
            username='admin',
            email='admin@mutualfund.com',
            mobile='9999999999',
            password=generate_password_hash('admin123'),
            role='Super Admin',
            full_name='System Administrator'
        )
        db.session.add(admin)
    
    # Check if funds exist
    if not Fund.query.first():
        funds = [
            Fund(fund_name='HDFC Top 100 Fund', category='Equity', risk_level='High', nav=245.67, return_1yr=18.5, return_3yr=15.2, expense_ratio=1.75, min_investment=500, fund_manager='Mr. Srinivasan', description='Large cap equity fund', status='Active'),
            Fund(fund_name='ICICI Prudential Bluechip Fund', category='Equity', risk_level='High', nav=78.45, return_1yr=16.2, return_3yr=14.8, expense_ratio=1.65, min_investment=500, fund_manager='Mr. Sankaran', description='Large cap equity fund', status='Active'),
            Fund(fund_name='SBI Small Cap Fund', category='Equity', risk_level='Very High', nav=125.89, return_1yr=28.5, return_3yr=22.1, expense_ratio=1.85, min_investment=500, fund_manager='Ms. Ramesh', description='Small cap equity fund', status='Active'),
            Fund(fund_name='HDFC Short Term Debt Fund', category='Debt', risk_level='Low', nav=25.34, return_1yr=7.2, return_3yr=6.8, expense_ratio=0.45, min_investment=5000, fund_manager='Mr. Patel', description='Short term debt fund', status='Active'),
            Fund(fund_name='ICICI Prudential Corporate Bond Fund', category='Debt', risk_level='Low', nav=25.67, return_1yr=8.1, return_3yr=7.5, expense_ratio=0.55, min_investment=5000, fund_manager='Mr. Kumar', description='Corporate bond fund', status='Active'),
            Fund(fund_name='HDFC Hybrid Equity Fund', category='Hybrid', risk_level='Moderate', nav=185.23, return_1yr=12.5, return_3yr=11.2, expense_ratio=1.25, min_investment=500, fund_manager='Mr. Sharma', description='Balanced hybrid fund', status='Active'),
            Fund(fund_name='SBI Hybrid Equity Fund', category='Hybrid', risk_level='Moderate', nav=278.45, return_1yr=14.2, return_3yr=12.8, expense_ratio=1.35, min_investment=500, fund_manager='Ms. Lakshmi', description='Balanced hybrid fund', status='Active'),
            Fund(fund_name='Nippon India ELSS Tax Saver Fund', category='ELSS', risk_level='High', nav=156.78, return_1yr=20.5, return_3yr=18.2, expense_ratio=1.90, min_investment=500, fund_manager='Mr. Soni', description='ELSS tax saver fund', status='Active'),
            Fund(fund_name='Axis Long Term Equity Fund', category='ELSS', risk_level='High', nav=45.23, return_1yr=19.8, return_3yr=17.5, expense_ratio=1.85, min_investment=500, fund_manager='Mr. Jha', description='ELSS tax saver fund', status='Active'),
            Fund(fund_name='Kotak Balanced Advantage Fund', category='Hybrid', risk_level='Moderate', nav=15.67, return_1yr=11.2, return_3yr=10.5, expense_ratio=1.15, min_investment=500, fund_manager='Mr. Khemka', description='Dynamic asset allocation fund', status='Active')
        ]
        for fund in funds:
            db.session.add(fund)
    
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        seed_data()
    app.run(debug=True)
