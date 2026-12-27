from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from functools import wraps
import sqlite3, json, os

config = {}
if os.path.exists("admin_config.json"):
    with open("admin_config.json", encoding="utf-8") as f:
        config = json.load(f)

ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH") or config.get("password")
SECRET_KEY = os.environ.get("SECRET_KEY") or config.get("secret")

if not SECRET_KEY or not ADMIN_PASSWORD_HASH:
    raise RuntimeError("Missing SECRET_KEY or ADMIN_PASSWORD_HASH")

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true"
)

DB = "hacker_x.db"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS news(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      title TEXT NOT NULL,
      body TEXT NOT NULL,
      created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS requests(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      game TEXT NOT NULL,
      details TEXT,
      created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS featured(
      id INTEGER PRIMARY KEY CHECK(id=1),
      title TEXT NOT NULL,
      description TEXT,
      link TEXT
    );
    """)
    con.commit()
    con.close()

init_db()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    con = db()
    news = con.execute("SELECT * FROM news ORDER BY id DESC LIMIT 8").fetchall()
    featured = con.execute("SELECT * FROM featured WHERE id=1").fetchone()
    con.close()
    return render_template("index.html", hx_news=news, hx_featured=featured)

@app.route("/request-game", methods=["POST"])
def request_game():
    game = request.form.get("game", "").strip()
    details = request.form.get("details", "").strip()
    if game and len(game) <= 100 and len(details) <= 500:
        con = db()
        con.execute("INSERT INTO requests(game,details) VALUES(?,?)",
                    (game, details))
        con.commit()
        con.close()
        flash("وصلنا طلبك بنجاح!")
    else:
        flash("اكتب اسم لعبة صحيح.")
    return redirect(url_for("home") + "#hx-request")

@app.route("/admin", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        password = request.form.get("password", "")
        if check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["admin"] = True
            return redirect(url_for("dashboard"))
        flash("كلمة السر غير صحيحة")
    return render_template("login.html")

@app.route("/admin/dashboard")
@admin_required
def dashboard():
    con = db()
    news = con.execute("SELECT * FROM news ORDER BY id DESC").fetchall()
    requests = con.execute("SELECT * FROM requests ORDER BY id DESC").fetchall()
    featured = con.execute("SELECT * FROM featured WHERE id=1").fetchone()
    con.close()
    return render_template("admin.html", news=news, requests=requests, featured=featured)

@app.route("/admin/news", methods=["POST"])
@admin_required
def add_news():
    title = request.form.get("title", "").strip()
    body = request.form.get("body", "").strip()
    if title and body and len(title) <= 100 and len(body) <= 1000:
        con = db()
        con.execute("INSERT INTO news(title,body) VALUES(?,?)", (title,body))
        con.commit()
        con.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/news/delete/<int:item_id>", methods=["POST"])
@admin_required
def delete_news(item_id):
    con = db()
    con.execute("DELETE FROM news WHERE id=?", (item_id,))
    con.commit()
    con.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/featured", methods=["POST"])
@admin_required
def set_featured():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    link = request.form.get("link", "").strip()
    if title and len(title) <= 100 and len(description) <= 500 and len(link) <= 500:
        con = db()
        con.execute("""INSERT INTO featured(id,title,description,link)
        VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET
        title=excluded.title, description=excluded.description, link=excluded.link""",
        (title,description,link))
        con.commit()
        con.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/requests/delete/<int:item_id>", methods=["POST"])
@admin_required
def delete_request(item_id):
    con = db()
    con.execute("DELETE FROM requests WHERE id=?", (item_id,))
    con.commit()
    con.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/logout", methods=["POST"])
@admin_required
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=False)
