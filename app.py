
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import random
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

def get_random_part():
    conn = sqlite3.connect("failures.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM failures")
    ids = [row[0] for row in cursor.fetchall()]
    if not ids:
        conn.close()
        return None
    chosen_id = random.choice(ids)
    cursor.execute(
        "SELECT part, failure_type, symptom_1, symptom_2 FROM failures WHERE id = ?",
        (chosen_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return row

def get_all_failure_types():
    conn = sqlite3.connect("failures.db")
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT failure_type FROM failures")
    types = [row[0] for row in cursor.fetchall()]
    conn.close()
    return types

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/start")
def start_game():
    row = get_random_part()
    if row is None:
        return "Database is empty."
    part, failure_type, symptom_1, symptom_2 = row

    session.clear()
    session["part"] = part
    session["failure_type"] = failure_type
    session["symptom_1"] = symptom_1
    session["symptom_2"] = symptom_2
    session["hint_used"] = False
    session["message"] = ""

    return redirect(url_for("game"))

@app.route("/game", methods=["GET", "POST"])
def game():
    if not all(k in session for k in ["part", "failure_type", "symptom_1", "symptom_2"]):
        return redirect(url_for("home"))

    message = session.get("message", "")

    if request.method == "POST":
        action = request.form.get("action")
        guess = request.form.get("guess", "").strip().lower()

        if action == "quit":
            session.clear()
            return redirect(url_for("home"))

        elif action == "restart":
            return redirect(url_for("start_game"))

        elif action == "hint":
            session["hint_used"] = True
            message = "Additional symptom: " + session["symptom_2"]

        elif action == "guess":
            if guess == session["failure_type"].lower():
                message = f"Correct! The failure type is: {session['failure_type']}"
            else:
                message = "Incorrect. Try again."

        session["message"] = message
        return redirect(url_for("game"))

    symptom_display = session["symptom_1"]
    if session.get("hint_used"):
        symptom_display += " | " + session["symptom_2"]

    all_failures = get_all_failure_types()

    return render_template(
        "game.html",
        part=session["part"],
        symptom=symptom_display,
        message=session.get("message", ""),
        failure_types=all_failures
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)