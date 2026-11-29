import os

import requests
import streamlit as st

DEFAULT_URL = "https://qdofr4ynfkz4w52peav7mwgmyi0kyrvv.lambda-url.us-east-1.on.aws"
try:
    API_URL = st.secrets.get("LOAN_API_URL", None)
except Exception:
    API_URL = None
API_URL = (API_URL or os.getenv("LOAN_API_URL") or DEFAULT_URL).rstrip("/")

HOME = ["MORTGAGE", "OWN", "RENT"]
PURPOSES = ["business", "debt_consolidation", "education", "home_improvement", "medical", "other"]
TERMS = [12, 24, 36, 48, 60]

st.set_page_config(page_title="Loan Default Risk", page_icon="🏦", layout="centered")

st.markdown("""
<style>
.block-container {padding-top: 4rem; max-width: 880px;}
.hero {background: linear-gradient(135deg, #0b2545 0%, #13508f 100%); color: #fff;
       padding: 1.6rem 1.8rem; border-radius: 16px; margin-bottom: 1.2rem;}
.hero h1 {color:#fff; font-size: 1.9rem; margin: 0 0 .25rem 0; padding: 0;}
.hero p {color: #cfe0f5; margin: 0; font-size: .98rem;}
.sec {font-weight: 700; font-size: 1.02rem; margin: 0 0 .4rem 0; letter-spacing: .01em;}
.res {border-radius: 16px; padding: 1.4rem 1.6rem; margin-top: .8rem; border: 1px solid;}
.res.low  {background: rgba(34,160,90,.12);  border-color: rgba(34,160,90,.55);}
.res.med  {background: rgba(230,160,20,.14); border-color: rgba(230,160,20,.65);}
.res.high {background: rgba(220,60,60,.13);  border-color: rgba(220,60,60,.6);}
.res .tag {font-size: .8rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; opacity: .85;}
.res .big {font-size: 3rem; font-weight: 800; line-height: 1.1; margin: .1rem 0;}
.res .verdict {font-size: 1.05rem; font-weight: 600;}
.gauge {position: relative; height: 14px; border-radius: 8px; margin: 1.1rem 0 .3rem 0;
        background: linear-gradient(90deg, #22a05a 0%, #e6a014 50%, #dc3c3c 100%);}
.gauge .pin {position:absolute; top:-5px; width: 6px; height: 24px; background:#fff;
             border: 2px solid #111; border-radius: 4px; transform: translateX(-50%);}
.gauge .thr {position:absolute; top:-8px; width: 0; height: 30px; border-left: 2px dashed rgba(128,128,128,.9);}
.gl {display:flex; justify-content:space-between; font-size:.75rem; opacity:.7;}
.foot {text-align:center; opacity:.55; font-size:.78rem; margin-top: 1.5rem;}
</style>
<div class="hero">
  <h1>🏦 Loan Default Risk Assessment</h1>
  <p>Enter the applicant's details and get a default-risk score from the deployed model.</p>
</div>
""", unsafe_allow_html=True)

threshold = st.sidebar.slider(
    "Decline threshold", 0.05, 0.90, 0.25, 0.05,
    help="Applications at or above this default probability are flagged for decline/review. "
         "Only ~12% of loans default, so values well below 0.5 are normal.",
)
st.sidebar.caption("Below half the threshold = low risk. Between half and the threshold = medium. "
                   "At or above = high.")

