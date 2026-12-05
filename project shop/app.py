import os, sqlite3, uuid, hmac
from flask import (Flask, render_template, request, redirect, url_for,
                   send_from_directory, abort, session)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED = (".jpg", ".jpeg", ".png", ".pdf")

def db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def save_files(conn, laptop_id, file_type):
    for f in request.files.getlist("documents"):
        if f and f.filename:
            ext = os.path.splitext(f.filename)[1].lower()
            if ext not in ALLOWED:
                continue
            name = uuid.uuid4().hex + ext
            f.save(os.path.join(UPLOAD_DIR, name))
            conn.execute(
                "INSERT INTO files (laptop_id, type, filename) VALUES (?, ?, ?)",
                (laptop_id, file_type, name))

@app.before_request
def require_login():
    if request.endpoint in ("login", "static"):
        return
    if not session.get("logged_in"):
        return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        pw = request.form.get("password", "")
        if ADMIN_PASSWORD and hmac.compare_digest(pw.encode(), ADMIN_PASSWORD.encode()):
            session["logged_in"] = True
            return redirect(url_for("home"))
        error = "Wrong password."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    conn = db()
    if q:
        like = f"%{q}%"
        rows = conn.execute(
            """SELECT * FROM laptops
               WHERE model LIKE ? OR seller_name LIKE ? OR seller_phone LIKE ?
                  OR buyer_name LIKE ? OR buyer_phone LIKE ?
               ORDER BY id DESC""", (like, like, like, like, like)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM laptops ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("list.html", rows=rows, q=q)

@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        model = request.form["model"].strip()
        seller = request.form["seller_name"].strip()
        date = request.form["buy_date"]
        if not model or not seller or not date:
            return "Model, seller name and date are required.", 400
        conn = db()
        cur = conn.execute(
            """INSERT INTO laptops (model, seller_name, seller_phone, buy_date, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (model, seller, request.form.get("seller_phone", "").strip(),
             date, request.form.get("notes", "").strip()))
        save_files(conn, cur.lastrowid, "seller document")
        conn.commit()
        conn.close()
        return redirect(url_for("home"))
    return render_template("add.html")

@app.route("/sell/<int:laptop_id>", methods=["GET", "POST"])
def sell(laptop_id):
    conn = db()
    laptop = conn.execute("SELECT * FROM laptops WHERE id = ?", (laptop_id,)).fetchone()
    if laptop is None:
        conn.close()
        abort(404)
    if request.method == "POST":
        buyer = request.form["buyer_name"].strip()
        date = request.form["sell_date"]
        if not buyer or not date:
            conn.close()
            return "Buyer name and date are required.", 400
        conn.execute(
            "UPDATE laptops SET buyer_name = ?, buyer_phone = ?, sell_date = ? WHERE id = ?",
            (buyer, request.form.get("buyer_phone", "").strip(), date, laptop_id))
        save_files(conn, laptop_id, "buyer document")
        conn.commit()
        conn.close()
        return redirect(url_for("detail", laptop_id=laptop_id))
    conn.close()
    return render_template("sell.html", laptop=laptop)

@app.route("/laptop/<int:laptop_id>")
def detail(laptop_id):
    conn = db()
    laptop = conn.execute("SELECT * FROM laptops WHERE id = ?", (laptop_id,)).fetchone()
    if laptop is None:
        conn.close()
        abort(404)
    files = conn.execute(
        "SELECT * FROM files WHERE laptop_id = ? ORDER BY id", (laptop_id,)).fetchall()
    conn.close()
    return render_template("detail.html", laptop=laptop, files=files)

@app.route("/delete/<int:laptop_id>", methods=["POST"])
def delete(laptop_id):
    conn = db()
    files = conn.execute(
        "SELECT filename FROM files WHERE laptop_id = ?", (laptop_id,)).fetchall()
    for f in files:
        path = os.path.join(UPLOAD_DIR, f["filename"])
        if os.path.exists(path):
            os.remove(path)
    conn.execute("DELETE FROM files WHERE laptop_id = ?", (laptop_id,))
    conn.execute("DELETE FROM laptops WHERE id = ?", (laptop_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))

@app.route("/uploads/<path:filename>")
def uploaded(filename):
    return send_from_directory(UPLOAD_DIR, filename)

if __name__ == "__main__":
        app.run(host="0.0.0.0", debug=True, port=5001)