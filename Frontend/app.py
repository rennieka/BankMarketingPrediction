"""Bank Marketing Intelligence: Streamlit frontend.

Collects 19 client details, sends them to POST /predict,
and presents the model's answer in plain language.
"""
import os

import requests
import streamlit as st

# Where the backend is running. Change this if it is on another computer.
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# ---------- Dropdown choices: {value the API expects: words the user sees} ----------
YES_NO = {"no": "No", "yes": "Yes", "unknown": "Unknown"}
JOBS = {
    "admin.": "Administrator", "blue-collar": "Blue-collar worker",
    "entrepreneur": "Entrepreneur", "housemaid": "Housemaid",
    "management": "Management", "retired": "Retired",
    "self-employed": "Self-employed", "services": "Services",
    "student": "Student", "technician": "Technician",
    "unemployed": "Unemployed", "unknown": "Unknown",
}
MARITAL = {
    "single": "Single", "married": "Married",
    "divorced": "Divorced", "unknown": "Unknown",
}
EDUCATION = {
    "illiterate": "Illiterate", "basic.4y": "Basic (4 years)",
    "basic.6y": "Basic (6 years)", "basic.9y": "Basic (9 years)",
    "high.school": "High school", "professional.course": "Professional course",
    "university.degree": "University degree", "unknown": "Unknown",
}
CONTACT = {"cellular": "Mobile phone", "telephone": "Landline"}
MONTHS = {
    "mar": "March", "apr": "April", "may": "May", "jun": "June",
    "jul": "July", "aug": "August", "sep": "September",
    "oct": "October", "nov": "November", "dec": "December",
}
DAYS = {
    "mon": "Monday", "tue": "Tuesday", "wed": "Wednesday",
    "thu": "Thursday", "fri": "Friday",
}
OUTCOMES = {
    "nonexistent": "No previous campaign",
    "failure": "Client said no",
    "success": "Client said yes",
}

# ---------- Wording and colours for the two possible results ----------
RESULT_STYLES = {
    "yes": {
        "css_class": "positive",
        "title": "Likely to subscribe",
        "meaning": (
            "The model sees this client as a good prospect for a term deposit. "
            "This is not a guarantee. In testing, about 4 in 10 clients marked "
            "this way actually subscribed."
        ),
        "next_step": "Prioritise this client for a call about a term deposit.",
    },
    "no": {
        "css_class": "negative",
        "title": "Unlikely to subscribe",
        "meaning": (
            "The model does not see this client as a strong prospect. "
            "This is not a guarantee. Some of these clients still say yes."
        ),
        "next_step": "Consider calling other clients first.",
    },
}


