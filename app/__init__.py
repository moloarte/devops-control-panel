from flask import Flask
from flask_login import LoginManager, UserMixin

from config import Config

login_manager = LoginManager()
login_manager.login_view = 'auth.login'

# Mock user store
USERS = {
    'admin': {'id': 'admin', 'password': 'password'}
}

# Mock process store
PROCESSES = {
    'process1': {'id': 'process1', 'name': 'Data Extraction', 'description': 'Extract data from source'},
    'process2': {'id': 'process2', 'name': 'Data Transformation', 'description': 'Transform data format'},
    'process3': {'id': 'process3', 'name': 'Data Loading', 'description': 'Load data to destination'},
    'process4': {'id': 'process4', 'name': 'Data Validation', 'description': 'Validate data integrity'}
}

# Store for process chains
PROCESS_CHAINS = {}

# Store for global variables
GLOBAL_VARIABLES = {}

# Salt key for configuration export/import
SALT_KEY = None

class User(UserMixin):
    def __init__(self, id):
        self.id = id

    def get_id(self):
        return self.id

@login_manager.user_loader
def load_user(user_id):
    if user_id in USERS:
        return User(user_id)
    return None

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    login_manager.init_app(app)

    from app.main.routes import main_bp
    from app.auth.routes import auth_bp
    from app.system.routes import system_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(system_bp)

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5001, debug=True)
