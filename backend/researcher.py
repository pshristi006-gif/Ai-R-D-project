from flask import Blueprint, render_template, session, redirect, url_for
researcher_bp = Blueprint('researcher', __name__, url_prefix='/researcher')
@researcher_bp.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('researchers_dashboard.html')