# ---------- Design ----------
def apply_styles():
    """Add the dashboard styling. Cards turn white only in light mode."""
    theme = getattr(st.context, "theme", None)
    dark_mode = getattr(theme, "type", None) == "dark"
    card_background = "transparent" if dark_mode else "#FFFFFF"

    st.html(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');

.stApp p, .stApp label, .stApp input, .stApp button {
    font-family: 'DM Sans', sans-serif;
}
.stApp h1, .stApp h2, .stApp h3 {
    font-family: 'Manrope', sans-serif;
}
.st-key-page { max-width: 1100px; margin: 0 auto; }

.hero {
    display: flex; flex-wrap: wrap; gap: 20px;
    justify-content: space-between; align-items: flex-start;
    background: linear-gradient(120deg, #0E2442, #12486B);
    border-radius: 18px; padding: 32px 36px;
    box-shadow: 0 10px 28px rgba(14, 36, 66, 0.18);
    font-family: 'DM Sans', sans-serif;
}
.hero-eyebrow {
    color: #6FD9CF; font-size: 0.75rem; font-weight: 700; letter-spacing: 2px;
}
.hero-title {
    color: #FFFFFF; font-family: 'Manrope', sans-serif;
    font-size: 2.1rem; font-weight: 800; line-height: 1.2; margin: 8px 0;
}
.hero-text { color: #D5E4F0; max-width: 620px; line-height: 1.6; }
.status {
    display: inline-flex; align-items: center; gap: 8px; white-space: nowrap;
    background: rgba(255, 255, 255, 0.10); color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 999px; padding: 7px 14px; font-size: 0.85rem;
}
.dot { width: 9px; height: 9px; border-radius: 50%; }
.dot.online { background: #3EE0A1; }
.dot.offline { background: #FF8A7A; }

[class*="st-key-card_"] {
    background: CARD_BACKGROUND; border-radius: 16px;
    box-shadow: 0 3px 14px rgba(14, 36, 66, 0.06);
    transition: box-shadow 0.2s ease;
}
[class*="st-key-card_"]:hover { box-shadow: 0 8px 22px rgba(14, 36, 66, 0.12); }

.st-key-predict button {
    background: #0F7C84; border: 1px solid #0F7C84; color: #FFFFFF;
    border-radius: 12px; min-height: 3.2rem;
    box-shadow: 0 5px 14px rgba(15, 124, 132, 0.25);
    transition: background 0.2s ease, transform 0.2s ease;
}
.st-key-predict button p { font-weight: 700; font-size: 1.05rem; }
.st-key-predict button:hover:enabled {
    background: #0B646B; border-color: #0B646B; color: #FFFFFF;
    transform: translateY(-1px);
}
.st-key-predict button:disabled { opacity: 0.55; color: #FFFFFF; }

.result {
    display: flex; flex-wrap: wrap; gap: 28px; align-items: center;
    border-radius: 18px; padding: 28px 32px; border: 1px solid;
    font-family: 'DM Sans', sans-serif;
}
.result.positive { --accent: #0F8B7E; background: #EAF8F5; border-color: #A9DDD3; }
.result.negative { --accent: #B7791F; background: #FFF7E8; border-color: #EFD6A4; }
.gauge {
    width: 160px; height: 160px; border-radius: 50%; margin: 0 auto;
    display: flex; align-items: center; justify-content: center;
}
.gauge-centre {
    width: 124px; height: 124px; border-radius: 50%; background: #FFFFFF;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.gauge-value {
    color: #0E2442; font-family: 'Manrope', sans-serif;
    font-size: 1.8rem; font-weight: 800;
}
.gauge-label { color: #52667F; font-size: 0.75rem; }
.result-body { flex: 1; min-width: 240px; color: #243B57; line-height: 1.6; }
.result-eyebrow {
    color: #52667F; font-size: 0.72rem; font-weight: 700; letter-spacing: 1.5px;
}
.result-title {
    color: #0E2442; font-family: 'Manrope', sans-serif;
    font-size: 1.6rem; font-weight: 800; margin: 4px 0 8px;
}
.next-step {
    background: #FFFFFF; border-left: 4px solid var(--accent);
    border-radius: 8px; padding: 12px 16px; margin-top: 14px; color: #243B57;
}
.score-note { color: #52667F; font-size: 0.82rem; margin-top: 12px; }
</style>
""".replace("CARD_BACKGROUND", card_background)
    )


@st.cache_data(ttl=10, show_spinner=False)
def api_is_online(url):
    """Ask GET /health whether the backend is running."""
    try:
        response = requests.get(f"{url}/health", timeout=2)
        return response.ok and response.json().get("status") == "healthy"
    except (requests.exceptions.RequestException, ValueError, AttributeError):
        return False


def show_header(online):
    dot, words = ("online", "API connected") if online else ("offline", "API not connected")
    st.html(f"""
<div class="hero">
  <div>
    <div class="hero-eyebrow">TERM DEPOSIT ANALYTICS</div>
    <div class="hero-title" role="heading" aria-level="1">Bank Marketing Intelligence</div>
    <div class="hero-text">Predict whether a client is likely to subscribe to a
    term deposit, so your team knows who to call first.</div>
  </div>
  <div class="status"><span class="dot {dot}"></span>{words}</div>
</div>
""")


def section_heading(title, description):
    st.subheader(title)
    st.caption(description)


def dropdown(label, choices, default, help=None):
    """Show friendly words, but return the value the API expects."""
    values = list(choices)
    return st.selectbox(
        label, values, index=values.index(default),
        format_func=choices.get, help=help,
    )


# ---------- Validation and API call ----------
def find_problem(data, contacted_before):
    """Return a message if the contact history contradicts itself, else None."""
    # In the dataset, "no earlier contacts" always goes with "no previous campaign".
    if (data["previous"] == 0) != (data["poutcome"] == "nonexistent"):
        return (
            "Please check section 2. If there were 0 earlier contacts, the "
            "previous result must be 'No previous campaign', and vice versa."
        )
    if contacted_before == "Yes" and data["previous"] == 0:
        return (
            "Please check section 2. A client contacted in an earlier campaign "
            "needs at least 1 earlier contact."
        )
    return None


def request_prediction(data):
    """Send the details to POST /predict.

    Returns either {"prediction", "probability"} or {"error", "details"}.
    """
    try:
        response = requests.post(f"{API_URL}/predict", json=data, timeout=15)
        response.raise_for_status()
        result = response.json()
        prediction = result["prediction"]
        probability = float(result["probability"])
        if not 0 <= probability <= 1:
            raise ValueError("probability out of range")
        return {"prediction": prediction, "probability": probability}
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot reach the prediction service. Is the backend running?"}
    except requests.exceptions.Timeout:
        return {"error": "The prediction service took too long to answer. Please try again."}
    except requests.exceptions.HTTPError:
        if response.status_code == 422:
            return {
                "error": "The service rejected one of the entries. Details are below.",
                "details": response.text,
            }
        return {
            "error": "The service could not make a prediction "
                     f"(error {response.status_code})."
        }
    except (requests.exceptions.RequestException, ValueError, KeyError, TypeError):
        return {"error": "The service sent back an answer this page could not read."}


def show_result(prediction, probability):
    style = RESULT_STYLES["yes" if prediction == "yes" else "no"]
    percent = probability * 100
    st.html(f"""
<div class="result {style['css_class']}">
  <div class="gauge" role="img" aria-label="Model score {percent:.1f} percent"
       style="background: conic-gradient(var(--accent) {percent:.2f}%, #DCE3EC 0);">
    <div class="gauge-centre">
      <div class="gauge-value">{percent:.1f}%</div>
      <div class="gauge-label">model score</div>
    </div>
  </div>
  <div class="result-body">
    <div class="result-eyebrow">PREDICTION OUTCOME</div>
    <div class="result-title">{style['title']}</div>
    <div>{style['meaning']}</div>
    <div class="next-step"><strong>Recommended next step:</strong> {style['next_step']}</div>
    <div class="score-note">A higher score means the model sees the client as a
    better prospect. It is not the exact real-world chance of a yes.</div>
  </div>
</div>
""")


# ---------- Page ----------
st.set_page_config(
    page_title="Bank Marketing Intelligence",
    page_icon=":material/account_balance:",
    layout="wide",
)
apply_styles()

# Remembered between page updates.
st.session_state.setdefault("submitting", False)
st.session_state.setdefault("outcome", None)


def start_submission():
    st.session_state.submitting = True
    st.session_state.outcome = None


with st.container(key="page"):
    show_header(api_is_online(API_URL))

    # ----- 1. Client profile -----
    with st.container(border=True, key="card_client"):
        section_heading(
            ":material/person: 1. Client Profile",
            "Who the client is and their current credit position.",
        )
        left, right = st.columns(2, gap="large")
        with left:
            age = st.number_input("Age", min_value=17, max_value=120, value=56, step=1)
            job = dropdown("Job", JOBS, "housemaid")
            marital = dropdown("Marital status", MARITAL, "married")
            education = dropdown("Education", EDUCATION, "basic.4y")
        with right:
            default = dropdown(
                "Credit default", YES_NO, "no",
                help="Does the client have credit in default (not repaid as agreed)?",
            )
            housing = dropdown(
                "Housing loan", YES_NO, "no", help="Does the client have a housing loan?"
            )
            loan = dropdown(
                "Personal loan", YES_NO, "no", help="Does the client have a personal loan?"
            )

    # ----- 2. Contact information -----
    with st.container(border=True, key="card_contact"):
        section_heading(
            ":material/call: 2. Contact Information",
            "The current call and any earlier campaigns.",
        )
        left, right = st.columns(2, gap="large")
        with left:
            contact = dropdown("Contact type", CONTACT, "telephone")
            month = dropdown("Month of contact", MONTHS, "may")
            day_of_week = dropdown("Day of contact", DAYS, "mon")
            campaign = st.number_input(
                "Number of contacts in current campaign",
                min_value=1, value=1, step=1,
                help="Includes the current call, so the smallest value is 1.",
            )
        with right:
            contacted_before = st.radio(
                "Previously contacted", ["No", "Yes"], horizontal=True,
                help="Choose Yes if the client was contacted in an earlier campaign "
                     "and the number of days since then is known.",
            )
            if contacted_before == "Yes":
                pdays = st.number_input(
                    "Days since previous contact",
                    min_value=0, max_value=998, value=6, step=1,
                )
            else:
                pdays = 999  # the dataset's code for "not previously contacted"
            previous = st.number_input(
                "Number of previous contacts", min_value=0, value=0, step=1,
                help="Contacts made before this campaign.",
            )
            poutcome = dropdown("Previous campaign outcome", OUTCOMES, "nonexistent")

    # ----- 3. Economic indicators -----
    with st.container(border=True, key="card_economy"):
        section_heading(
            ":material/trending_up: 3. Economic Indicators",
            "The economy at the time of the call. Starting values come from the "
            "sample request.",
        )
        left, right = st.columns(2, gap="large")
        with left:
            emp_var_rate = st.number_input(
                "Employment variation rate", value=1.1, step=0.1, format="%.1f",
                help="How employment levels are changing. "
                     "Training data range: -3.4 to 1.4",
            )
            cons_price_idx = st.number_input(
                "Consumer price index", value=93.994, step=0.001, format="%.3f",
                help="A measure of the price of everyday goods. "
                     "Training data range: 92.201 to 94.767",
            )
            cons_conf_idx = st.number_input(
                "Consumer confidence index", value=-36.4, step=0.1, format="%.1f",
                help="How optimistic consumers feel about the economy. "
                     "Training data range: -50.8 to -26.9",
            )
        with right:
            euribor3m = st.number_input(
                "Euribor 3-month rate", value=4.857, step=0.001, format="%.3f",
                help="The 3-month interest rate for lending between European banks. "
                     "Training data range: 0.634 to 5.045",
            )
            nr_employed = st.number_input(
                "Number of employees", value=5191.0, step=0.1, format="%.1f",
                help="Employed people, in thousands. "
                     "Training data range: 4963.6 to 5228.1",
            )

    # The keys must match the API contract exactly (note the dots).
    customer_data = {
        "age": int(age),
        "job": job,
        "marital": marital,
        "education": education,
        "default": default,
        "housing": housing,
        "loan": loan,
        "contact": contact,
        "month": month,
        "day_of_week": day_of_week,
        "campaign": int(campaign),
        "pdays": int(pdays),
        "previous": int(previous),
        "poutcome": poutcome,
        "emp.var.rate": float(emp_var_rate),
        "cons.price.idx": float(cons_price_idx),
        "cons.conf.idx": float(cons_conf_idx),
        "euribor3m": float(euribor3m),
        "nr.employed": float(nr_employed),
    }

    # ----- Prediction -----
    st.button(
        "Predict Client Outcome",
        key="predict",
        type="primary",
        icon=":material/insights:",
        width="stretch",
        on_click=start_submission,
        disabled=st.session_state.submitting,  # blocks repeat clicks
    )

    if st.session_state.submitting:
        problem = find_problem(customer_data, contacted_before)
        if problem:
            outcome = {"error": problem}
        else:
            with st.spinner("Analysing the client profile..."):
                outcome = request_prediction(customer_data)
        st.session_state.outcome = {"data": customer_data, **outcome}
        st.session_state.submitting = False
        api_is_online.clear()  # re-check the status badge
        st.rerun()

    outcome = st.session_state.outcome
    if outcome is None:
        st.caption("Complete the three sections, then select Predict Client Outcome.")
    elif outcome["data"] != customer_data:
        st.info("The details have changed. Select Predict Client Outcome to update.")
    elif "error" in outcome:
        st.error(outcome["error"])
        if outcome.get("details"):
            st.code(outcome["details"])
    else:
        show_result(outcome["prediction"], outcome["probability"])