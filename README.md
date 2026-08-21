# PolicyFlow — Policy Reminder & Payment Tracker

A production-oriented Flask starter implementing the supplied Policy Reminder & Payment Tracker specification.

## Included

- User registration/login/logout
- Password hashing
- Per-user policy isolation and authorization
- Persistent SQL database through SQLAlchemy
- LIC / SBI / Vehicle / Other categories
- Monthly / Quarterly / Half-Yearly / Yearly frequencies
- Safe month-end due-date calculation
- Automatic status: Paid / Due Soon / Overdue
- Policy CRUD
- Actual payment-date recording
- Automatic next due date after payment
- Search, filtering and sorting
- Upcoming-payment ordering
- Responsive dashboard and detail views
- Additional notes/details
- Confirmation before delete

## Run locally

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env  # macOS/Linux

python run.py
```

Open http://127.0.0.1:5000

## Deploy

This is a Flask application, so it does not use a static root `index.html` as its server entry point. The Flask route `/` is the main page and renders `app/templates/index.html`; `wsgi.py` exposes the application to a production WSGI server. The `/health` endpoint can be used as a deployment health check.

Do not upload this project as a static site to Netlify. Netlify's drag-and-drop hosting does not run Python or Flask, which causes the displayed 404 page. Use a Python web service such as Render, Railway, or PythonAnywhere and configure its start command as shown below.

For Render, create a new Blueprint from this repository or use:

```text
Build command: pip install -r requirements.txt
Start command: gunicorn wsgi:app
```

Set `SECRET_KEY` to a strong generated value. Set `DATABASE_URL` to a persistent PostgreSQL database URL in production. Do not deploy the included `.env` file or use SQLite for production data.

## Production notes

- Replace SECRET_KEY with a strong secret.
- Use PostgreSQL/MySQL instead of SQLite for production.
- Put the database URL and secrets in environment variables.
- Run behind HTTPS and a production WSGI server.
- Configure production CORS if a separate frontend is introduced.
- Reminder delivery should be connected to a real scheduler/email/browser notification service before claiming external reminders are active.

The UI and scope are based on the supplied specification. The source requires persistent database storage and user-scoped authorization rather than browser-only storage.
