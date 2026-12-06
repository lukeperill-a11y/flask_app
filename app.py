# Step 1: Import necessary libraries and modules
import os
import uuid
from functools import wraps
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import (LoginManager, login_user, login_required,
                         logout_user, current_user)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError

# Step 2: Import forms and models
from werkzeug.utils import secure_filename
from forms import RegisterForm, LoginForm, ProfileForm
from models import db, User, Student

# Step 3: Initialize Flask app with instance-relative config
app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)

# Step 4: Debug logs for development (optional)
static_folder_path = app.static_folder
print(f"DEBUG: Current working directory: {os.getcwd()}")
print(f"DEBUG: Flask static folder: {static_folder_path}")
for rel in (('css', 'style.css'), ('images', 'TUP.png')):
    p = os.path.join(static_folder_path, *rel)
    print(f"DEBUG: {p} exists? {os.path.exists(p)}")

# Step 5: Configuration
app.config['SECRET_KEY'] = 'my-secret-key'   # change for real deployments
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + \
    os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024   # 2 MB limit
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
ALLOWED_EXT = {'jpg', 'jpeg', 'png'}
ALLOWED_MIME = {'image/jpeg', 'image/png'}

# Step 6: Initialize database and login manager
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


# Step 7: User loader required by Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def admin_required(f):
    """Exercise 1: only admins may pass; viewers get a permission warning."""
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            flash("Permission denied: admin access required.")
            return redirect(url_for('students'))
        return f(*args, **kwargs)
    return wrapper


# Step 8: Routes
@app.route('/')
def home():
    return render_template('home.html', name="Luke Daniel P. Perilla",
                           section="BSECE 1C")


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        # Prevent duplicate email registration
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(form.password.data)
        user = User(email=form.email.data, password=hashed_pw,
                    role=form.role.data)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        print("Form submitted!")
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))
        flash("Invalid email or password.")
    elif request.method == 'POST':
        print("Validation failed.")
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))


@app.route('/students')
@login_required
def students():
    # Sorted alphabetically by full name
    student_list = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=student_list)


@app.route('/add-student', methods=['POST'])
@admin_required
def add_student():
    name = request.form['name'].strip()
    email = request.form['email'].strip()
    try:
        db.session.add(Student(full_name=name, email=email))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("A student with that email already exists.")
    return redirect(url_for('students'))


@app.route('/delete-student/<int:id>')
@admin_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    return redirect(url_for('students'))


# Exercise 2: profile management with image upload
def allowed_file(file):
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    return ext in ALLOWED_EXT and file.mimetype in ALLOWED_MIME


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm(display_name=current_user.display_name)
    if form.validate_on_submit():
        user = db.session.get(User, current_user.id)   # only edit own profile
        user.display_name = form.display_name.data.strip()
        file = form.image.data
        if file and file.filename:
            if not allowed_file(file):
                flash("Invalid file type. Use .jpg, .jpeg or .png.")
                return redirect(url_for('profile'))
            safe = secure_filename(file.filename)
            filename = f"{user.id}_{uuid.uuid4().hex[:8]}_{safe}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            # remove the old picture
            if user.image_filename:
                old = os.path.join(app.config['UPLOAD_FOLDER'], user.image_filename)
                if os.path.exists(old):
                    os.remove(old)
            user.image_filename = filename
        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))
    return render_template('profile.html', form=form, user=current_user)


@app.errorhandler(413)
def too_large(e):
    flash("File too large (max 2 MB).")
    return redirect(url_for('profile'))


# Custom 404 handler
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


# Create tables if they don't exist yet
with app.app_context():
    db.create_all()

# Step 9: Run
if __name__ == '__main__':
    app.run(debug=True)
