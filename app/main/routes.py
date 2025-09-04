from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, send_file
from flask_login import login_required, current_user
import uuid, time, re, json, base64, os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from io import BytesIO
from app import PROCESSES, PROCESS_CHAINS, GLOBAL_VARIABLES, SALT_KEY

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html',
                          user=current_user,
                          chains=PROCESS_CHAINS,
                          global_vars=GLOBAL_VARIABLES)

@main_bp.route('/create_chain', methods=['POST'])
@login_required
def create_chain():
    chain_name = request.form.get('chain_name')

    if not chain_name:
        flash('Please provide a chain name', 'danger')
        return redirect(url_for('main.dashboard'))

    # Create a unique ID for the chain
    chain_id = str(uuid.uuid4())

    # Store the chain with empty process list and variables dictionary
    PROCESS_CHAINS[chain_id] = {
        'id': chain_id,
        'name': chain_name,
        'processes': [],
        'variables': {},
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
                              chain=PROCESS_CHAINS[chain_id],
                              global_vars=GLOBAL_VARIABLES)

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
        'last_run': None,
        'output': []  # Add output array to store execution logs
    }

    # Add to the chain's processes list
    PROCESS_CHAINS[chain_id]['processes'].append(new_step)

    flash(f'Step "{step_name}" added to the chain', 'success')
    return redirect(url_for('main.view_chain', chain_id=chain_id))

@main_bp.route('/insert_step/<chain_id>', methods=['POST'])
@login_required
def insert_step(chain_id):
    if chain_id not in PROCESS_CHAINS:
        flash('Process chain not found', 'danger')
        return redirect(url_for('main.dashboard'))

    step_name = request.form.get('step_name')
    step_description = request.form.get('step_description')
    position = request.form.get('position')  # 'before' or 'after'
    reference_index = request.form.get('reference_index')

    if not step_name:
        flash('Step name is required', 'danger')
        return redirect(url_for('main.view_chain', chain_id=chain_id))

    if not position or not reference_index:
        flash('Position and reference step are required', 'danger')
        return redirect(url_for('main.view_chain', chain_id=chain_id))

    try:
        reference_index = int(reference_index)
        processes = PROCESS_CHAINS[chain_id]['processes']

        if reference_index < 0 or reference_index >= len(processes):
            flash('Invalid reference step', 'danger')
            return redirect(url_for('main.view_chain', chain_id=chain_id))

        # Create a new custom process step
        new_step = {
            'id': f'step_{uuid.uuid4()}',
            'name': step_name,
            'description': step_description or 'No description provided',
            'status': 'pending',
            'last_run': None,
            'output': []  # Add output array for execution logs
        }

        # Insert at the appropriate position
        if position == 'before':
            PROCESS_CHAINS[chain_id]['processes'].insert(reference_index, new_step)
            flash(f'Step "{step_name}" inserted before step {reference_index + 1}', 'success')
        else:  # 'after'
            PROCESS_CHAINS[chain_id]['processes'].insert(reference_index + 1, new_step)
            flash(f'Step "{step_name}" inserted after step {reference_index + 1}', 'success')

    except Exception as e:
        flash(f'Error inserting step: {str(e)}', 'danger')

    return redirect(url_for('main.view_chain', chain_id=chain_id))

