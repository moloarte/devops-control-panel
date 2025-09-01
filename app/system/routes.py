from flask import Blueprint, jsonify

system_bp = Blueprint('system', __name__)

@system_bp.route('/health')
def health():
    return jsonify({'status': 'ok'})

@system_bp.route('/metrics')
def metrics():
    return jsonify({'metrics': 'not_implemented'})

