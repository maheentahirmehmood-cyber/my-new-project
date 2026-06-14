from flask import Flask, render_template, request
import os
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, db
load_dotenv()
cred = credentials.Certificate(
    os.path.join(os.getcwd(), "serviceAccountKey.json")
)

firebase_admin.initialize_app(cred, {
    "databaseURL": "https://my-new-project-4c145-default-rtdb.firebaseio.com/"
})

firebase_ref = db.reference("log_analysis")

# ---------------- FLASK APP ----------------
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'


# ---------------- MAP FUNCTIONS ----------------
def map_hour(line):
    parts = line.split()
    if len(parts) < 2:
        return None
    try:
        time_part = parts[1]
        return time_part[:2]
    except:
        return None


def map_error(line):
    if "404" in line:
        return "404"
    elif "500" in line:
        return "500"
    return None


# ---------------- SHUFFLE PHASE ----------------
def shuffle_phase(mapped_data):
    grouped = {}

    for item in mapped_data:
        if item is None:
            continue

        if item not in grouped:
            grouped[item] = []

        grouped[item].append(1)

    return grouped


# ---------------- REDUCE PHASE ----------------
def reduce_phase(grouped_data):
    result = {}

    for key, values in grouped_data.items():
        result[key] = sum(values)

    return result


# ---------------- LOG ANALYSIS ----------------
def analyze_log(filepath):

    mapped_hours = []
    mapped_errors = []

    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            mapped_hours.append(map_hour(line))
            mapped_errors.append(map_error(line))

    # Shuffle + Reduce
    hour_grouped = shuffle_phase(mapped_hours)
    error_grouped = shuffle_phase(mapped_errors)

    hour_counts = reduce_phase(hour_grouped)
    error_counts = reduce_phase(error_grouped)

    # busiest hour
    if hour_counts:
        busiest_hour = max(hour_counts, key=hour_counts.get)
    else:
        busiest_hour = "No Hour Data"

    # ---------------- SAVE TO FIREBASE ----------------
    firebase_ref.push({
        "error_counts": error_counts,
        "hour_counts": hour_counts,
        "busiest_hour": busiest_hour
    })

    return error_counts, hour_counts, busiest_hour


# ---------------- HOME PAGE ----------------
@app.route('/')
def home():
    return render_template('index.html')


# ---------------- LOGIN PAGE ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        if username == "admin" and password == "1234":
            return render_template('dashboard.html')
        else:
            return "Invalid Username or Password ❌"

    return render_template('login.html')


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


@app.route('/logout')
def logout():
    return render_template('login.html')


# ---------------- UPLOAD PAGE ----------------
@app.route('/upload', methods=['GET', 'POST'])
def upload():

    if request.method == 'POST':

        file = request.files.get('logfile')

        if file and file.filename != "":

            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)

            file.save(filepath)

            error_counts, hour_counts, busiest_hour = analyze_log(filepath)

            return render_template(
                "results.html",
                error_counts=error_counts,
                hour_counts=hour_counts,
                busiest_hour=busiest_hour
            )

    return render_template('upload.html')


# ---------------- RUN APP ----------------
if __name__ == '__main__':
    app.run(debug=True)