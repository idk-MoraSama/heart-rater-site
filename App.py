import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import matplotlib.pyplot as plt
import datetime

# ----------------------------
# PAGE CONFIG
# ----------------------------
st.set_page_config(page_title="HealthTwin - Digital Twin Prototype", layout="wide")

st.title("🧬 HealthTwin")
st.subheader("A Digital Twin Prototype for Predictive & Personalized Medicine (SDG 3: Good Health & Well-being)")
st.caption("⚠️ Educational prototype only — not medical advice.")

st.markdown(
    "> A **digital twin** is a continuously-updated virtual model of a real person, built from their "
    "medical history, blood tests, scans, and wearable data. Doctors use it as a **virtual testing ground** "
    "to simulate how a disease might progress, or how the body might respond to a treatment — before trying "
    "it on the real patient."
)

st.markdown("---")

# ----------------------------
# SIDEBAR: SIMULATED DATA SOURCES FEEDING THE TWIN
# ----------------------------
st.sidebar.header("📡 Data Feeding the Twin")
st.sidebar.caption("In a real system, these update automatically. Here, adjust them to represent the patient's latest data.")

with st.sidebar.expander("🗂️ Medical History", expanded=True):
    age = st.slider("Age", 18, 90, 35)
    gender = st.selectbox("Gender", ["Male", "Female", "Other"])
    family_history = st.selectbox("Family History of Diabetes/Heart Disease", ["No", "Yes"])

with st.sidebar.expander("🩸 Latest Blood Test", expanded=True):
    glucose = st.slider("Fasting Blood Glucose (mg/dL)", 60, 300, 90)
    cholesterol = st.slider("Cholesterol Level (mg/dL)", 100, 350, 180)

with st.sidebar.expander("⌚ Wearable Device Sync", expanded=True):
    height_cm = st.number_input("Height (cm)", 120, 220, 170)
    weight_kg = st.number_input("Weight (kg)", 30, 200, 70)
    systolic_bp = st.slider("Systolic Blood Pressure (mmHg)", 80, 200, 120)
    diastolic_bp = st.slider("Diastolic Blood Pressure (mmHg)", 50, 130, 80)
    exercise_days = st.slider("Exercise Frequency (days/week)", 0, 7, 3)
    smoker = st.selectbox("Smoking Status", ["Non-smoker", "Smoker"])

sync_time = datetime.datetime.now().strftime("%I:%M %p")
st.sidebar.success(f"✅ Twin last synced: {sync_time}")

# BMI calculation
height_m = height_cm / 100
bmi = weight_kg / (height_m ** 2)

# ----------------------------
# RISK SCORE FORMULA (rule-based, explainable)
# ----------------------------
def calculate_risk(age, bmi, systolic_bp, glucose, cholesterol, smoker, exercise_days, family_history,
                    on_medication=False, on_therapy=False):
    score = 0
    score += min(age * 0.4, 30)

    if bmi >= 30:
        score += 20
    elif bmi >= 25:
        score += 10

    if systolic_bp >= 140:
        score += 15
    elif systolic_bp >= 130:
        score += 8

    if glucose >= 126:
        score += 20
    elif glucose >= 100:
        score += 10

    if cholesterol >= 240:
        score += 10
    elif cholesterol >= 200:
        score += 5

    if smoker == "Smoker":
        score += 15

    score -= exercise_days * 2

    if family_history == "Yes":
        score += 10

    if on_medication:
        score -= 12
    if on_therapy:
        score -= 8

    score = max(0, min(100, score))
    return round(score, 1)

risk_score = calculate_risk(age, bmi, systolic_bp, glucose, cholesterol, smoker, exercise_days, family_history)

def risk_label(score):
    if score < 30:
        return "Low Risk", "#2ecc71"
    elif score < 60:
        return "Moderate Risk", "#f39c12"
    else:
        return "High Risk", "#e74c3c"

label, color = risk_label(risk_score)

