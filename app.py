from flask import Flask, render_template, request, redirect, url_for, session
import pymysql
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.secret_key = "super_secret_key"
bcrypt = Bcrypt(app)

# -------------------------
# Database connection
# -------------------------
def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="password",
        database="Thetasktracker",
        cursorclass=pymysql.cursors.DictCursor
    )


@app.route("/")
def home():
    return "Flask & MySQL are connected!"


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (%s, %s)",
                (username, hashed_pw)
            )
            conn.commit()
        except Exception as e:
            return f"❌ Error creating user: {str(e)}"
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and bcrypt.check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("tasks"))
        else:
            return "❌ Invalid credentials!"

    return render_template("login.html")


@app.route("/tasks")
def tasks():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE user_id = %s", (session["user_id"],))
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("tasks.html", tasks=tasks)


@app.route("/add_task", methods=["GET", "POST"])
def add_task():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        deadline = request.form.get("deadline")
        tags = request.form.get("tags")

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (title, deadline, tags, user_id) VALUES (%s, %s, %s, %s)",
            (title, deadline, tags, session["user_id"])
        )
        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for("tasks"))

    return redirect(url_for("tasks"))


@app.route("/complete_task/<int:task_id>", methods=["POST"])
def complete_task(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET completed = TRUE WHERE id = %s AND user_id = %s",
        (task_id, session["user_id"])
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("tasks"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
