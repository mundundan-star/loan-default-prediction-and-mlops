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
SAMPLES = [
    {'name': 'Client 1', 'f_age': 54, 'f_emp': 19.4, 'f_inc': 24999.0, 'f_home': 'MORTGAGE', 'f_amt': 10175.0, 'f_term': 36, 'f_rate': 10.65, 'f_purpose': 'home_improvement', 'f_score': 638, 'f_dti': 0.379, 'f_open': 8, 'f_delq': 0, 'actual': 0},
    {'name': 'Client 2', 'f_age': 44, 'f_emp': 14.4, 'f_inc': 46647.0, 'f_home': 'RENT', 'f_amt': 18674.0, 'f_term': 24, 'f_rate': 5.34, 'f_purpose': 'debt_consolidation', 'f_score': 850, 'f_dti': 0.304, 'f_open': 4, 'f_delq': 0, 'actual': 0},
    {'name': 'Client 3', 'f_age': 21, 'f_emp': 0.0, 'f_inc': 34580.0, 'f_home': 'MORTGAGE', 'f_amt': 7237.0, 'f_term': 36, 'f_rate': 9.58, 'f_purpose': 'debt_consolidation', 'f_score': 675, 'f_dti': 0.332, 'f_open': 5, 'f_delq': 2, 'actual': 0},
    {'name': 'Client 4', 'f_age': 28, 'f_emp': 0.2, 'f_inc': 35099.0, 'f_home': 'MORTGAGE', 'f_amt': 16000.0, 'f_term': 24, 'f_rate': 10.11, 'f_purpose': 'medical', 'f_score': 617, 'f_dti': 0.307, 'f_open': 5, 'f_delq': 0, 'actual': 0},
    {'name': 'Client 5', 'f_age': 35, 'f_emp': 14.9, 'f_inc': 44855.0, 'f_home': 'MORTGAGE', 'f_amt': 4945.0, 'f_term': 36, 'f_rate': 12.01, 'f_purpose': 'debt_consolidation', 'f_score': 645, 'f_dti': 0.261, 'f_open': 4, 'f_delq': 1, 'actual': 1},
    {'name': 'Client 6', 'f_age': 50, 'f_emp': 8.6, 'f_inc': 50221.0, 'f_home': 'MORTGAGE', 'f_amt': 2950.0, 'f_term': 24, 'f_rate': 10.73, 'f_purpose': 'business', 'f_score': 623, 'f_dti': 0.522, 'f_open': 10, 'f_delq': 1, 'actual': 0},
    {'name': 'Client 7', 'f_age': 28, 'f_emp': 4.8, 'f_inc': 32581.0, 'f_home': 'RENT', 'f_amt': 18142.0, 'f_term': 48, 'f_rate': 7.14, 'f_purpose': 'other', 'f_score': 661, 'f_dti': 0.505, 'f_open': 5, 'f_delq': 0, 'actual': 1},
    {'name': 'Client 8', 'f_age': 62, 'f_emp': 19.7, 'f_inc': 40674.0, 'f_home': 'MORTGAGE', 'f_amt': 5107.0, 'f_term': 36, 'f_rate': 9.78, 'f_purpose': 'business', 'f_score': 667, 'f_dti': 0.42, 'f_open': 4, 'f_delq': 0, 'actual': 0},
    {'name': 'Client 9', 'f_age': 43, 'f_emp': 7.2, 'f_inc': 49761.0, 'f_home': 'MORTGAGE', 'f_amt': 9636.0, 'f_term': 60, 'f_rate': 11.49, 'f_purpose': 'education', 'f_score': 703, 'f_dti': 0.403, 'f_open': 9, 'f_delq': 0, 'actual': 0},
    {'name': 'Client 10', 'f_age': 32, 'f_emp': 0.6, 'f_inc': 52536.0, 'f_home': 'MORTGAGE', 'f_amt': 28524.0, 'f_term': 36, 'f_rate': 10.9, 'f_purpose': 'debt_consolidation', 'f_score': 661, 'f_dti': 0.35, 'f_open': 7, 'f_delq': 0, 'actual': 1},
]
MANUAL = "— Enter manually —"
DEFAULTS = {"f_age": 35, "f_emp": 5.0, "f_inc": 55000.0, "f_home": "RENT", "f_amt": 15000.0, "f_term": 36,
            "f_rate": 11.5, "f_purpose": "debt_consolidation", "f_score": 690, "f_dti": 0.28,
            "f_open": 4, "f_delq": 0}
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)
st.session_state.setdefault("actual", None)


def load_client():
    choice = st.session_state["sample"]
    if choice == MANUAL:
        st.session_state.update(DEFAULTS)
        st.session_state["actual"] = None
    else:
        c = next(s for s in SAMPLES if s["name"] == choice)
        st.session_state.update({k: v for k, v in c.items() if k.startswith("f_")})
        st.session_state["actual"] = c["actual"]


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
    "Decline threshold", 0.05, 0.95, 0.50, 0.05,
    help="Applications at or above this default probability are flagged for decline/review. "
         "0.50 matches the model's own default/no-default cut-off.",
)
st.sidebar.caption("Below half the threshold = low risk. Between half and the threshold = medium. "
                   "At or above = high.")

