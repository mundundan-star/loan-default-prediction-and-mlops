import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv(
    "LOAN_API_URL",
    "https://qdofr4ynfkz4w52peav7mwgmyi0kyrvv.lambda-url.us-east-1.on.aws",
).rstrip("/")

HOME = ["MORTGAGE", "RENT", "OWN"]
PURPOSES = ["business", "debt_consolidation", "education", "home_improvement", "medical", "other"]

st.set_page_config(page_title="Loan Default Risk", page_icon="🏦", layout="wide")


@st.cache_data
def load_simulation() -> pd.DataFrame:
    return pd.read_csv(os.path.join(os.path.dirname(__file__), "simulation.csv"))


def build_payload(f: dict) -> dict:
    """Map form values to the one-hot schema the deployed model expects
    (MORTGAGE and 'business' are the dropped baseline categories)."""
    payload = {
        "age": int(f["age"]),
        "annual_income": float(f["annual_income"]),
        "employment_years": float(f["employment_years"]),
        "credit_score": float(f["credit_score"]),
        "loan_amount": float(f["loan_amount"]),
        "loan_term_months": int(f["loan_term_months"]),
        "interest_rate": float(f["interest_rate"]),
        "debt_to_income": float(f["debt_to_income"]),
        "num_open_accounts": int(f["num_open_accounts"]),
        "num_delinquencies": int(f["num_delinquencies"]),
        "home_ownership_OWN": int(f["home_ownership"] == "OWN"),
        "home_ownership_RENT": int(f["home_ownership"] == "RENT"),
        # key spelled exactly as in the notebook payload that worked
        "loan_purpose_debt_consolidatio": 0,
    }
    for p in PURPOSES[1:]:
        payload[f"loan_purpose_{p}"] = int(f["loan_purpose"] == p)
    return payload


def extract_probability(body):
    """Be tolerant about the response shape; returns (probability|None, label|None)."""
    if not isinstance(body, dict):
        return None, None
    prob = None
    for k in ("default_probability", "probability", "proba", "prob", "probability_of_default"):
        if isinstance(body.get(k), (int, float)):
            prob = float(body[k])
            break
        if isinstance(body.get(k), list) and body[k]:
            prob = float(body[k][-1] if len(body[k]) > 1 else body[k][0])
            break
    label = None
    for k in ("prediction", "default", "label", "predicted_class"):
        if k in body and not isinstance(body[k], (dict, list)):
            label = body[k]
            break
    return prob, label


def call_api(payload: dict):
    r = requests.post(f"{API_URL}/predict", json=payload, timeout=30)
    r.raise_for_status()
    return r.json()


# ---------- Sidebar ----------
st.sidebar.header("Settings")
threshold = st.sidebar.slider(
    "Decline threshold", 0.05, 0.90, 0.25, 0.05,
    help="Applications with default probability at or above this are flagged for decline/review. "
         "Only ~12% of loans default, so thresholds well below 0.5 are normal.",
)
mode = st.sidebar.radio("Applicant source", ["Pick from simulation set", "Enter manually"])
st.sidebar.caption(f"Endpoint: {API_URL}")

st.title("🏦 Loan Default Risk Assessment")
st.caption("Enter or select an applicant, then get a default probability from the deployed model.")

# ---------- Applicant input ----------
defaults = dict(age=35, annual_income=55000, employment_years=5.0, credit_score=690,
                loan_amount=15000, loan_term_months=36, interest_rate=11.5, debt_to_income=0.28,
                num_open_accounts=5, num_delinquencies=0, home_ownership="RENT",
                loan_purpose="debt_consolidation")
actual = None

if mode == "Pick from simulation set":
    sim = load_simulation()
    c1, c2 = st.columns([3, 1])
    with c1:
        loan_id = st.selectbox("Loan ID", sim["loan_id"].tolist())
    with c2:
        st.write("")
        if st.button("🎲 Random applicant"):
            st.session_state["rand_id"] = int(sim["loan_id"].sample(1).iloc[0])
            st.rerun()
    if "rand_id" in st.session_state:
        loan_id = st.session_state.pop("rand_id")
        st.info(f"Random applicant selected: loan {loan_id}")
    row = sim.loc[sim["loan_id"] == loan_id].iloc[0]
    defaults.update({k: row[k] for k in defaults})
    actual = int(row["default"])
    form_disabled = True
