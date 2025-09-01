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
│   │   └── dashboard.html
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

## Troubleshooting

### Blank `/login` page

If you see a blank page at `/login`, check the following:

- Ensure `app/templates/login.html` exists and contains the correct HTML for the login form.
- The `templates` directory should be inside the `app` directory.
- Restart the Flask server after adding or editing templates.

## Features

- Modular structure with Blueprints for authentication, main, and system routes.
- Application factory pattern for scalability.
- User authentication with Flask-Login (mock user store).
- Health and metrics endpoints for system monitoring.

## Default Credentials

- **Username:** admin
- **Password:** password

## License

MIT License

