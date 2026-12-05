ZCOM NETWORKS WEBSITE
====================

Project contents
- app.py: Flask website and admin backend
- templates/: public website, admin panel and login page
- static/style.css: responsive styling
- requirements.txt: Python dependencies
- Procfile: production web-server command

RUN ON WINDOWS
1. Install Python 3.10 or newer.
2. Extract this ZIP into a folder.
3. Open that folder in File Explorer, click the address bar, type cmd and press Enter.
4. Run: py -m venv .venv
5. Run: .venv\Scripts\activate
6. Run: pip install -r requirements.txt
7. Run: python app.py
8. Open http://127.0.0.1:5000

ADMIN PANEL
http://127.0.0.1:5000/admin/login
Initial username: admin
Initial password: Zcom@ChangeMe123
Immediately log in and change this password in the Admin Panel.

PUBLISHING
This is a Python/Flask application, not a static-only website. It needs a Python host
that supports a production WSGI server (Gunicorn). Configure these environment variables
on the host before publishing:
SECRET_KEY = a long random secret
ADMIN_USERNAME = your admin username
ADMIN_PASSWORD = a strong password (at least 12 characters)
COOKIE_SECURE = 1

IMPORTANT DATABASE NOTE
The website stores its editable settings and package list in SQLite (zcom.db).
Choose hosting with persistent disk/storage and set DATABASE_PATH to that disk location.
Without persistent storage, edits can be lost when a free host restarts or redeploys.
Connect your custom domain only after the app is running successfully on the host.
