import os, sqlite3, secrets, io, base64
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
import qrcode
from urllib.parse import urlparse

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")

DB = "qsoft.db"
QR_DIR = "static/qrcodes"
os.makedirs(QR_DIR, exist_ok=True)

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS urls(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            code TEXT UNIQUE,
            long_url TEXT,
            clicks INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS qr_codes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            data TEXT,
            filename TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    con.commit(); con.close()
init_db()

def current_user():
    return session.get("user_email")

@app.context_processor
def inject_user():
    return dict(user=current_user())

# ---------- auth ----------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        pw = request.form["password"]
        try:
            con = db()
            con.execute("INSERT INTO users(email,password) VALUES(?,?)",(email,pw))
            con.commit(); con.close()
            flash("Account created. Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        pw = request.form["password"]
        con = db()
        u = con.execute("SELECT * FROM users WHERE email=? AND password=?",(email,pw)).fetchone()
        con.close()
        if u:
            session["user_email"] = u["email"]
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# ---------- public ----------
@app.route("/")
@app.route("/home")
def home(): return render_template("home.html")

@app.route("/about")
def about(): return render_template("about.html")

@app.route("/contact", methods=["GET","POST"])
def contact():
    if request.method == "POST":
        flash("Thanks! We'll reach out soon.")
        return redirect(url_for("contact"))
    return render_template("contact.html")

# ---------- dashboard ----------
@app.route("/dashboard")
def dashboard():
    if not current_user(): return redirect(url_for("login"))
    con = db()
    uid = con.execute("SELECT id FROM users WHERE email=?",(current_user(),)).fetchone()["id"]
    urls = con.execute("SELECT * FROM urls WHERE user_id=?",(uid,)).fetchall()
    qrs  = con.execute("SELECT * FROM qr_codes WHERE user_id=? ORDER BY id DESC",(uid,)).fetchall()
    con.close()
    return render_template("dashboard.html", urls=urls, qrs=qrs)

# ---------- url shortener ----------
@app.route("/url_shortner", methods=["GET","POST"])
def url_shortner():
    short_url = None
    if request.method == "POST":
        long_url = request.form["long_url"].strip()
        if urlparse(long_url).scheme not in ("http","https"):
            flash("URL must start with http:// or https://")
        else:
            code = secrets.token_urlsafe(4)
            con = db()
            con.execute("INSERT INTO urls(user_id,code,long_url) VALUES((SELECT id FROM users WHERE email=?),?,?)",
                        (current_user(), code, long_url))
            con.commit(); con.close()
            short_url = request.host_url + "r/" + code
    return render_template("url_shortner.html", short_url=short_url)

@app.route("/r/<code>")
def redirect_url(code):
    con = db()
    row = con.execute("SELECT * FROM urls WHERE code=?",(code,)).fetchone()
    if not row: con.close(); abort(404)
    con.execute("UPDATE urls SET clicks=clicks+1 WHERE id=?",(row["id"],))
    con.commit(); con.close()
    return redirect(row["long_url"])

# ---------- QR generator (now stores) ----------
@app.route("/qr_generator", methods=["GET","POST"])
def qr_generator():
    saved = None
    if request.method == "POST":
        data = request.form.get("data","").strip()
        if data:
            # generate QR in memory
            img = qrcode.make(data)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            buf.seek(0)

            filename = secrets.token_urlsafe(6) + ".png"
            path = os.path.join(QR_DIR, filename)
            with open(path, "wb") as f:
                f.write(buf.getvalue())

            con = db()
            con.execute("INSERT INTO qr_codes(user_id,data,filename) VALUES((SELECT id FROM users WHERE email=?),?,?)",
                        (current_user(), data, filename))
            con.commit(); con.close()

            saved = {"data": data, "filename": filename}
    return render_template("qr_generator.html", saved=saved)

@app.route("/health")
def health(): return {"status":"ok"}

if __name__ == "__main__":
    app.run(debug=True)