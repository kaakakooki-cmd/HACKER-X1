from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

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

@app.route("/")
def home():
    con = db()
    news = con.execute(
        "SELECT * FROM news ORDER BY id DESC LIMIT 8"
    ).fetchall()
    featured = con.execute(
        "SELECT * FROM featured WHERE id=1"
    ).fetchone()
    con.close()
    return render_template(
        "index.html",
        hx_news=news,
        hx_featured=featured
    )

@app.route("/request-game", methods=["POST"])
def request_game():
    game = request.form.get("game", "").strip()
    details = request.form.get("details", "").strip()

    if game and len(game) <= 100 and len(details) <= 500:
        con = db()
        con.execute(
            "INSERT INTO requests(game,details) VALUES(?,?)",
            (game, details)
        )
        con.commit()
        con.close()
        flash("وصلنا طلبك بنجاح!")
    else:
        flash("اكتب اسم لعبة صحيح.")

    return redirect(url_for("home") + "#hx-request")

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        debug=False
    )
