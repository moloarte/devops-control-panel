from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
import uuid, time
from app import PROCESSES, PROCESS_CHAINS

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html',
                          user=current_user,
                          chains=PROCESS_CHAINS)

@main_bp.route('/create_chain', methods=['POST'])
@login_required
def create_chain():
    chain_name = request.form.get('chain_name')

    if not chain_name:
        flash('Please provide a chain name', 'danger')
        return redirect(url_for('main.dashboard'))

    # Create a unique ID for the chain
    chain_id = str(uuid.uuid4())

    # Store the chain with empty process list
    PROCESS_CHAINS[chain_id] = {
        'id': chain_id,
        'name': chain_name,
        'processes': [],
        'created_by': current_user.id
    }

    flash(f'Process chain "{chain_name}" created successfully!', 'success')
    return redirect(url_for('main.view_chain', chain_id=chain_id))

@main_bp.route('/view_chain/<chain_id>')
@login_required
def view_chain(chain_id):
    if chain_id in PROCESS_CHAINS:
        return render_template('view_chain.html',
                              user=current_user,
                              chain=PROCESS_CHAINS[chain_id])

    flash('Process chain not found', 'danger')
    return redirect(url_for('main.dashboard'))

@main_bp.route('/add_step/<chain_id>', methods=['POST'])
@login_required
def add_step(chain_id):
    if chain_id not in PROCESS_CHAINS:
        flash('Process chain not found', 'danger')
        return redirect(url_for('main.dashboard'))

    step_name = request.form.get('step_name')
    step_description = request.form.get('step_description')

    if not step_name:
        flash('Step name is required', 'danger')
        return redirect(url_for('main.view_chain', chain_id=chain_id))

    # Create a new custom process step
    new_step = {
        'id': f'step_{uuid.uuid4()}',
        'name': step_name,
        'description': step_description or 'No description provided',
        'status': 'pending',  # Add initial status
        'last_run': None
    }

    # Add to the chain's processes list
    PROCESS_CHAINS[chain_id]['processes'].append(new_step)

    flash(f'Step "{step_name}" added to the chain', 'success')
    return redirect(url_for('main.view_chain', chain_id=chain_id))

@main_bp.route('/execute_step/<chain_id>/<step_index>', methods=['POST'])
@login_required
def execute_step(chain_id, step_index):
    if chain_id not in PROCESS_CHAINS:
        flash('Process chain not found', 'danger')
        return redirect(url_for('main.dashboard'))

    try:
        step_index = int(step_index)
        processes = PROCESS_CHAINS[chain_id]['processes']

        if step_index < 0 or step_index >= len(processes):
            flash('Invalid process step', 'danger')
            return redirect(url_for('main.view_chain', chain_id=chain_id))

        # Simulate execution
        processes[step_index]['status'] = 'running'
        time.sleep(1)  # Simulate work
        processes[step_index]['status'] = 'completed'
        processes[step_index]['last_run'] = time.strftime("%Y-%m-%d %H:%M:%S")

        flash(f'Process step "{processes[step_index]["name"]}" executed successfully', 'success')
    except Exception as e:
        flash(f'Error executing process: {str(e)}', 'danger')

    return redirect(url_for('main.view_chain', chain_id=chain_id))

@main_bp.route('/restart_step/<chain_id>/<step_index>', methods=['POST'])
@login_required
def restart_step(chain_id, step_index):
    if chain_id not in PROCESS_CHAINS:
        flash('Process chain not found', 'danger')
        return redirect(url_for('main.dashboard'))

    try:
        step_index = int(step_index)
        processes = PROCESS_CHAINS[chain_id]['processes']

        if step_index < 0 or step_index >= len(processes):
            flash('Invalid process step', 'danger')
            return redirect(url_for('main.view_chain', chain_id=chain_id))

        # Reset the step to pending status
        processes[step_index]['status'] = 'pending'

        flash(f'Process step "{processes[step_index]["name"]}" reset to pending', 'success')
    except Exception as e:
        flash(f'Error restarting process: {str(e)}', 'danger')

    return redirect(url_for('main.view_chain', chain_id=chain_id))

@main_bp.route('/execute_chain/<chain_id>', methods=['POST'])
@login_required
def execute_chain(chain_id):
    if chain_id in PROCESS_CHAINS:
        chain = PROCESS_CHAINS[chain_id]

        if not chain['processes']:
            flash('Cannot execute empty chain', 'danger')
            return redirect(url_for('main.view_chain', chain_id=chain_id))

        # Execute each process in the chain
        for i, process in enumerate(chain['processes']):
            process['status'] = 'running'
            time.sleep(0.5)  # Simulate work
            process['status'] = 'completed'
            process['last_run'] = time.strftime("%Y-%m-%d %H:%M:%S")

        flash(f'Chain "{chain["name"]}" executed successfully', 'success')
        return redirect(url_for('main.view_chain', chain_id=chain_id))

    flash('Process chain not found', 'danger')
    return redirect(url_for('main.dashboard'))