else:
    form_disabled = False

with st.form("applicant"):
    a, b, c = st.columns(3)
    with a:
        st.subheader("Applicant")
        age = st.number_input("Age", 18, 80, int(defaults["age"]), disabled=form_disabled)
        annual_income = st.number_input("Annual income", 0, 1_000_000, int(defaults["annual_income"]), 1000, disabled=form_disabled)
        employment_years = st.number_input("Years employed", 0.0, 50.0, float(defaults["employment_years"]), 0.5, disabled=form_disabled)
        home_ownership = st.selectbox("Home ownership", HOME, HOME.index(defaults["home_ownership"]), disabled=form_disabled)
    with b:
        st.subheader("Loan")
        loan_amount = st.number_input("Loan amount", 500, 200_000, int(defaults["loan_amount"]), 500, disabled=form_disabled)
        terms = [12, 24, 36, 48, 60]
        loan_term_months = st.selectbox("Term (months)", terms, terms.index(int(defaults["loan_term_months"])), disabled=form_disabled)
        interest_rate = st.number_input("Interest rate (%)", 1.0, 40.0, float(defaults["interest_rate"]), 0.1, disabled=form_disabled)
        loan_purpose = st.selectbox("Purpose", PURPOSES, PURPOSES.index(defaults["loan_purpose"]), disabled=form_disabled)
    with c:
        st.subheader("Credit history")
        credit_score = st.number_input("Credit score", 300, 850, int(defaults["credit_score"]), disabled=form_disabled)
        debt_to_income = st.number_input("Debt-to-income ratio", 0.0, 1.0, float(defaults["debt_to_income"]), 0.01, disabled=form_disabled)
        num_open_accounts = st.number_input("Open accounts", 0, 40, int(defaults["num_open_accounts"]), disabled=form_disabled)
        num_delinquencies = st.number_input("Past delinquencies", 0, 20, int(defaults["num_delinquencies"]), disabled=form_disabled)
    submitted = st.form_submit_button("Assess risk", type="primary", use_container_width=True)

# ---------- Prediction ----------
if submitted:
    values = dict(age=age, annual_income=annual_income, employment_years=employment_years,
                  credit_score=credit_score, loan_amount=loan_amount, loan_term_months=loan_term_months,
                  interest_rate=interest_rate, debt_to_income=debt_to_income,
                  num_open_accounts=num_open_accounts, num_delinquencies=num_delinquencies,
                  home_ownership=home_ownership, loan_purpose=loan_purpose)
    payload = build_payload(values)
    try:
        with st.spinner("Calling model endpoint (first call may take a few seconds: Lambda cold start)..."):
            body = call_api(payload)
    except requests.exceptions.RequestException as e:
        st.error(f"Could not get a prediction: {e}")
        st.stop()

    prob, label = extract_probability(body)
    st.divider()
    if prob is None:
        st.warning("Prediction returned, but no probability field was recognised. Raw response below.")
        st.json(body)
    else:
        flagged = prob >= threshold
        m1, m2, m3 = st.columns(3)
        m1.metric("Default probability", f"{prob:.1%}")
        m2.metric("Threshold", f"{threshold:.0%}")
        m3.metric("Loan-to-income", f"{loan_amount / max(annual_income, 1):.0%}")
        st.progress(min(prob, 1.0))
        if flagged:
            st.error("⚠️ **Recommend: decline / manual review** — risk is at or above the threshold.")
        else:
            st.success("✅ **Recommend: approve** — risk is below the threshold.")
        if actual is not None:
            with st.expander("Reveal actual outcome (simulation only)"):
                st.write("Actually defaulted" if actual else "Actually repaid")
                st.write("Model decision was " + ("correct ✔" if flagged == bool(actual) else "incorrect ✘"))
    with st.expander("Request / response details"):
        st.write("Payload sent"); st.json(payload)
        st.write("Response"); st.json(body)
