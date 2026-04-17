import pandas as pd
import numpy as np
import sqlite3
import joblib
import os
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'welcome'

# ================= LOAD TRAINED MODEL =================

if not os.path.exists("pcos_model.pkl"):
    raise Exception("pcos_model.pkl not found")

if not os.path.exists("scaler.pkl"):
    raise Exception("scaler.pkl not found")

if not os.path.exists("features.pkl"):
    raise Exception("features.pkl not found")

model = joblib.load("pcos_model.pkl")
scaler = joblib.load("scaler.pkl")
model_columns = joblib.load("features.pkl")  # KEEP ORIGINAL TRAINING ORDER

print("Model loaded successfully")
print("Training Feature Order:", model_columns)

# ================= DATABASE =================

def getDB():
    con = sqlite3.connect("database.db")
    con.row_factory = sqlite3.Row
    return con

# ================= ROUTES =================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/UserLogin')
def UserLogin():
    return render_template('UserLogin.html')

@app.route('/UserRegister')
def UserRegister():
    return render_template('UserRegister.html')

@app.route('/UserRegisterAction', methods=['POST'])
def UserRegisterAction():
    un = request.form['t1']
    em = request.form['t2']
    pa = request.form['t3']

    con = getDB()
    cur = con.cursor()
    cur.execute("INSERT INTO users(username,email,password) VALUES(?,?,?)", (un, em, pa))
    con.commit()
    con.close()

    return render_template('UserLogin.html', msg="Registration Successful. Please Login.")

@app.route('/UserLoginAction', methods=['POST'])
def UserLoginAction():
    user = request.form['t1']
    password = request.form['t2']

    if user == "admin" and password == "admin":
        session['username'] = user
        return render_template('UserScreen.html', msg=f"Welcome {user}")

    con = getDB()
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE username=? AND password=?", (user, password))
    result = cur.fetchone()
    con.close()

    if result:
        session['username'] = user
        return render_template('UserScreen.html', msg=f"Welcome {user}")
    else:
        return render_template('UserLogin.html', msg="Invalid Login Details")

@app.route('/Predict')
def predictView():
    if 'username' not in session:
        return redirect(url_for('UserLogin'))
    return render_template('Predict.html')

# ================= PREDICTION =================

@app.route('/PredictAction', methods=['POST'])
def PredictAction():
    try:
        input_values = []

        # Build input in TRAINING ORDER
        for col in model_columns:
            if col not in request.form:
                raise Exception(f"Missing input field: {col}")

            value = float(request.form[col])
            input_values.append(value)

        input_array = np.array([input_values])

        scaled_input = scaler.transform(input_array)

        prediction = model.predict(scaled_input)[0]
        probability = model.predict_proba(scaled_input)[0][1] * 100

        # Determine Risk Level 
        if probability < 33:
            risk_level = "Low"
            risk_color = "green"
        elif probability < 65:
            risk_level = "Medium"
            risk_color = "orange"
        else:
            risk_level = "High"
            risk_color = "red"

        if prediction == 1:
            diagnosis = "Positive"
            diag_color = "red"
        else:
            diagnosis = "Negative"
            diag_color = "green"

        # ================= SUGGESTIONS =================


        if risk_level == "Low":

            suggestions = """
            <h3 style='color:green'>Suggestions</h3>

            <ul>
            <li>Your PCOS risk is low. Maintain your current healthy lifestyle.</li>
            <li>Exercise at least 30 minutes daily (walking, yoga).</li>
            <li>Avoid excessive junk food.</li>
            <li>Maintain healthy weight and regular sleep.</li>
            </ul>

            <h4>Veg Diet</h4>
            <ul>
            <li>Vegetables</li>
            <li>Fruits</li>
            <li>Whole grains</li>
            <li>Millets, oats, brown rice</li>
            <li>Nuts</li>
            </ul>

            <h4>Non-Veg Diet</h4>
            <ul>
            <li>Boiled eggs</li>
            <li>Grilled chicken</li>
            <li>Fish</li>
            </ul>
            """

        elif risk_level == "Medium":

            suggestions = """
            <h3 style='color:orange'>Suggestions</h3>

            <ul>
            <li>Moderate PCOS risk detected.</li>
            <li>Start regular exercise (30-45 minutes daily).</li>
            <li>Avoid fast food, sugary drinks and processed foods.</li>
            <li>Maintain healthy BMI.</li>
            </ul>

            <h4>Veg Diet</h4>
            <ul>
            <li>Leafy vegetables (spinach, broccoli)</li>
            <li>Lentils</li>
            <li>Beans</li>
            <li>Chickpeas</li>
            <li>Flax seeds and chia seeds</li>
            </ul>

            <h4>Non-Veg Diet</h4>
            <ul>
            <li>Egg whites</li>
            <li>Grilled fish</li>
            <li>Lean chicken</li>
            </ul>
            """

        else:

            suggestions = """
            <h3 style='color:red'>Suggestions</h3>

            <ul>
            <li>High risk of PCOS detected.</li>
            <li>Please consult a gynecologist for proper diagnosis.</li>
            <li>Strictly avoid junk food and high sugar foods.</li>
            <li>Follow regular exercise and weight management.</li>
            </ul>

            <h4>Veg Diet</h4>
            <ul>
            <li>Low glycemic foods (oats, quinoa, millets)</li>
            <li>Green vegetables</li>
            <li>Nuts and seeds</li>
            </ul>

            <h4>Non-Veg Diet</h4>
            <ul>
            <li>Fish rich in Omega-3</li>
            <li>Boiled eggs</li>
            <li>Lean chicken</li>
            </ul>
            """


        # ================= RESULT MESSAGE =================

        res_msg = f"""
        <div style="max-width:700px;margin:auto;background:white;padding:30px;
        border-radius:12px;box-shadow:0 4px 15px rgba(0,0,0,0.2);
        font-family:Arial;line-height:28px;">

        <h2 style="text-align:center;color:#333;">PCOS Prediction Result</h2>

        <h3 style="color:{diag_color};text-align:center;">
        Diagnosis: {diagnosis}
        </h3>

        <h3 style="text-align:center;">
        PCOS Likelihood: {probability:.2f}%
        </h3>

        <h3 style="color:{risk_color};text-align:center;">
        Risk Level: {risk_level}
        </h3>

        <hr>

        {suggestions}

        </div>
        """


        return render_template('UserScreen.html', msg=res_msg)

    except Exception as e:
        return render_template('UserScreen.html', msg=f"Error: {str(e)}")


    

@app.route('/Logout')
def Logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)