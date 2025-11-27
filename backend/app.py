from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import db, User

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Import blueprints
from auth import auth_bp
from admin import admin_bp
from researcher import researcher_bp

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(researcher_bp)

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

def index():
    return render_template('index.html', current_year=datetime.utcnow().year)

@app.route('/api/status')
def api_status():
    return {'status': 'ok', 'message': 'Backend is running'}

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(researcher_bp)

# debug: show all endpoints
for rule in app.url_map.iter_rules():
    print(rule.endpoint, "->", rule)

if __name__ == "__main__":
    app.run(debug=True)