# ----------------------------
# 3D BODY WIREFRAME AVATAR HTML
# ----------------------------
body_html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { margin: 0; overflow: hidden; background: #0a0e27; }
        canvas { display: block; }
    </style>
</head>
<body>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script>
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(window.innerWidth, 580);
        document.body.appendChild(renderer.domElement);
        
        camera.position.z = 3;
        
        // Create body wireframe
        const geometry = new THREE.BufferGeometry();
        
        // Simple human body wireframe vertices
        const vertices = [
            // Head
            0, 2, 0,  0.3, 1.7, 0,  0.3, 1.3, 0,  0, 1.3, 0,  -0.3, 1.3, 0,  -0.3, 1.7, 0,
            // Torso
            -0.4, 1.2, 0,  -0.4, 0.2, 0,  0.4, 0.2, 0,  0.4, 1.2, 0,
            // Left arm
            -0.4, 1, 0,  -1.2, 0.5, 0,  -1.2, -0.3, 0,
            // Right arm
            0.4, 1, 0,  1.2, 0.5, 0,  1.2, -0.3, 0,
            // Left leg
            -0.2, 0.2, 0,  -0.2, -1, 0,  -0.2, -2, 0,
            // Right leg
            0.2, 0.2, 0,  0.2, -1, 0,  0.2, -2, 0,
        ];
        
        const indices = [
            // Head
            0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 0,
            // Torso
            6, 7, 7, 8, 8, 9, 9, 6,
            0, 6, 0, 9,
            // Left arm
            10, 11, 11, 12,
            // Right arm
            13, 14, 14, 15,
            // Left leg
            16, 17, 17, 18,
            // Right leg
            19, 20, 20, 21,
            6, 16, 9, 19,
        ];
        
        geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(vertices), 3));
        geometry.setIndex(new THREE.BufferAttribute(new Uint32Array(indices), 1));
        
        const material = new THREE.LineBasicMaterial({ color: 0x00ff88, linewidth: 2 });
        const wireframe = new THREE.LineSegments(geometry, material);
        scene.add(wireframe);
        
        // Gentle rotation animation
        function animate() {
            requestAnimationFrame(animate);
            wireframe.rotation.x += 0.005;
            wireframe.rotation.y += 0.01;
            renderer.render(scene, camera);
        }
        
        // Handle resize
        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, 580);
        });
        
        animate();
    </script>