with st.form("applicant", border=False):
    with st.container(border=True):
        st.markdown('<p class="sec">👤 Applicant</p>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        age = c1.number_input("Age (years)", 18, 80, 35, 1, help="Whole number, 18 to 80")
        employment_years = c2.number_input("Years employed", 0.0, 40.0, 5.0, 0.5, help="Decimal, 0 to 40")
        annual_income = c1.number_input("Annual income", 12000.0, 400000.0, 55000.0, 1000.0,
                                        help="Decimal, 12,000 to 400,000")
        home_ownership = c2.selectbox("Home ownership", HOME, index=2)

    with st.container(border=True):
        st.markdown('<p class="sec">💰 Loan</p>', unsafe_allow_html=True)
        c3, c4 = st.columns(2)
        loan_amount = c3.number_input("Loan amount", 1000.0, 100000.0, 15000.0, 500.0,
                                      help="Decimal, 1,000 to 100,000")
        loan_term_months = c4.selectbox("Term (months)", TERMS, index=2)
        interest_rate = c3.number_input("Interest rate (%)", 3.0, 30.0, 11.5, 0.1, help="Decimal, 3 to 30")
        loan_purpose = c4.selectbox("Purpose", PURPOSES, index=1,
                                    format_func=lambda x: x.replace("_", " ").title())

    with st.container(border=True):
        st.markdown('<p class="sec">📊 Credit history</p>', unsafe_allow_html=True)
        c5, c6 = st.columns(2)
        credit_score = c5.number_input("Credit score", 300, 850, 690, 1, help="Whole number, 300 to 850")
        debt_to_income = c6.number_input("Debt-to-income ratio", 0.0, 0.9, 0.28, 0.01,
                                         help="Decimal, 0.00 to 0.90 (0.28 = 28%)")
        num_open_accounts = c5.number_input("Open accounts", 0, 30, 4, 1, help="Whole number, 0 to 30")
        num_delinquencies = c6.number_input("Past delinquencies", 0, 15, 0, 1, help="Whole number, 0 to 15")

    submitted = st.form_submit_button("Assess risk", type="primary", use_container_width=True)


def build_payload():
    payload = {
        "age": int(age),
        "annual_income": float(annual_income),
        "employment_years": float(employment_years),
        "credit_score": float(credit_score),
        "loan_amount": float(loan_amount),
        "loan_term_months": int(loan_term_months),
        "interest_rate": float(interest_rate),
        "debt_to_income": float(debt_to_income),
        "num_open_accounts": int(num_open_accounts),
        "num_delinquencies": int(num_delinquencies),
        "home_ownership_OWN": int(home_ownership == "OWN"),
        "home_ownership_RENT": int(home_ownership == "RENT"),
        # spelled exactly as in the notebook payload that worked
        "loan_purpose_debt_consolidatio": 0,
    }
    for p in PURPOSES[1:]:  # "business" is the dropped baseline
        payload[f"loan_purpose_{p}"] = int(loan_purpose == p)
    return payload


def extract_probability(body):
    if not isinstance(body, dict):
        return None
    for k in ("default_probability", "probability", "proba", "prob", "probability_of_default"):
        v = body.get(k)
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, list) and v:
            return float(v[-1])
    return None


def monthly_payment(principal, annual_rate_pct, months):
    r = annual_rate_pct / 100 / 12
    return principal / months if r == 0 else principal * r / (1 - (1 + r) ** -months)


if submitted:
    payload = build_payload()
    try:
        with st.spinner("Contacting model (first call can take a few seconds)..."):
            resp = requests.post(f"{API_URL}/predict", json=payload, timeout=30)
            resp.raise_for_status()
            body = resp.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Could not get a prediction: {e}")
        st.stop()

    prob = extract_probability(body)
    if prob is None:
        st.warning("Prediction returned, but no probability field was recognised.")
        st.json(body)
    else:
        if prob >= threshold:
            cls, tag, verdict = "high", "High risk", "⚠️ Recommend: decline or send for manual review"
        elif prob >= threshold / 2:
            cls, tag, verdict = "med", "Medium risk", "🟡 Below threshold, approve with caution"
        else:
            cls, tag, verdict = "low", "Low risk", "✅ Recommend: approve"
        pin = min(prob / 0.5, 1.0) * 100       # gauge spans 0% to 50%
        thr = min(threshold / 0.5, 1.0) * 100
        st.markdown(f"""
        <div class="res {cls}">
          <div class="tag">{tag}</div>
          <div class="big">{prob:.1%}</div>
          <div class="verdict">{verdict}</div>
          <div class="gauge"><div class="thr" style="left:{thr}%"></div><div class="pin" style="left:{pin}%"></div></div>
          <div class="gl"><span>0%</span><span>dashed line = your threshold ({threshold:.0%})</span><span>50%+</span></div>
        </div>""", unsafe_allow_html=True)

        pay = monthly_payment(loan_amount, interest_rate, loan_term_months)
        st.write("")
        k1, k2, k3 = st.columns(3)
        k1.metric("Loan-to-income", f"{loan_amount / annual_income:.0%}")
        k2.metric("Est. monthly payment", f"{pay:,.0f}")
        k3.metric("Payment / monthly income", f"{pay / (annual_income / 12):.1%}")

    with st.expander("Request / response details"):
        st.json(payload)
        st.json(body)

st.markdown('<div class="foot">Model served on AWS Lambda · scores are estimates to support, not replace, officer judgement</div>',
            unsafe_allow_html=True)