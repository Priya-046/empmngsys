from flask import Flask, render_template, request, redirect, session
import sqlite3
import re
from flask_mail import Mail, Message
from flask import flash
import random
import time
import os

app = Flask(__name__)
app.secret_key = 'sk1234'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'srikrishnadarahas.gundepudi@gmail.com'
app.config['MAIL_PASSWORD'] = 'hruevpyoksfodnur'
mail = Mail(app)

def get_db():
    conn = sqlite3.connect('company.db')
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fname TEXT,
            lname TEXT,
            email TEXT,
            username TEXT,
            password TEXT,
            role TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employee (
            eid INTEGER PRIMARY KEY,
            ename TEXT,
            edept TEXT,
            esalary TEXT,
            ephone TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Initialize the database and create tables if they don't exist
init_db()

# secret_key = "sk1234"

# serializer = URLSafeTimedSerializer(secret_key)

@app.route('/')
def register_page():
    if session.get('username'):
        return redirect('/dashboard')
    return render_template("register.html")

@app.route('/register', methods=['POST'])
def register():
    fname = request.form['firstname']
    lname = request.form['lastname']
    email = request.form['email']
    uname = request.form['uname']
    pwd = request.form['password']
    cpwd = request.form['cpassword']
    role = request.form['role']

    if pwd != cpwd:
        flash("Password & Confirm Password do not match!")
        return redirect('/')
    

    conn = get_db()
    cursor = conn.cursor()
    query = "INSERT INTO users(fname, lname, email, username, password, role) VALUES (?,?,?,?,?,?)"
    cursor.execute(query, (fname, lname, email, uname, pwd, role))
    conn.commit()
    conn.close()
    return redirect('/login')

@app.route('/About')
def about():
    return render_template("about.html")

@app.route('/Contact')
def contact():
    return render_template("contact.html")

@app.route('/login')
def login_page():
    if session.get('username'):
        return redirect('/dashboard')
    return render_template("login.html")

@app.route('/logincheck', methods=['POST'])
def logincheck():
    uname = request.form['username']
    pwd = request.form['password']

    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM users WHERE username=? AND password=?"
    cursor.execute(query, (uname, pwd))
    user = cursor.fetchone()
    conn.close()

    if user:
        session['username'] = uname
        return redirect('/dashboard')
    else:
        flash("Invalid username or password!")
        return redirect('/login')

@app.route('/forgot_password', methods=['GET','POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        conn = get_db()
        cursor = conn.cursor()
        query = "SELECT * FROM users WHERE email=?"
        cursor.execute(query,(email,))
        user = cursor.fetchall()
        conn.close()

        if user:
            otp = str(random.randint(100000, 999999))
            session['reset_otp'] = otp
            session['reset_email'] = email
            session['reset_time'] = time.time()

            msg = Message(
                "Password Reset OTP",
                sender=app.config['MAIL_USERNAME'],
                recipients=[email]
            )
            msg.body = f"Your Password Reset OTP is: {otp}\nThis code will expire in 5 minutes."
            mail.send(msg)
            
            return redirect('/verify_otp')
        else:
            flash("Email not found in our system.")
            return redirect('/forgot_password')

    return render_template("forget_password.html")

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if 'reset_email' not in session or 'reset_otp' not in session:
        return redirect('/forgot_password')
        
    if request.method == 'POST':
        user_otp = request.form['otp']
        
        # Check if 5 minutes (300 seconds) have passed
        if time.time() - session.get('reset_time', 0) > 300:
            session.pop('reset_otp', None)
            session.pop('reset_email', None)
            session.pop('reset_time', None)
            flash("OTP has expired. Please request a new one.")
            return redirect('/forgot_password')
            
        if user_otp == session.get('reset_otp'):
            session['otp_verified'] = True
            return redirect('/reset_password_otp')
        else:
            flash("Invalid OTP. Please try again.")
            return redirect('/verify_otp')

    return render_template("verify_otp.html")

@app.route('/reset_password_otp', methods=['GET', 'POST'])
def reset_password_otp():
    if not session.get('otp_verified') or 'reset_email' not in session:
        return redirect('/forgot_password')
        
    if request.method == 'POST':
        new_pwd = request.form['new_password']
        confirm_pwd = request.form['confirm_password']
        
        if new_pwd != confirm_pwd:
            flash("Passwords do not match!")
            return redirect('/reset_password_otp')
            
        email = session['reset_email']
        conn = get_db()
        cursor = conn.cursor()
        query = "UPDATE users SET password=? WHERE email=?"
        cursor.execute(query, (new_pwd, email))
        conn.commit()
        conn.close()
        
        # Clean up session
        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        session.pop('reset_time', None)
        session.pop('otp_verified', None)
        
        flash("Password successfully reset! Please log in.")
        return redirect('/login')
        
    return render_template("reset_password_otp.html")

@app.route('/dashboard')
def dashboard():
    if not session.get('username'):
        return redirect('/login')
    return render_template("dashboard.html")

@app.route('/profile')
def profile():
    if not session.get('username'):
        return redirect('/login')
    
    uname = session['username']
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM users WHERE username=?"
    cursor.execute(query, (uname,))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return render_template("profile.html", user=user)
    else:
        return redirect('/login')

@app.route('/change_password', methods=['GET', 'POST'])
def change_password():
    if not session.get('username'):
        return redirect('/login')
    
    if request.method == 'POST':
        new_pwd = request.form['new_password']
        confirm_pwd = request.form['confirm_password']
        
        if new_pwd != confirm_pwd:
            flash("Passwords do not match!")
            return redirect('/change_password')
        
        uname = session['username']
        conn = get_db()
        cursor = conn.cursor()
        query = "UPDATE users SET password=? WHERE username=?"
        cursor.execute(query, (new_pwd, uname))
        conn.commit()
        conn.close()
        
        return redirect('/profile')
        
    return render_template("change_password.html")


@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect('/login')

@app.route('/add_employee', methods=['GET','POST'])
def add_employee():
    if request.method == 'POST':
        eid = request.form['eid']
        ename = request.form['ename']
        edept = request.form['edept']
        esalary = request.form['esalary']
        ephone = request.form['ephone']

        conn = get_db()
        cursor = conn.cursor()
        query = "INSERT INTO employee(eid, ename, edept, esalary, ephone) VALUES (?,?,?,?,?)"
        cursor.execute(query, (eid, ename, edept, esalary, ephone))
        conn.commit()
        conn.close()
        return redirect('/view_employee')
    
    return render_template("add_employee.html")

@app.route('/view_employee')
def view_employee():
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM employee"
    cursor.execute(query)
    employees = cursor.fetchall()
    conn.close()
    return render_template("view_employee.html", employees=employees)

@app.route('/edit_employee/<int:eid>')
def edit_employee(eid):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM employee WHERE eid=?"
    cursor.execute(query, (eid,))
    emp = cursor.fetchone()
    conn.close()
    return render_template("edit_employee.html", emp=emp)

@app.route('/update_employee/<int:eid>', methods=['POST'])
def update_employee(eid):
    ename = request.form['ename']
    edept = request.form['edept']
    esalary = request.form['esalary']
    ephone = request.form['ephone']

    conn = get_db()
    cursor = conn.cursor()
    query = "UPDATE employee SET ename=?, edept=?, esalary=?, ephone=? WHERE eid=?"
    cursor.execute(query, (ename, edept, esalary, ephone, eid))
    conn.commit()
    conn.close()
    return redirect('/view_employee')

@app.route('/delete_employee/<int:eid>')
def delete_employee(eid):
    conn = get_db()
    cursor = conn.cursor()
    query = "DELETE FROM employee WHERE eid=?"
    cursor.execute(query, (eid,))
    conn.commit()
    conn.close()
    return redirect('/view_employee')


if __name__=='__main__': 
  app.run(debug=True)