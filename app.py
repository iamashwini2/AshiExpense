from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"  # session key

# 🔹 DB connection
def get_db_connection():
    conn = sqlite3.connect("expense.db")
    conn.row_factory = sqlite3.Row
    return conn

# 🔹 Create tables
def create_table():
    conn = get_db_connection()

    # 👤 Users table
    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    # 💸 Transactions table
    conn.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        amount REAL,
        type TEXT
    )
    """)

    conn.commit()
    conn.close()

create_table()

# 🔹 SIGNUP
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, password)
        )
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("signup.html")


# 🔹 LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect("/")
        else:
            return "Invalid credentials"

    return render_template("login.html")


# 🔹 LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# 🔹 HOME
@app.route("/", methods=["GET", "POST"])
def index():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    conn = get_db_connection()

    if request.method == "POST":
        name = request.form["name"]
        amount = float(request.form["amount"])
        t_type = request.form["type"]

        conn.execute(
            "INSERT INTO transactions (user_id, name, amount, type) VALUES (?, ?, ?, ?)",
            (user_id, name, amount, t_type)
        )
        conn.commit()
        return redirect("/")

    transactions = conn.execute(
        "SELECT * FROM transactions WHERE user_id=?",
        (user_id,)
    ).fetchall()

    income = sum(t["amount"] for t in transactions if t["type"] == "income")
    expense = sum(t["amount"] for t in transactions if t["type"] == "expense")
    balance = income - expense

    conn.close()

    return render_template(
        "index.html",
        transactions=transactions,
        income=income,
        expense=expense,
        balance=balance,
        income_total=income,
        expense_total=expense
    )


# 🔹 DELETE
@app.route("/delete/<int:id>", methods=["DELETE"])
def delete(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM transactions WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})


if __name__ == "__main__":
    app.run(debug=True)