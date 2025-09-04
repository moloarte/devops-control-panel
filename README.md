# restoreUI

A scalable, modular Flask web application using the application factory pattern and Blueprints.

## Project Structure

```
restoreUI/
│
├── app/
│   ├── __init__.py
│   ├── templates/
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   └── view_chain.html
│   ├── main/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── auth/
│   │   ├── __init__.py
│   │   └── routes.py
│   └── system/
│       ├── __init__.py
│       └── routes.py
├── config.py
├── run.py
├── .env
├── requirements.txt
└── README.md
```

## Setup

1. **Clone the repository** and navigate to the project directory.

2. **Create a virtual environment** (recommended):

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Set environment variables**:

   - Copy `.env` and set `FLASK_SECRET_KEY` as needed.

## How to Launch

To start the application locally, run:

```bash
python run.py
```

The app will be available at [http://localhost:5001](http://localhost:5001).

## Features

- Modular structure with Blueprints for authentication, main, and system routes
- Application factory pattern for scalability
- User authentication with Flask-Login (mock user store)
- Custom process chain creation and execution
- Global and chain-specific variables
- Configuration export/import using encryption
- Health and metrics endpoints for system monitoring

### Process Chains

The application allows you to:
- Create named process chains
- Add custom process steps to each chain
- Insert new steps before or after existing ones
- Visualize process chains and their execution order
- Track process status (pending, running, completed)
- View execution output and logs for each step
- Execute individual steps or entire chains
- Restart/reset individual process steps

### Variables Management

The application provides two types of variables:

1. **Global Variables**: Available to all process chains
   - Created and managed from the dashboard
   - Read-only in the chain view

2. **Chain-Specific Variables**: Only available to a specific chain
   - Created and managed from the chain view
   - Can override global variables for that specific chain

#### Using Variables in Processes

You can reference variables in your process steps using the `${variable_name}` syntax:

- Example: "Connect to server at `${server_address}` on port `${port}`"
- During execution, the variables will be replaced with their actual values
- Chain variables take precedence over global variables with the same name

### Configuration Export/Import

The application provides a way to export and import your entire configuration:

- **Salt Key**: Set a secure salt key to encrypt/decrypt configuration data
- **Export**: Download an encrypted file containing all chains and variables
- **Import**: Upload a previously exported configuration file
- **Security**: Configuration files are encrypted/decrypted using the salt key

This feature allows you to:
- Back up your configuration
- Transfer configurations between environments
- Share process chains with others (who have the salt key)
- Restore previous states

#### Workflow:

1. Create a new chain with a name
2. Add custom process steps with names and descriptions
3. Insert additional steps before or after existing ones as needed
4. Define chain-specific variables as needed
5. Reference global variables when necessary
6. View the chain with all its steps and variables
7. Execute individual steps or the entire chain
8. Monitor process status
9. Restart steps as needed
10. Export configuration for backup or sharing

## Default Credentials

- **Username:** admin
- **Password:** password

## Troubleshooting

### Blank `/login` page

If you see a blank page at `/login`, check the following:

- Ensure `app/templates/login.html` exists and contains the correct HTML for the login form.
- The `templates` directory should be inside the `app` directory.
- Restart the Flask server after adding or editing templates.

## License

MIT License
