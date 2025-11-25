from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime
import os

# ---------- Config ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
DB_PATH = os.path.join(BASE_DIR, 'app.db')
TEMPLATE_DIR = os.path.join(PROJECT_ROOT, 'templates')
STATIC_DIR = os.path.join(PROJECT_ROOT, 'static')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__, static_folder=STATIC_DIR, template_folder=TEMPLATE_DIR)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret')

db = SQLAlchemy(app)

# ---------- Models ----------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    role = db.Column(db.String(50), default='researcher')  # admin or researcher
    password_hash = db.Column(db.String(300), nullable=False)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

class Dataset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    filename = db.Column(db.String(300), nullable=True)
    file_url = db.Column(db.String(1000), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    type = db.Column(db.String(100), nullable=True)
    url = db.Column(db.String(1000), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ---------- Helpers ----------
def init_db_and_default_admin():
    db.create_all()
    if User.query.filter_by(role='admin').count() == 0:
        admin = User(name='Admin', email='admin@example.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("Created default admin -> email: admin@example.com password: admin123")

def login_user(user):
    session['user_id'] = user.id
    session['user_role'] = user.role
    session['user_name'] = user.name

def logout_user():
    session.pop('user_id', None)
    session.pop('user_role', None)
    session.pop('user_name', None)

def current_user():
    uid = session.get('user_id')
    if not uid:
        return None
    return User.query.get(uid)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('user_role') != role:
                abort(403)
            return f(*args, **kwargs)
        return decorated
    return decorator

# ---------- Routes: static + uploads ----------
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=False)

# ---------- Public routes ----------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = (request.form.get('username') or request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Logged in", "success")
            return redirect(url_for('admin_dashboard') if user.role == 'admin' else url_for('researcher_dashboard'))
        return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    flash("Logged out", "info")
    return redirect(url_for('index'))

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        pwd = request.form.get('password')
        if not email or not pwd:
            return render_template('signup.html', error="Email & password required")
        if User.query.filter_by(email=email).first():
            return render_template('signup.html', error="Email already registered")
        u = User(name=name, email=email, role='researcher')
        u.set_password(pwd)
        db.session.add(u)
        db.session.commit()
        flash("Account created. Please log in.")
        return redirect(url_for('login'))
    return render_template('signup.html')

# ---------- Dashboards ----------
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user())

@app.route('/admin-dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    users = User.query.order_by(User.id.desc()).all()
    datasets = Dataset.query.order_by(Dataset.uploaded_at.desc()).all()
    return render_template('admin_dashboard.html', user=current_user(), users=users, datasets=datasets)

@app.route('/researcher-dashboard')
@login_required
@role_required('researcher')
def researcher_dashboard():
    uid = session.get('user_id')
    my_datasets = Dataset.query.filter((Dataset.owner_id==uid) | (Dataset.owner_id==None)).order_by(Dataset.uploaded_at.desc()).all()
    return render_template('researcher_dashboard.html', user=current_user(), datasets=my_datasets)

# ---------- Datasets routes ----------
@app.route('/datasets')
@login_required
def datasets_list():
    ds = Dataset.query.order_by(Dataset.uploaded_at.desc()).all()
    return render_template('datasets.html', datasets=ds, user=current_user())

@app.route('/datasets/upload', methods=['GET','POST'])
@login_required
def datasets_upload():
    if request.method == 'POST':
        name = request.form.get('name') or ''
        description = request.form.get('description', '')
        f = request.files.get('file')
        if not f:
            flash("No file selected", "danger")
            return redirect(url_for('datasets_upload'))
        filename = secure_filename(f.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        f.save(save_path)
        file_url = url_for('uploaded_file', filename=filename)
        ds = Dataset(name=(name or filename), description=description, filename=filename, file_url=file_url, owner_id=session.get('user_id'))
        db.session.add(ds)
        db.session.commit()
        flash("Dataset uploaded", "success")
        return redirect(url_for('datasets_list'))
    return render_template('datasets_upload.html')

# ---------- Admin: manage users/projects/resources ----------
@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_users():
    if request.method == 'POST':
        action = request.form.get('action')
        uid = request.form.get('user_id')
        user = User.query.get(uid)
        if not user:
            flash("User not found", "danger")
            return redirect(url_for('admin_users'))
        if action == 'delete':
            db.session.delete(user)
            db.session.commit()
            flash("User deleted", "success")
        elif action == 'promote':
            user.role = 'admin'
            db.session.commit()
            flash("User promoted to admin", "success")
        elif action == 'demote':
            user.role = 'researcher'
            db.session.commit()
            flash("User demoted to researcher", "success")
        return redirect(url_for('admin_users'))
    users = User.query.order_by(User.id.desc()).all()
    return render_template('admin_users.html', users=users, user=current_user())

@app.route('/admin/projects', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_projects():
    if request.method == 'POST':
        title = request.form.get('title') or 'Untitled'
        description = request.form.get('description', '')
        p = Project(title=title, description=description, owner_id=request.form.get('owner_id') or None)
        db.session.add(p)
        db.session.commit()
        flash("Project created", "success")
        return redirect(url_for('admin_projects'))
    projects = Project.query.order_by(Project.created_at.desc()).all()
    users = User.query.order_by(User.id).all()
    return render_template('admin_projects.html', projects=projects, users=users, user=current_user())

@app.route('/admin/projects/<int:pid>/delete', methods=['POST'])
@login_required
@role_required('admin')
def admin_projects_delete(pid):
    p = Project.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    flash("Project deleted", "success")
    return redirect(url_for('admin_projects'))

@app.route('/admin/resources', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_resources():
    if request.method == 'POST':
        name = request.form.get('name') or 'Unnamed'
        r = Resource(name=name, type=request.form.get('type'), url=request.form.get('url'), notes=request.form.get('notes'))
        db.session.add(r)
        db.session.commit()
        flash("Resource added", "success")
        return redirect(url_for('admin_resources'))
    resources = Resource.query.order_by(Resource.created_at.desc()).all()
    return render_template('admin_resources.html', resources=resources, user=current_user())

@app.route('/admin/resources/<int:rid>/delete', methods=['POST'])
@login_required
@role_required('admin')
def admin_resources_delete(rid):
    r = Resource.query.get_or_404(rid)
    db.session.delete(r)
    db.session.commit()
    flash("Resource deleted", "success")
    return redirect(url_for('admin_resources'))

# ---------- Dev helpers ----------
@app.route('/create_user', methods=['GET','POST'])
def create_user():
    if User.query.count() > 5:
        return "create_user disabled", 403
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        role = request.form.get('role','researcher')
        pwd = request.form.get('password')
        if not email or not pwd:
            return "email + password required", 400
        if User.query.filter_by(email=email).first():
            return "user exists", 400
        u = User(name=name, email=email, role=role)
        u.set_password(pwd)
        db.session.add(u)
        db.session.commit()
        return f"Created {email}"
    return """
    <form method="post">
      name: <input name="name"><br>
      email: <input name="email"><br>
      role: <select name="role"><option>researcher</option><option>admin</option></select><br>
      password: <input name="password" type="password"><br>
      <button>Create</button>
    </form>
    """

@app.route('/routes')
def show_routes():
    return "<br>".join(sorted(str(r) for r in app.url_map.iter_rules()))

# ---------- Start ----------
if __name__ == '__main__':
    init_db_and_default_admin()
    print("Starting app with DB at:", DB_PATH)
    print("Routes:", sorted(str(r) for r in app.url_map.iter_rules()))
    app.run(debug=True, host='127.0.0.1', port=5000)