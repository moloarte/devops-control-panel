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
- Health and metrics endpoints for system monitoring

### Process Chains

The application allows you to:
- Create named process chains
- Add custom process steps to each chain
- Visualize process chains and their execution order
- Track process status (pending, running, completed)
- Execute individual steps or entire chains
- Restart/reset individual process steps

#### Workflow:

1. Create a new chain with a name
2. Add custom process steps with names and descriptions
3. View the chain with all its steps
4. Execute individual steps or the entire chain
5. Monitor process status
6. Restart steps as needed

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
