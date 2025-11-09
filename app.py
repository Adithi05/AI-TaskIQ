# app.py
from flask import Flask, render_template, request, redirect, url_for
from database import get_connection
from utils.task_logic import estimate_task_size
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash

import joblib
import os

# Load AI model
MODEL_PATH = os.path.join("models", "task_size_model.pkl")
task_size_model = joblib.load(MODEL_PATH)


app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

# ---------- EMPLOYEES ----------
@app.route('/employees')
def view_employees():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM employees")
    employees = cursor.fetchall()
    conn.close()
    return render_template('employees.html', employees=employees)

@app.route('/add_employee', methods=['POST'])
def add_employee():
    name = request.form['name']
    skills = request.form['skills']
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO employees (name, skills) VALUES (%s, %s)", (name, skills))
    conn.commit()
    conn.close()
    return redirect(url_for('view_employees'))

@app.route('/delete_employee/<int:emp_id>')
def delete_employee(emp_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Delete the employee by ID
    cursor.execute("DELETE FROM employees WHERE emp_id = %s", (emp_id,))
    conn.commit()
    conn.close()

    print(f"🗑️ Deleted employee ID: {emp_id}")
    return redirect(url_for('view_employees'))


# ---------- TASKS ----------
@app.route('/tasks')
def view_tasks():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM tasks")
    tasks = cursor.fetchall()
    conn.close()
    return render_template('tasks.html', tasks=tasks)

@app.route('/add_task', methods=['POST'])
def add_task():
    title = request.form['title']
    description = request.form['description']
    required_skills = request.form['required_skills']

    # 🧠 Predict size using AI model
    predicted_size = task_size_model.predict([description])[0]
    size = predicted_size

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO tasks (title, description, size, required_skills)
        VALUES (%s, %s, %s, %s)
    """, (title, description, size, required_skills))
    conn.commit()
    conn.close()

    print(f"🧠 Predicted Task Size: {size}")
    return redirect(url_for('view_tasks'))


@app.route('/assign_team/<int:task_id>')
def assign_team_route(task_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Get the task
    cursor.execute("SELECT * FROM tasks WHERE task_id = %s", (task_id,))
    task = cursor.fetchone()

    # Get all employees
    cursor.execute("SELECT * FROM employees WHERE availability = TRUE")
    employees = cursor.fetchall()

    conn.close()

    if not task or not employees:
        return "<h3>No task or available employees found.</h3>"

    # Assign team automatically
    from utils.task_logic import assign_team
    team = assign_team(task, employees)

    if not team:
        return "<h3>No suitable employees found for this task.</h3>"

    # Build list of employee IDs
    team_ids = [str(e['emp_id']) for e in team]
    team_names = [e['name'] for e in team]
    assigned_team_str = ", ".join(team_names)

    # Update DB
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET assigned_team = %s, status = %s WHERE task_id = %s",
        (assigned_team_str, "in-progress", task_id)
    )
    # Increment workload for each selected employee
    for emp_id in team_ids:
        cursor.execute("UPDATE employees SET workload = workload + 1 WHERE emp_id = %s", (emp_id,))
    conn.commit()
    conn.close()

    print(f"✅ Assigned team to task {task_id}: {assigned_team_str}")
    return redirect(url_for('view_tasks'))

@app.route('/delete_task/<int:task_id>')
def delete_task(task_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Delete the task by ID
    cursor.execute("DELETE FROM tasks WHERE task_id = %s", (task_id,))
    conn.commit()
    conn.close()

    print(f"🗑️ Deleted task ID: {task_id}")
    return redirect(url_for('view_tasks'))

@app.route('/retrain_model')
def retrain_model():
    import subprocess
    subprocess.run(["python", "models/train_task_model.py"])
    return "<h3>✅ Model retrained successfully!</h3><a href='/tasks'>Back to tasks</a>"

@app.route('/analytics')
def analytics():
    conn = get_connection()
    cursor = conn.cursor()

    # --- Task size counts ---
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE size='small'")
    small = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE size='medium'")
    medium = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE size='large'")
    large = cursor.fetchone()[0] or 0

    # --- Task status counts ---
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status='pending'")
    pending = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status='in-progress'")
    inprogress = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status='completed'")
    completed = cursor.fetchone()[0] or 0

    # --- Employee workload ---
    cursor.execute("SELECT name, workload FROM employees")
    workload_data = cursor.fetchall()
    conn.close()

    # Separate names and workload counts
    employee_names = [row[0] for row in workload_data]
    employee_workloads = [row[1] for row in workload_data]

    return render_template(
        'analytics.html',
        small_count=small,
        medium_count=medium,
        large_count=large,
        pending_count=pending,
        inprogress_count=inprogress,
        completed_count=completed,
        employee_names=employee_names,
        employee_workloads=employee_workloads
    )

@app.route('/about')
def about():
    return render_template('about.html')




app.secret_key = 'supersecretkey'  # required for session management

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user'] = username
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error="Invalid username or password")

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        password_hash = generate_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, password_hash))
        conn.commit()
        conn.close()

        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)",
            (name, email, message)
        )
        conn.commit()
        conn.close()

        return render_template('contact.html', success=True)

    return render_template('contact.html')


@app.route('/inbox')
def inbox():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM contact_messages ORDER BY created_at DESC")
    messages = cursor.fetchall()
    conn.close()
    return render_template('inbox.html', messages=messages)




if __name__ == '__main__':
    app.run(debug=True)