st.selectbox("Load a sample client (optional)", [MANUAL] + [s["name"] for s in SAMPLES],
             key="sample", on_change=load_client,
             help="Fills the form with one of 10 example clients. You can still edit any value.")

with st.form("applicant", border=False):
    with st.container(border=True):
        st.markdown('<p class="sec">👤 Applicant</p>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        age = c1.number_input("Age (years)", min_value=18, max_value=80, step=1, key="f_age", help="Whole number, 18 to 80")
        employment_years = c2.number_input("Years employed", min_value=0.0, max_value=40.0, step=0.5, key="f_emp", help="Decimal, 0 to 40")
        annual_income = c1.number_input("Annual income", min_value=12000.0, max_value=400000.0, step=1000.0, key="f_inc",
                                        help="Decimal, 12,000 to 400,000")
        home_ownership = c2.selectbox("Home ownership", HOME, key="f_home")

    with st.container(border=True):
        st.markdown('<p class="sec">💰 Loan</p>', unsafe_allow_html=True)
        c3, c4 = st.columns(2)
        loan_amount = c3.number_input("Loan amount", min_value=1000.0, max_value=100000.0, step=500.0, key="f_amt",
                                      help="Decimal, 1,000 to 100,000")
        loan_term_months = c4.selectbox("Term (months)", TERMS, key="f_term")
        interest_rate = c3.number_input("Interest rate (%)", min_value=3.0, max_value=30.0, step=0.1, key="f_rate",
                                        help="Decimal, 3 to 30")
        loan_purpose = c4.selectbox("Purpose", PURPOSES, key="f_purpose",
                                    format_func=lambda x: x.replace("_", " ").title())

    with st.container(border=True):
        st.markdown('<p class="sec">📊 Credit history</p>', unsafe_allow_html=True)
        c5, c6 = st.columns(2)
        credit_score = c5.number_input("Credit score", min_value=300, max_value=850, step=1, key="f_score",
                                       help="Whole number, 300 to 850")
        debt_to_income = c6.number_input("Debt-to-income ratio", min_value=0.0, max_value=0.9, step=0.01, key="f_dti",
                                         help="Decimal, 0.00 to 0.90 (0.28 = 28%)")
        num_open_accounts = c5.number_input("Open accounts", min_value=0, max_value=30, step=1, key="f_open",
                                            help="Whole number, 0 to 30")
        num_delinquencies = c6.number_input("Past delinquencies", min_value=0, max_value=15, step=1, key="f_delq",
                                            help="Whole number, 0 to 15")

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


def _norm(k):
    return "".join(ch if ch.isalnum() else "_" for ch in str(k).lower()).strip("_")


def extract_result(body):
    """Return (probability, label). Tolerant to key spelling, e.g. 'default probability',
    'default_probability', 'Default-Probability'."""
    if not isinstance(body, dict):
        return None, None
    prob, label = None, None
    for k, v in body.items():
        nk = _norm(k)
        if "prob" in nk:
            if isinstance(v, (int, float)):
                prob = float(v)
            elif isinstance(v, list) and v and isinstance(v[-1], (int, float)):
                prob = float(v[-1])
        elif any(t in nk for t in ("prediction", "label", "class")) and isinstance(v, (int, float, str, bool)):
            label = v
    return prob, label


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

    prob, label = extract_result(body)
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
        pin = min(prob, 1.0) * 100            # gauge spans 0% to 100%
        thr = min(threshold, 1.0) * 100
        st.markdown(f"""
        <div class="res {cls}">
          <div class="tag">{tag}</div>
          <div class="big">{prob:.1%}</div>
          <div class="verdict">{verdict}</div>
          <div class="gauge"><div class="thr" style="left:{thr}%"></div><div class="pin" style="left:{pin}%"></div></div>
          <div class="gl"><span>0%</span><span>dashed line = your threshold ({threshold:.0%})</span><span>100%</span></div>
        </div>""", unsafe_allow_html=True)

        if label is not None:
            st.caption("Model's own label (at its 0.50 cut-off): "
                       + ("**will default**" if str(label) in ("1", "True", "true") else "**will not default**"))
        pay = monthly_payment(loan_amount, interest_rate, loan_term_months)
        st.write("")
        k1, k2, k3 = st.columns(3)
        k1.metric("Loan-to-income", f"{loan_amount / annual_income:.0%}")
        k2.metric("Est. monthly payment", f"{pay:,.0f}")
        k3.metric("Payment / monthly income", f"{pay / (annual_income / 12):.1%}")

    if st.session_state.get("actual") is not None:
        with st.expander("Reveal actual outcome (sample clients only)"):
            actual = st.session_state["actual"]
            st.write(f"**{st.session_state['sample']}** " + ("actually defaulted." if actual else "actually repaid."))
            if prob is not None:
                st.write("Model decision was " + ("correct ✔" if (prob >= threshold) == bool(actual) else "incorrect ✘")
                         + f" at a {threshold:.0%} threshold.")

    with st.expander("Request / response details"):
        st.json(payload)
        st.json(body)

st.markdown('<div class="foot">Model served on AWS Lambda · scores are estimates to support, not replace, officer judgement</div>',
            unsafe_allow_html=True)