</body>
</html>
"""

# ----------------------------
# DASHBOARD: DIGITAL TWIN SUMMARY
# ----------------------------
col1, col2, col3 = st.columns(3)
col1.metric("BMI", f"{bmi:.1f}")
col2.metric("Blood Pressure", f"{systolic_bp}/{diastolic_bp} mmHg")
col3.metric("Glucose", f"{glucose} mg/dL")

st.markdown("### 🧬 Current Digital Twin State")
st.markdown(
    f"<h2 style='color:{color};'>Risk Score: {risk_score}/100 — {label}</h2>",
    unsafe_allow_html=True,
)
st.progress(int(risk_score))

# ---------------------------------------------------------
# 3D DIGITAL TWIN — FULL BODY WIREFRAME AVATAR
# ---------------------------------------------------------

st.components.v1.html(
    body_html,
    height=580,
    scrolling=False
)

st.markdown("---")

# ----------------------------
# VIRTUAL TESTING GROUND: TREATMENT SIMULATOR
# ----------------------------
st.markdown("## 🧪 Virtual Testing Ground: Simulate a Treatment")
st.write(
    "This is the core idea of a digital twin — testing an intervention on the virtual model "
    "**before** trying it on the real patient. Choose a treatment scenario below and see the "
    "twin's predicted response."
)

treat_col1, treat_col2 = st.columns(2)

with treat_col1:
    st.markdown("**💊 Medication**")
    medication = st.selectbox(
        "Simulate starting a medication",
        ["None", "Metformin (diabetes management)", "Statin (cholesterol management)", "Antihypertensive (blood pressure management)"],
    )
with treat_col2:
    st.markdown("**🏃 Therapy Program**")
    therapy = st.selectbox(
        "Simulate starting a therapy program",
        ["None", "Structured Exercise Therapy", "Dietary/Nutrition Therapy", "Smoking Cessation Program"],
    )

on_medication = medication != "None"
on_therapy = therapy != "None"

sim_exercise = exercise_days
sim_smoker = smoker
sim_glucose = glucose
sim_cholesterol = cholesterol
sim_bp = systolic_bp

if therapy == "Structured Exercise Therapy":
    sim_exercise = min(7, exercise_days + 3)
elif therapy == "Dietary/Nutrition Therapy":
    sim_glucose = max(60, glucose - 15)
    sim_cholesterol = max(100, cholesterol - 20)
elif therapy == "Smoking Cessation Program":
    sim_smoker = "Non-smoker"

if medication == "Metformin (diabetes management)":
    sim_glucose = max(60, sim_glucose - 25)
elif medication == "Statin (cholesterol management)":
    sim_cholesterol = max(100, sim_cholesterol - 40)
elif medication == "Antihypertensive (blood pressure management)":
    sim_bp = max(80, sim_bp - 15)

sim_risk = calculate_risk(
    age, bmi, sim_bp, sim_glucose, sim_cholesterol, sim_smoker, sim_exercise, family_history,
    on_medication=on_medication, on_therapy=on_therapy
)
sim_label, sim_color = risk_label(sim_risk)

st.markdown(
    f"**Twin's Predicted Response:** <span style='color:{sim_color}; font-size:24px;'>{sim_risk}/100 — {sim_label}</span>",
    unsafe_allow_html=True,
)

change = risk_score - sim_risk
if change > 0:
    st.success(f"✅ The digital twin predicts this treatment plan could lower risk by {change:.1f} points.")
elif change < 0:
    st.warning(f"⚠️ The digital twin predicts this plan would increase risk by {abs(change):.1f} points.")
else:
    st.info("No predicted change with this treatment plan.")

st.markdown("---")

# ----------------------------
# 5-YEAR RISK TREND CHART
# ----------------------------
st.markdown("## 📈 5-Year Risk Trend Projection")
st.write("How the twin projects risk forward — with no intervention vs. with the simulated treatment plan applied.")

years = list(range(0, 6))
current_trend = [min(100, risk_score + i * 2) for i in years]
treated_trend = [risk_score + (sim_risk - risk_score) * (i / 5) for i in years]

fig, ax = plt.subplots()
ax.plot(years, current_trend, marker="o", label="No intervention", color="#e74c3c")
ax.plot(years, treated_trend, marker="o", label="With treatment plan", color="#2ecc71")
ax.set_xlabel("Years from now")
ax.set_ylabel("Risk Score")
ax.set_ylim(0, 100)
ax.set_title("Projected Risk Score Over 5 Years")
ax.legend()
st.pyplot(fig)

st.markdown("---")

# ----------------------------
# RECOMMENDATIONS
# ----------------------------
st.markdown("## 💡 Personalized Recommendations")

recommendations = []
if bmi >= 25:
    recommendations.append("Consider gradual weight management — even a 5-10% reduction can meaningfully lower risk.")
if exercise_days < 4:
    recommendations.append("Increasing exercise frequency could meaningfully reduce risk — try the Exercise Therapy scenario above.")
if smoker == "Smoker":
    recommendations.append("Smoking cessation is one of the single most impactful changes — try that scenario above.")
if systolic_bp >= 130:
    recommendations.append("Blood pressure is elevated — the Antihypertensive scenario above shows a possible effect.")
if glucose >= 100:
    recommendations.append("Glucose is elevated — try the Metformin or Dietary Therapy scenario above.")

if not recommendations:
    recommendations.append("Your current profile looks healthy — keep up the good habits!")

for rec in recommendations:
    st.write(f"- {rec}")

st.markdown("---")
st.caption(
    "Built as an AI capstone prototype demonstrating the digital twin concept applied to SDG 3 "
    "(Good Health & Well-being). Data sources, syncing, and treatment effects are simulated for "
    "demonstration purposes using a simplified, explainable rule-based model — not a validated clinical tool."
)