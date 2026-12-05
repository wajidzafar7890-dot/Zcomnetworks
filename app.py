import os, sqlite3, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import check_password_hash, generate_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(APP_DIR, "zcom.db"))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "0") == "1"
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

DEFAULT_PACKAGES = [
    ("10", "1500", "For everyday browsing and messaging"),
    ("15", "2000", "For browsing and HD entertainment"),
    ("20", "2500", "For connected homes and streaming"),
    ("25", "3000", "For multiple devices and video calls"),
    ("30", "3500", "For smooth family entertainment"),
    ("40", "4000", "For heavier daily internet use"),
    ("50", "5000", "For high-demand homes and users"),
    ("70", "12000", "For premium high-speed connectivity"),
    ("100", "15000", "For demanding home or business use"),
]

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            speed TEXT NOT NULL, price TEXT NOT NULL, description TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL
        )""")
        defaults = {
            "brand": "Zcom Networks",
            "tagline": "Fast Internet. Better Connections.",
            "intro": "Reliable fiber internet for your home, entertainment, education and business.",
            "connection_fee": "Rs. 500",
            "offer_title": "Free Wire + Device",
            "offer_text": "Ask our team about current connection offers and availability.",
            "phone": "",
            "whatsapp": "",
            "address": "Add your office address here",
            "support": "Contact us for support and package information",
        }
        for k, v in defaults.items():
            con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k,v))
        count = con.execute("SELECT COUNT(*) FROM packages").fetchone()[0]
        if count == 0:
            for i, item in enumerate(DEFAULT_PACKAGES):
                con.execute("INSERT INTO packages(speed,price,description,sort_order) VALUES(?,?,?,?)", (*item,i))
        if con.execute("SELECT COUNT(*) FROM admins").fetchone()[0] == 0:
            username = os.environ.get("ADMIN_USERNAME", "admin")
            password = os.environ.get("ADMIN_PASSWORD", "Zcom@ChangeMe123")
            con.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)",
                        (username, generate_password_hash(password)))

init_db()

def setting(key):
    with db() as con:
        row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else ""

def get_settings():
    with db() as con:
        return {r["key"]: r["value"] for r in con.execute("SELECT key,value FROM settings")}

def get_packages():
    with db() as con:
        return con.execute("SELECT * FROM packages ORDER BY sort_order,id").fetchall()

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]

@app.context_processor
def inject_csrf():
    return {"csrf_token": csrf_token}

@app.before_request
def check_csrf():
    if request.method == "POST":
        token = session.get("_csrf")
        supplied = request.form.get("_csrf")
        if not token or not supplied or not secrets.compare_digest(token, supplied):
            abort(400, "Invalid form token. Please reload and try again.")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    return render_template("home.html", s=get_settings(), packages=get_packages())

@app.route("/admin/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        with db() as con:
            admin = con.execute("SELECT * FROM admins WHERE username=?", (username,)).fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["username"] = admin["username"]
            flash("Login successful.", "success")
            return redirect(url_for("dashboard"))
        flash("Username or password is incorrect.", "error")
    return render_template("login.html")

@app.route("/admin/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@login_required
def dashboard():
    return render_template("admin.html", s=get_settings(), packages=get_packages())

@app.route("/admin/save-settings", methods=["POST"])
@login_required
def save_settings():
    keys = ["brand","tagline","intro","connection_fee","offer_title","offer_text","phone","whatsapp","address","support"]
    with db() as con:
        for key in keys:
            value = request.form.get(key, "").strip()
            con.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key,value))
    flash("Website details saved.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/package/add", methods=["POST"])
@login_required
def add_package():
    with db() as con:
        con.execute("INSERT INTO packages(speed,price,description,sort_order) VALUES(?,?,?,?)",
                    (request.form.get("speed","").strip(), request.form.get("price","").strip(),
                     request.form.get("description","").strip(), 999))
    flash("Package added.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/package/<int:package_id>/update", methods=["POST"])
@login_required
def update_package(package_id):
    with db() as con:
        con.execute("UPDATE packages SET speed=?,price=?,description=? WHERE id=?",
                    (request.form.get("speed","").strip(), request.form.get("price","").strip(),
                     request.form.get("description","").strip(), package_id))
    flash("Package updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/package/<int:package_id>/delete", methods=["POST"])
@login_required
def delete_package(package_id):
    with db() as con:
        con.execute("DELETE FROM packages WHERE id=?", (package_id,))
    flash("Package deleted.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/password", methods=["POST"])
@login_required
def change_password():
    current = request.form.get("current_password","")
    new = request.form.get("new_password","")
    if len(new) < 12:
        flash("New password must be at least 12 characters.", "error")
        return redirect(url_for("dashboard"))
    with db() as con:
        admin = con.execute("SELECT * FROM admins WHERE id=?", (session["admin_id"],)).fetchone()
        if not admin or not check_password_hash(admin["password_hash"], current):
            flash("Current password is incorrect.", "error")
            return redirect(url_for("dashboard"))
        con.execute("UPDATE admins SET password_hash=? WHERE id=?",
                    (generate_password_hash(new), session["admin_id"]))
    flash("Password changed successfully.", "success")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