def substitute_variables(text, chain_id):
    """Replace variable references ${var_name} with their values"""
    if not text:
        return text

    # Get chain variables and global variables
    chain_vars = PROCESS_CHAINS[chain_id]['variables'] if chain_id in PROCESS_CHAINS else {}

    # Find all variable references
    var_pattern = re.compile(r'\${([^}]+)}')

    def replace_var(match):
        var_name = match.group(1)
        # Chain variables take precedence over global variables
        if var_name in chain_vars:
            return str(chain_vars[var_name])
        elif var_name in GLOBAL_VARIABLES:
            return str(GLOBAL_VARIABLES[var_name])
        else:
            return f"${{{var_name}}}"  # Keep the original if variable not found

    return var_pattern.sub(replace_var, text)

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

        # Get the process step and prepare for execution
        process = processes[step_index]
        process['status'] = 'running'

        # Clear previous output
        process['output'] = []

        # Substitute variables in process description
        execution_description = substitute_variables(process['description'], chain_id)

        # Log the start of execution
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        process['output'].append(f"[{timestamp}] Starting execution of '{process['name']}'")
        process['output'].append(f"[{timestamp}] Description: {execution_description}")

        # Simulate work with progress updates
        for i in range(1, 4):
            time.sleep(0.5)
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            process['output'].append(f"[{timestamp}] Processing step {i}/3...")

        # Complete the execution
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        process['output'].append(f"[{timestamp}] Execution completed successfully")

        # Update status
        process['status'] = 'completed'
        process['last_run'] = time.strftime("%Y-%m-%d %H:%M:%S")

        flash(f'Process step "{process["name"]}" executed successfully', 'success')
    except Exception as e:
        error_msg = str(e)
        if 'process' in locals():  # Make sure process is defined
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            process['output'].append(f"[{timestamp}] ERROR: {error_msg}")
            process['status'] = 'failed'
        flash(f'Error executing process: {error_msg}', 'danger')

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
        # We keep the output history but add a reset message
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        if 'output' not in processes[step_index]:
            processes[step_index]['output'] = []
        processes[step_index]['output'].append(f"[{timestamp}] Process reset to pending state")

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

            # Clear previous output
            process['output'] = []

            # Substitute variables in process description
            execution_description = substitute_variables(process['description'], chain_id)

            # Log the start of execution
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            process['output'].append(f"[{timestamp}] Starting execution of chain step {i+1}: '{process['name']}'")
            process['output'].append(f"[{timestamp}] Description: {execution_description}")

            # Simulate work with progress updates
            for j in range(1, 3):
                time.sleep(0.2)
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                process['output'].append(f"[{timestamp}] Processing sub-step {j}/2...")

            # Complete the execution
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            process['output'].append(f"[{timestamp}] Step completed successfully")

            process['status'] = 'completed'
            process['last_run'] = time.strftime("%Y-%m-%d %H:%M:%S")

        flash(f'Chain "{chain["name"]}" executed successfully', 'success')
        return redirect(url_for('main.view_chain', chain_id=chain_id))

    flash('Process chain not found', 'danger')
    return redirect(url_for('main.dashboard'))

