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
MANUAL = "Enter details manually"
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


st.set_page_config(page_title="Credit Risk Assessment", page_icon="🏦", layout="centered")
st.markdown(r"""
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 3.2rem; padding-bottom: 3rem; max-width: 920px;}
html, body, .stMarkdown, [data-testid="stWidgetLabel"] p, input, textarea {font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;}

/* header bar */
.topbar {background: #0f2a47; color: #fff; border-radius: 6px; padding: 1.25rem 1.6rem; margin-bottom: 1.4rem;
         display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #2f6db5;}
.topbar .title {font-size: 1.35rem; font-weight: 600; letter-spacing: .01em; line-height: 1.2;}
.topbar .sub {font-size: .85rem; color: #b9c8db; margin-top: .2rem;}
.topbar .tag {font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; color: #b9c8db;
              border: 1px solid #3d587a; border-radius: 3px; padding: .25rem .55rem;}

/* section headers */
.sec {display: flex; align-items: center; gap: .6rem; font-size: .78rem; font-weight: 700;
      letter-spacing: .1em; text-transform: uppercase; color: #0f2a47; margin: 0 0 .5rem 0;}
.sec .num {background: #0f2a47; color: #fff; border-radius: 3px; width: 1.35rem; height: 1.35rem;
           display: inline-flex; align-items: center; justify-content: center; font-size: .72rem; letter-spacing: 0;}
@media (prefers-color-scheme: dark) {.sec {color: #9db8d9;} .sec .num {background: #2f6db5;}}

/* form controls */
[data-testid="stForm"] {border: 0; padding: 0;}
[data-testid="stWidgetLabel"] p {font-size: .82rem; font-weight: 600; color: #475569;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 6px;}
[data-testid="stFormSubmitButton"] button {background: #0f2a47; border: 1px solid #0f2a47; color: #fff;
        border-radius: 4px; font-weight: 600; letter-spacing: .04em; padding: .65rem 1rem;}
[data-testid="stFormSubmitButton"] button:hover {background: #1b4170; border-color: #1b4170; color: #fff;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.25);}

/* result panel */
.panel {border: 1px solid rgba(128,128,128,.35); border-left: 5px solid; border-radius: 6px;
        padding: 1.2rem 1.5rem 1rem 1.5rem; margin-top: 1.2rem; background: rgba(128,128,128,.05);}
.panel.low {border-left-color: #1b7f5c;} .panel.med {border-left-color: #b7791f;} .panel.high {border-left-color: #b42318;}
.panel-head {display: flex; justify-content: space-between; align-items: center; margin-bottom: .9rem;}
.panel-title {font-size: .78rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; opacity: .8;}
.badge {font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: #fff;
        padding: .28rem .7rem; border-radius: 3px;}
.badge.low {background: #1b7f5c;} .badge.med {background: #b7791f;} .badge.high {background: #b42318;}
.panel-body {display: grid; grid-template-columns: 1fr 1.6fr; gap: 1.5rem; align-items: end;}
@media (max-width: 640px) {.panel-body {grid-template-columns: 1fr;}}
.lbl {font-size: .72rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; opacity: .6; margin-bottom: .15rem;}
.big {font-size: 2.7rem; font-weight: 700; line-height: 1.05; font-variant-numeric: tabular-nums;}
.rec {font-size: 1.05rem; font-weight: 600; line-height: 1.35;}

/* segmented scale */
.scale {margin-top: 1.3rem;}
.track {position: relative; display: flex; height: 10px; border-radius: 2px; overflow: visible;}
.seg.low {background: #1b7f5c;} .seg.med {background: #d9a43b;} .seg.high {background: #b42318;}
.seg:first-child {border-radius: 2px 0 0 2px;} .seg:last-of-type {border-radius: 0 2px 2px 0;}
.marker {position: absolute; top: -6px; width: 4px; height: 22px; background: #0f2a47; border: 2px solid #fff;
         border-radius: 2px; transform: translateX(-50%); box-shadow: 0 0 0 1px rgba(0,0,0,.35);}
.ticks {position: relative; height: 1.3rem; margin-top: .55rem; font-size: .72rem; opacity: .7; font-variant-numeric: tabular-nums;}
.ticks span {position: absolute; transform: translateX(-50%); white-space: nowrap;}
.ticks span.l {transform: none;} .ticks span.r {transform: translateX(-100%);}
.legend {display: flex; gap: 1.2rem; font-size: .74rem; opacity: .75; margin-top: .2rem;}
.legend i {display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .35rem; vertical-align: -1px;}
.note {font-size: .78rem; opacity: .7; margin-top: .8rem; padding-top: .7rem; border-top: 1px solid rgba(128,128,128,.25);}

/* KPI tiles */
.kpis {display: grid; grid-template-columns: repeat(3, 1fr); gap: .8rem; margin: .9rem 0 .4rem 0;}
@media (max-width: 640px) {.kpis {grid-template-columns: 1fr;}}
.kpi {border: 1px solid rgba(128,128,128,.3); border-radius: 6px; padding: .8rem 1rem;}
.kpi .v {font-size: 1.45rem; font-weight: 600; font-variant-numeric: tabular-nums;}

.foot {text-align: center; opacity: .55; font-size: .74rem; margin-top: 2rem; line-height: 1.5;}
</style>

<div class="topbar">
  <div><div class="title">Credit Risk Assessment</div>
  <div class="sub">Loan default scoring for credit officers</div></div>
  <div class="tag">Decision support</div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("**Policy settings**")
threshold = st.sidebar.slider(
    "Decline threshold", 0.05, 0.95, 0.50, 0.05,
    help="Applications at or above this default probability are flagged for decline or manual review. "
         "0.50 matches the model's own default / no-default cut-off.",
)
st.sidebar.caption("Risk bands: below half the threshold is low, from half up to the threshold is medium, "
                   "at or above the threshold is high.")

st.selectbox("Applicant source", [MANUAL] + [s["name"] for s in SAMPLES],
             key="sample", on_change=load_client,
             help="Load one of 10 example clients into the form, or enter a new applicant manually. "
                  "Any value can still be edited.")

with st.form("applicant", border=False):
    with st.container(border=True):
        st.markdown('<div class="sec"><span class="num">1</span>Applicant details</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        age = c1.number_input("Age (years)", min_value=18, max_value=80, step=1, key="f_age", help="Whole number, 18 to 80")
        employment_years = c2.number_input("Years employed", min_value=0.0, max_value=40.0, step=0.5, key="f_emp", help="Decimal, 0 to 40")
        annual_income = c1.number_input("Annual income", min_value=12000.0, max_value=400000.0, step=1000.0, key="f_inc",
                                        help="Decimal, 12,000 to 400,000")
        home_ownership = c2.selectbox("Home ownership", HOME, key="f_home", format_func=str.title)

    with st.container(border=True):
        st.markdown('<div class="sec"><span class="num">2</span>Loan details</div>', unsafe_allow_html=True)
        c3, c4 = st.columns(2)
        loan_amount = c3.number_input("Loan amount", min_value=1000.0, max_value=100000.0, step=500.0, key="f_amt",
                                      help="Decimal, 1,000 to 100,000")
        loan_term_months = c4.selectbox("Term (months)", TERMS, key="f_term")
        interest_rate = c3.number_input("Interest rate (%)", min_value=3.0, max_value=30.0, step=0.1, key="f_rate",
                                        help="Decimal, 3 to 30")
        loan_purpose = c4.selectbox("Purpose", PURPOSES, key="f_purpose",
                                    format_func=lambda x: x.replace("_", " ").title())

    with st.container(border=True):
        st.markdown('<div class="sec"><span class="num">3</span>Credit history</div>', unsafe_allow_html=True)
        c5, c6 = st.columns(2)
        credit_score = c5.number_input("Credit score", min_value=300, max_value=850, step=1, key="f_score",
                                       help="Whole number, 300 to 850")
        debt_to_income = c6.number_input("Debt-to-income ratio", min_value=0.0, max_value=0.9, step=0.01, key="f_dti",
                                         help="Decimal, 0.00 to 0.90 (0.28 = 28%)")
        num_open_accounts = c5.number_input("Open accounts", min_value=0, max_value=30, step=1, key="f_open",
                                            help="Whole number, 0 to 30")
        num_delinquencies = c6.number_input("Past delinquencies", min_value=0, max_value=15, step=1, key="f_delq",
                                            help="Whole number, 0 to 15")

    submitted = st.form_submit_button("RUN ASSESSMENT", type="primary", use_container_width=True)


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
    """Return (probability, label), tolerant to key spelling."""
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
        with st.spinner("Contacting scoring service (first request can take a few seconds)..."):
            resp = requests.post(f"{API_URL}/predict", json=payload, timeout=30)
            resp.raise_for_status()
            body = resp.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Could not get a prediction: {e}")
        st.stop()

    prob, label = extract_result(body)
    if prob is None:
        st.warning("A response was returned, but no probability field was recognised.")
        st.json(body)
    else:
        if prob >= threshold:
            cls, tag, verdict = "high", "High risk", "Decline, or refer for manual review"
        elif prob >= threshold / 2:
            cls, tag, verdict = "med", "Medium risk", "Approve with caution; below decline threshold"
        else:
            cls, tag, verdict = "low", "Low risk", "Approve"
        pin = min(prob, 1.0) * 100
        w1, w2 = threshold / 2 * 100, threshold / 2 * 100
        w3 = 100 - w1 - w2
        lab = ""
        if label is not None:
            lab = ("Model classification at its 0.50 cut-off: "
                   + ("<b>predicted to default</b>" if str(label) in ("1", "True", "true") else "<b>predicted not to default</b>"))
        pay = monthly_payment(loan_amount, interest_rate, loan_term_months)
        st.markdown(f"""
<div class="panel {cls}">
  <div class="panel-head"><span class="panel-title">Assessment summary</span><span class="badge {cls}">{tag}</span></div>
  <div class="panel-body">
    <div><div class="lbl">Default probability</div><div class="big">{prob:.1%}</div></div>
    <div><div class="lbl">Recommendation</div><div class="rec">{verdict}</div></div>
  </div>
  <div class="scale">
    <div class="track">
      <div class="seg low" style="width:{w1}%"></div><div class="seg med" style="width:{w2}%"></div><div class="seg high" style="width:{w3}%"></div>
      <div class="marker" style="left:{pin}%"></div>
    </div>
    <div class="ticks"><span class="l" style="left:0">0%</span><span style="left:{w1}%">{threshold/2:.0%}</span>
      <span style="left:{w1+w2}%">{threshold:.0%}</span><span class="r" style="left:100%">100%</span></div>
    <div class="legend"><span><i style="background:#1b7f5c"></i>Low</span><span><i style="background:#d9a43b"></i>Medium</span><span><i style="background:#b42318"></i>High</span></div>
  </div>
  {f'<div class="note">{lab}</div>' if lab else ''}
</div>
<div class="kpis">
  <div class="kpi"><div class="lbl">Loan-to-income</div><div class="v">{loan_amount / annual_income:.0%}</div></div>
  <div class="kpi"><div class="lbl">Est. monthly payment</div><div class="v">{pay:,.0f}</div></div>
  <div class="kpi"><div class="lbl">Payment / monthly income</div><div class="v">{pay / (annual_income / 12):.1%}</div></div>
</div>""", unsafe_allow_html=True)

    if st.session_state.get("actual") is not None:
        with st.expander("Reveal actual outcome (sample clients only)"):
            actual = st.session_state["actual"]
            st.write(f"**{st.session_state['sample']}** " + ("actually defaulted." if actual else "actually repaid."))
            if prob is not None:
                st.write("Model decision was " + ("correct" if (prob >= threshold) == bool(actual) else "incorrect")
                         + f" at a {threshold:.0%} threshold.")

    with st.expander("Technical details (request / response)"):
        st.json(payload)
        st.json(body)

st.markdown('<div class="foot">Scores are model estimates intended to support, not replace, credit officer judgement.<br>'
            'Model served on AWS Lambda.</div>', unsafe_allow_html=True)