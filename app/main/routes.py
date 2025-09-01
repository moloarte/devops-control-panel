from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

@main_bp.route('/launch_process', methods=['POST'])
@login_required
def launch_process():
    # Placeholder for launching a process
    flash('Process launched!', 'success')
    return redirect(url_for('main.dashboard'))