@main_bp.route('/view_step_output/<chain_id>/<step_index>')
@login_required
def view_step_output(chain_id, step_index):
    """API endpoint to fetch process step output"""
    if chain_id not in PROCESS_CHAINS:
        return jsonify({'error': 'Process chain not found'}), 404

    try:
        step_index = int(step_index)
        processes = PROCESS_CHAINS[chain_id]['processes']

        if step_index < 0 or step_index >= len(processes):
            return jsonify({'error': 'Invalid step index'}), 404

        process = processes[step_index]
        output = process.get('output', [])

        return jsonify({
            'step_name': process['name'],
            'status': process['status'],
            'output': output
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@main_bp.route('/add_global_variable', methods=['POST'])
@login_required
def add_global_variable():
    var_name = request.form.get('var_name')
    var_value = request.form.get('var_value')

    if not var_name:
        flash('Variable name is required', 'danger')
        return redirect(url_for('main.dashboard'))

    # Add or update the global variable
    GLOBAL_VARIABLES[var_name] = var_value

    flash(f'Global variable "{var_name}" added/updated successfully', 'success')
    return redirect(url_for('main.dashboard'))

@main_bp.route('/delete_global_variable/<var_name>', methods=['POST'])
@login_required
def delete_global_variable(var_name):
    if var_name in GLOBAL_VARIABLES:
        del GLOBAL_VARIABLES[var_name]
        flash(f'Global variable "{var_name}" deleted', 'success')
    else:
        flash(f'Global variable "{var_name}" not found', 'danger')

    return redirect(url_for('main.dashboard'))

@main_bp.route('/add_chain_variable/<chain_id>', methods=['POST'])
@login_required
def add_chain_variable(chain_id):
    if chain_id not in PROCESS_CHAINS:
        flash('Process chain not found', 'danger')
        return redirect(url_for('main.dashboard'))

    var_name = request.form.get('var_name')
    var_value = request.form.get('var_value')

    if not var_name:
        flash('Variable name is required', 'danger')
        return redirect(url_for('main.view_chain', chain_id=chain_id))

    # Add or update the chain-specific variable
    PROCESS_CHAINS[chain_id]['variables'][var_name] = var_value

    flash(f'Chain variable "{var_name}" added/updated successfully', 'success')
    return redirect(url_for('main.view_chain', chain_id=chain_id))

@main_bp.route('/delete_chain_variable/<chain_id>/<var_name>', methods=['POST'])
@login_required
def delete_chain_variable(chain_id, var_name):
    if chain_id not in PROCESS_CHAINS:
        flash('Process chain not found', 'danger')
        return redirect(url_for('main.dashboard'))

    if var_name in PROCESS_CHAINS[chain_id]['variables']:
        del PROCESS_CHAINS[chain_id]['variables'][var_name]
        flash(f'Chain variable "{var_name}" deleted', 'success')
    else:
        flash(f'Chain variable "{var_name}" not found', 'danger')

    return redirect(url_for('main.view_chain', chain_id=chain_id))

def generate_key(salt_key):
    """Generate encryption key from salt key"""
    if not salt_key:
        return None

    # Convert string to bytes
    salt = salt_key.encode('utf-8')
    # Use PBKDF2 to derive a key from the password
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(salt))
    return key

@main_bp.route('/set_salt_key', methods=['POST'])
@login_required
def set_salt_key():
    global SALT_KEY
    salt_key = request.form.get('salt_key')

    if not salt_key:
        flash('Salt key cannot be empty', 'danger')
        return redirect(url_for('main.dashboard'))

    SALT_KEY = salt_key
    flash('Salt key has been set successfully', 'success')
    return redirect(url_for('main.dashboard'))

@main_bp.route('/export_config')
@login_required
def export_config():
    global SALT_KEY

    if not SALT_KEY:
        flash('Please set a salt key before exporting', 'danger')
        return redirect(url_for('main.dashboard'))

    try:
        # Prepare configuration data
        config = {
            'chains': PROCESS_CHAINS,
            'global_variables': GLOBAL_VARIABLES
        }

        # Convert to JSON
        config_json = json.dumps(config, indent=2)

        # Encrypt the configuration
        key = generate_key(SALT_KEY)
        fernet = Fernet(key)
        encrypted_config = fernet.encrypt(config_json.encode('utf-8'))

        # Create a BytesIO object for the file
        buffer = BytesIO()
        buffer.write(encrypted_config)
        buffer.seek(0)

        # Send the file for download
        return send_file(
            buffer,
            mimetype='application/octet-stream',
            as_attachment=True,
            download_name='restoreui_config.enc'
        )

    except Exception as e:
        flash(f'Error exporting configuration: {str(e)}', 'danger')
        return redirect(url_for('main.dashboard'))

@main_bp.route('/import_config', methods=['POST'])
@login_required
def import_config():
    global SALT_KEY, PROCESS_CHAINS, GLOBAL_VARIABLES

    if not SALT_KEY:
        flash('Please set a salt key before importing', 'danger')
        return redirect(url_for('main.dashboard'))

    if 'config_file' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('main.dashboard'))

    config_file = request.files['config_file']

    if config_file.filename == '':
        flash('No selected file', 'danger')
        return redirect(url_for('main.dashboard'))

    try:
        # Read and decrypt the file
        encrypted_data = config_file.read()
        key = generate_key(SALT_KEY)
        fernet = Fernet(key)
        decrypted_data = fernet.decrypt(encrypted_data).decode('utf-8')

        # Parse the JSON
        config = json.loads(decrypted_data)

        # Update the application state
        PROCESS_CHAINS = config.get('chains', {})
        GLOBAL_VARIABLES = config.get('global_variables', {})

        flash('Configuration imported successfully', 'success')
    except Exception as e:
        flash(f'Error importing configuration: {str(e)}', 'danger')

    return redirect(url_for('main.dashboard'))
