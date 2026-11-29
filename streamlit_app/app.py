import html
import io
import os
from datetime import datetime, timezone
from xml.sax.saxutils import escape as xml_escape

import requests
import streamlit as st

DEFAULT_URL = "https://qdofr4ynfkz4w52peav7mwgmyi0kyrvv.lambda-url.us-east-1.on.aws"
try:
    API_URL = st.secrets.get("LOAN_API_URL", None)
except Exception:
    API_URL = None
API_URL = (API_URL or os.getenv("LOAN_API_URL") or DEFAULT_URL).rstrip("/")

THRESHOLD = 0.50          # fixed: the model's own default / no-default cut-off
LOW_CUT = THRESHOLD / 2   # below this = low risk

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
DEFAULTS = {"f_name": "", "f_age": 35, "f_emp": 5.0, "f_inc": 55000.0, "f_home": "RENT", "f_amt": 15000.0,
            "f_term": 36, "f_rate": 11.5, "f_purpose": "debt_consolidation", "f_score": 690, "f_dti": 0.28,
            "f_open": 4, "f_delq": 0}
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)
st.session_state.setdefault("f_officer", "")
st.session_state.setdefault("result", None)


def load_client():
    choice = st.session_state["sample"]
    if choice == MANUAL:
        st.session_state.update(DEFAULTS)
    else:
        c = next(s for s in SAMPLES if s["name"] == choice)
        st.session_state.update({k: v for k, v in c.items() if k.startswith("f_")})
        st.session_state["f_name"] = c["name"]


# ----------------------------------------------------------------------------- PDF report
def build_pdf(r):
    from reportlab.graphics.shapes import Drawing, Line, Rect, String
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    NAVY, SLATE, LIGHT = colors.HexColor("#0f2a47"), colors.HexColor("#475569"), colors.HexColor("#e2e8f0")
    RISK = {"low": colors.HexColor("#1b7f5c"), "med": colors.HexColor("#b7791f"), "high": colors.HexColor("#b42318")}
    W = 174 * mm - 12   # frame width minus its 6pt side paddings
    i = r["inp"]
    col = RISK[r["cls"]]

    def P(text, size=9, bold=False, color=colors.black, align=0, leading=None, **kw):
        st_ = ParagraphStyle("x", fontName="Helvetica-Bold" if bold else "Helvetica", fontSize=size,
                             leading=leading or size * 1.3, textColor=color, alignment=align, **kw)
        return Paragraph(text, st_)

    def section(title, rows):
        data = [[P(title.upper(), 8, True, NAVY), ""]] + [[P(k, 8.5, color=SLATE), P(xml_escape(str(v)), 9, True)] for k, v in rows]
        t = Table(data, colWidths=[W * 0.42, W * 0.58])
        t.setStyle(TableStyle([
            ("SPAN", (0, 0), (1, 0)), ("LINEBELOW", (0, 0), (1, 0), 1.2, NAVY),
            ("LINEBELOW", (0, 1), (1, -1), 0.4, LIGHT), ("TOPPADDING", (0, 0), (-1, -1), 2.4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4), ("LEFTPADDING", (0, 0), (-1, -1), 2), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        return t

    story = []
    head = Table([[P("Mali Nkwali Finance", 18, True, colors.white),
                   P(f"Ref: {r['ref']}<br/>{r['stamp']}", 8.5, False, colors.HexColor("#b9c8db"), 2)],
                  [P("Credit Risk Assessment Report  |  Loan default scoring", 9.5, False, colors.HexColor("#b9c8db")), ""]],
                 colWidths=[W * 0.62, W * 0.38])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LINEBELOW", (0, -1), (-1, -1), 3, colors.HexColor("#2f6db5")),
                              ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                              ("TOPPADDING", (0, 0), (-1, 0), 12), ("BOTTOMPADDING", (0, 1), (-1, 1), 11),
                              ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [head, Spacer(1, 7 * mm)]

    who = xml_escape(i["name"]) if i["name"] else "Not provided"
    story += [P(f"<b>Applicant:</b> {who}", 10), Spacer(1, 4 * mm)]

    badge = Table([[P(r["tag"].upper(), 8.5, True, colors.white, 1)]], colWidths=[30 * mm], hAlign="LEFT")
    badge.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), col), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    summary = Table([[[P("DEFAULT PROBABILITY", 7.5, True, SLATE), Spacer(1, 2), P(f"{r['prob']:.1%}", 28, True, NAVY, leading=32)],
                      [badge,
                       Spacer(1, 6), P("RECOMMENDATION", 7.5, True, SLATE), Spacer(1, 2), P(r["verdict"], 11, True)]]],
                    colWidths=[W * 0.38, W * 0.62])
    summary.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 4, col),
                                 ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, -1), 9),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [summary, Spacer(1, 3 * mm)]

    d = Drawing(W, 17 * mm)
    x0, bw = 0, W
    for frac0, frac1, c in ((0, LOW_CUT, RISK["low"]), (LOW_CUT, THRESHOLD, colors.HexColor("#d9a43b")), (THRESHOLD, 1, RISK["high"])):
        d.add(Rect(x0 + bw * frac0, 9 * mm, bw * (frac1 - frac0), 3 * mm, fillColor=c, strokeColor=None))
    px = bw * min(r["prob"], 1)
    d.add(Rect(px - 1.2, 7.5 * mm, 2.4, 6.2 * mm, fillColor=NAVY, strokeColor=colors.white, strokeWidth=0.8))
    for frac, lab, anchor in ((0, "0%", "start"), (LOW_CUT, f"{LOW_CUT:.0%}", "middle"), (THRESHOLD, f"{THRESHOLD:.0%}", "middle"), (1, "100%", "end")):
        d.add(String(bw * frac, 3.8 * mm, lab, fontName="Helvetica", fontSize=7, fillColor=SLATE, textAnchor=anchor))
    d.add(String(0, 0, f"Low risk below {LOW_CUT:.0%}   |   Medium {LOW_CUT:.0%} to {THRESHOLD:.0%}   |   High at or above {THRESHOLD:.0%}",
                 fontName="Helvetica", fontSize=7, fillColor=SLATE))
    story += [d, Spacer(1, 3 * mm)]

    story += [section("Applicant details", [("Age", f"{i['age']} years"), ("Years employed", f"{i['emp']:g}"),
                                            ("Annual income", f"{i['inc']:,.0f}"), ("Home ownership", i["home"].title())]), Spacer(1, 2 * mm),
              section("Loan details", [("Loan amount", f"{i['amt']:,.0f}"), ("Term", f"{i['term']} months"),
                                       ("Interest rate", f"{i['rate']:.2f}%"), ("Purpose", i["purpose"].replace("_", " ").title())]), Spacer(1, 2 * mm),
              section("Credit history", [("Credit score", f"{i['score']}"), ("Debt-to-income ratio", f"{i['dti']:.2f}"),
                                         ("Open accounts", f"{i['open']}"), ("Past delinquencies", f"{i['delq']}")]), Spacer(1, 2 * mm),
              section("Key ratios", [("Loan-to-income", f"{r['lti']:.0%}"), ("Estimated monthly payment", f"{r['pay']:,.0f}"),
                                     ("Payment / monthly income", f"{r['pti']:.1%}"),
                                     ("Model classification (50% cut-off)", "Predicted to default" if str(r["label"]) in ("1", "True", "true") else "Predicted not to default")]),
              Spacer(1, 5 * mm)]

    sign = Table([[P("Prepared by", 8, True, SLATE), P("Reviewed / approved by", 8, True, SLATE), P("Date", 8, True, SLATE)],
                  [P(xml_escape(i["officer"]) if i["officer"] else "&nbsp;", 10, True), "", ""]],
                 colWidths=[W * 0.38, W * 0.38, W * 0.24], rowHeights=[None, 11 * mm])
    sign.setStyle(TableStyle([("LINEBELOW", (0, 1), (0, 1), 0.7, SLATE), ("LINEBELOW", (1, 1), (1, 1), 0.7, SLATE),
                              ("LINEBELOW", (2, 1), (2, 1), 0.7, SLATE), ("VALIGN", (0, 1), (-1, 1), "BOTTOM"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 14)]))
    story += [sign, Spacer(1, 6 * mm),
              P("This score is a statistical estimate produced by a machine-learning model (prototype trained on synthetic data). It is intended to support, "
                "not replace, credit officer judgement and must be considered together with the applicant's full file "
                "and the institution's credit policy.", 7.5, False, SLATE, leading=10)]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LIGHT); canvas.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
        canvas.setFont("Helvetica", 7); canvas.setFillColor(SLATE)
        canvas.drawString(18 * mm, 10 * mm, f"Mali Nkwali Finance  |  Confidential - internal credit decision support  |  {r['ref']}")
        canvas.drawRightString(192 * mm, 10 * mm, f"Page {doc.page}")
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawString(18 * mm, 6.5 * mm, "Model and application developed by Nakaala Mundunda, Data Scientist")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=12 * mm, bottomMargin=18 * mm,
                      title=f"Mali Nkwali Finance - Credit Risk Assessment {r['ref']}", author="Mali Nkwali Finance").build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


# ----------------------------------------------------------------------------- page + styling
st.set_page_config(page_title="Mali Nkwali Finance | Credit Risk Assessment", page_icon="🏦", layout="wide", initial_sidebar_state="collapsed")
st.markdown(r"""
<style>
#MainMenu, footer {visibility: hidden;}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {display: none;}
.block-container {padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1200px;}
html, body, .stMarkdown, [data-testid="stWidgetLabel"] p, input, textarea {font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;}

.topbar {background: #0f2a47; color: #fff; border-radius: 6px; padding: 1.25rem 1.6rem; margin-bottom: 1.4rem;
         display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #2f6db5;}
.brand {display: flex; align-items: center; gap: .95rem;}
.mark {width: 2.7rem; height: 2.7rem; border-radius: 6px; background: #fff; color: #0f2a47; font-weight: 800;
       font-size: 1.05rem; letter-spacing: .02em; display: flex; align-items: center; justify-content: center;}
.topbar .title {font-size: 1.35rem; font-weight: 600; letter-spacing: .01em; line-height: 1.2;}
.topbar .sub {font-size: .85rem; color: #b9c8db; margin-top: .2rem;}
.topbar .tag {font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; color: #b9c8db;
              border: 1px solid #3d587a; border-radius: 3px; padding: .25rem .55rem;}

.sec {display: flex; align-items: center; gap: .6rem; font-size: .78rem; font-weight: 700; letter-spacing: .1em;
      text-transform: uppercase; color: #0f2a47; margin: 0 0 .5rem 0;}
.sec .num {background: #0f2a47; color: #fff; border-radius: 3px; width: 1.35rem; height: 1.35rem;
           display: inline-flex; align-items: center; justify-content: center; font-size: .72rem; letter-spacing: 0;}

[data-testid="stForm"] {border: 0; padding: 0;}
[data-testid="stWidgetLabel"] p {font-size: .82rem; font-weight: 600; color: #475569;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 6px;}
[data-testid="stFormSubmitButton"] button {background: #0f2a47; border: 1px solid #0f2a47; color: #fff; border-radius: 4px;
        font-weight: 600; letter-spacing: .04em; padding: .65rem 1rem;}
[data-testid="stFormSubmitButton"] button:hover {background: #1b4170; border-color: #1b4170; color: #fff;}
[data-testid="stDownloadButton"] button {background: #fff; border: 1.5px solid #0f2a47; color: #0f2a47; border-radius: 4px;
        font-weight: 600; letter-spacing: .03em; padding: .6rem 1rem;}
[data-testid="stDownloadButton"] button:hover {background: #0f2a47; color: #fff; border-color: #0f2a47;}

div[data-testid="stColumn"]:has(.sticky-anchor) {position: sticky; top: 4rem; align-self: flex-start;}

.panel {border: 1px solid rgba(128,128,128,.35); border-left: 5px solid; border-radius: 6px;
        padding: 1.2rem 1.4rem 1rem 1.4rem; background: rgba(128,128,128,.05);}
.panel.low {border-left-color: #1b7f5c;} .panel.med {border-left-color: #b7791f;} .panel.high {border-left-color: #b42318;}
.panel.idle {border-left-color: #94a3b8;}
.panel-head {display: flex; justify-content: space-between; align-items: center; margin-bottom: .5rem;}
.panel-title {font-size: .78rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; opacity: .8;}
.who {font-size: .78rem; opacity: .65; margin-bottom: .9rem; line-height: 1.4;}
.badge {font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: #fff; padding: .28rem .7rem; border-radius: 3px;}
.badge.low {background: #1b7f5c;} .badge.med {background: #b7791f;} .badge.high {background: #b42318;}
.lbl {font-size: .72rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; opacity: .6; margin-bottom: .15rem;}
.big {font-size: 3rem; font-weight: 700; line-height: 1.05; font-variant-numeric: tabular-nums;}
.rec {font-size: 1.05rem; font-weight: 600; line-height: 1.35; margin-bottom: .2rem;}
.scale {margin-top: 1.2rem;}
.track {position: relative; display: flex; height: 10px;}
.seg.low {background: #1b7f5c;} .seg.med {background: #d9a43b;} .seg.high {background: #b42318;}
.seg:first-child {border-radius: 2px 0 0 2px;} .seg:last-of-type {border-radius: 0 2px 2px 0;}
.marker {position: absolute; top: -6px; width: 4px; height: 22px; background: #0f2a47; border: 2px solid #fff;
         border-radius: 2px; transform: translateX(-50%); box-shadow: 0 0 0 1px rgba(0,0,0,.35);}
.ticks {position: relative; height: 1.3rem; margin-top: .55rem; font-size: .72rem; opacity: .7; font-variant-numeric: tabular-nums;}
.ticks span {position: absolute; transform: translateX(-50%); white-space: nowrap;}
.ticks span.l {transform: none;} .ticks span.r {transform: translateX(-100%);}
.legend {display: flex; gap: 1.1rem; font-size: .74rem; opacity: .75; margin-top: .2rem; flex-wrap: wrap;}
.legend i {display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .35rem; vertical-align: -1px;}
.note {font-size: .78rem; opacity: .7; margin-top: .8rem; padding-top: .7rem; border-top: 1px solid rgba(128,128,128,.25);}
.idle p {font-size: .92rem; line-height: 1.55; opacity: .8; margin: .3rem 0 .9rem 0;}

.kpis {display: grid; grid-template-columns: repeat(3, 1fr); gap: .7rem; margin: .8rem 0 .8rem 0;}
.kpi {border: 1px solid rgba(128,128,128,.3); border-radius: 6px; padding: .7rem .85rem;}
.kpi .lbl {font-size: .64rem;}
.kpi .v {font-size: 1.25rem; font-weight: 600; font-variant-numeric: tabular-nums;}
.credit {display: flex; justify-content: center; align-items: center; gap: .75rem; flex-wrap: wrap; margin-top: 2.2rem;
          padding-top: 1.1rem; border-top: 1px solid rgba(128,128,128,.3); font-size: .9rem;}
.credit .role {font-size: .66rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: #fff;
               background: #0f2a47; border-radius: 3px; padding: .25rem .6rem;}
.foot {text-align: center; opacity: .55; font-size: .74rem; margin-top: .8rem; line-height: 1.5;}
</style>
<div class="topbar">
  <div class="brand"><div class="mark">MN</div>
    <div><div class="title">Mali Nkwali Finance</div>
    <div class="sub">Credit Risk Assessment &nbsp;|&nbsp; Loan default scoring for credit officers</div></div></div>
  <div class="tag">Decision support</div>
</div>
""", unsafe_allow_html=True)

left, right = st.columns([1.2, 1], gap="large")

# ----------------------------------------------------------------------------- form (left)
with left:
    st.selectbox("Applicant source", [MANUAL] + [s["name"] for s in SAMPLES], key="sample", on_change=load_client,
                 help="Load one of 10 example clients into the form, or enter a new applicant manually. Any value can still be edited.")
    with st.form("applicant", border=False):
        with st.container(border=True):
            st.markdown('<div class="sec"><span class="num">1</span>Applicant details</div>', unsafe_allow_html=True)
            n1, n2 = st.columns(2)
            name = n1.text_input("Applicant name or reference", key="f_name", max_chars=60, placeholder="e.g. APP-00123")
            officer = n2.text_input("Prepared by", key="f_officer", max_chars=60, placeholder="Credit officer name")
            c1, c2 = st.columns(2)
            age = c1.number_input("Age (years)", min_value=18, max_value=80, step=1, key="f_age", help="Whole number, 18 to 80")
            employment_years = c2.number_input("Years employed", min_value=0.0, max_value=40.0, step=0.5, key="f_emp", help="Decimal, 0 to 40")
            annual_income = c1.number_input("Annual income", min_value=12000.0, max_value=400000.0, step=1000.0, key="f_inc", help="Decimal, 12,000 to 400,000")
            home_ownership = c2.selectbox("Home ownership", HOME, key="f_home", format_func=str.title)

        with st.container(border=True):
            st.markdown('<div class="sec"><span class="num">2</span>Loan details</div>', unsafe_allow_html=True)
            c3, c4 = st.columns(2)
            loan_amount = c3.number_input("Loan amount", min_value=1000.0, max_value=100000.0, step=500.0, key="f_amt", help="Decimal, 1,000 to 100,000")
            loan_term_months = c4.selectbox("Term (months)", TERMS, key="f_term")
            interest_rate = c3.number_input("Interest rate (%)", min_value=3.0, max_value=30.0, step=0.1, key="f_rate", help="Decimal, 3 to 30")
            loan_purpose = c4.selectbox("Purpose", PURPOSES, key="f_purpose", format_func=lambda x: x.replace("_", " ").title())

        with st.container(border=True):
            st.markdown('<div class="sec"><span class="num">3</span>Credit history</div>', unsafe_allow_html=True)
            c5, c6 = st.columns(2)
            credit_score = c5.number_input("Credit score", min_value=300, max_value=850, step=1, key="f_score", help="Whole number, 300 to 850")
            debt_to_income = c6.number_input("Debt-to-income ratio", min_value=0.0, max_value=0.9, step=0.01, key="f_dti", help="Decimal, 0.00 to 0.90 (0.28 = 28%)")
            num_open_accounts = c5.number_input("Open accounts", min_value=0, max_value=30, step=1, key="f_open", help="Whole number, 0 to 30")
            num_delinquencies = c6.number_input("Past delinquencies", min_value=0, max_value=15, step=1, key="f_delq", help="Whole number, 0 to 15")

        submitted = st.form_submit_button("RUN ASSESSMENT", type="primary", use_container_width=True)


def build_payload():
    payload = {
        "age": int(age), "annual_income": float(annual_income), "employment_years": float(employment_years),
        "credit_score": float(credit_score), "loan_amount": float(loan_amount), "loan_term_months": int(loan_term_months),
        "interest_rate": float(interest_rate), "debt_to_income": float(debt_to_income),
        "num_open_accounts": int(num_open_accounts), "num_delinquencies": int(num_delinquencies),
        "home_ownership_OWN": int(home_ownership == "OWN"), "home_ownership_RENT": int(home_ownership == "RENT"),
        "loan_purpose_debt_consolidatio": 0,   # spelled exactly as in the notebook payload that worked
    }
    for p in PURPOSES[1:]:  # "business" is the dropped baseline
        payload[f"loan_purpose_{p}"] = int(loan_purpose == p)
    return payload


def _norm(k):
    return "".join(ch if ch.isalnum() else "_" for ch in str(k).lower()).strip("_")


def extract_result(body):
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


# ----------------------------------------------------------------------------- run assessment
api_error = None
if submitted:
    payload = build_payload()
    try:
        with st.spinner("Contacting scoring service (first request can take a few seconds)..."):
            resp = requests.post(f"{API_URL}/predict", json=payload, timeout=30)
            resp.raise_for_status()
            body = resp.json()
        prob, label = extract_result(body)
        now = datetime.now(timezone.utc)
        inp = dict(name=name.strip(), officer=officer.strip(), age=int(age), emp=float(employment_years), inc=float(annual_income),
                   home=home_ownership, amt=float(loan_amount), term=int(loan_term_months), rate=float(interest_rate),
                   purpose=loan_purpose, score=int(credit_score), dti=float(debt_to_income), open=int(num_open_accounts),
                   delq=int(num_delinquencies))
        if prob is None:
            st.session_state["result"] = {"unrecognised": body}
        else:
            if prob >= THRESHOLD:
                cls, tag, verdict = "high", "High risk", "Decline, or refer for manual review"
            elif prob >= LOW_CUT:
                cls, tag, verdict = "med", "Medium risk", "Approve with caution; below decline threshold"
            else:
                cls, tag, verdict = "low", "Low risk", "Approve"
            pay = monthly_payment(inp["amt"], inp["rate"], inp["term"])
            res = dict(prob=prob, label=label, cls=cls, tag=tag, verdict=verdict, inp=inp, payload=payload, body=body,
                       ref="MNF-" + now.strftime("%Y%m%d-%H%M%S"), stamp=now.strftime("%d %b %Y, %H:%M UTC"),
                       lti=inp["amt"] / inp["inc"], pay=pay, pti=pay / (inp["inc"] / 12),
                       actual=next((s["actual"] for s in SAMPLES if s["name"] == st.session_state.get("sample")), None),
                       sample=st.session_state.get("sample"), pdf=None)
            try:
                res["pdf"] = build_pdf(res)
            except Exception as e:  # keep the assessment even if the report can't be built
                res["pdf_error"] = str(e)
            st.session_state["result"] = res
    except requests.exceptions.RequestException as e:
        api_error = str(e)

# ----------------------------------------------------------------------------- result (right)
with right:
    st.markdown('<div class="sticky-anchor"></div>', unsafe_allow_html=True)
    res = st.session_state.get("result")
    if api_error:
        st.error(f"Could not get a prediction: {api_error}")
    elif res is None:
        st.markdown(f"""
<div class="panel idle">
  <div class="panel-head"><span class="panel-title">Assessment summary</span></div>
  <p>Complete the applicant, loan and credit details, then select <b>Run assessment</b>. The default-risk
  rating, recommendation and a printable report will appear here.</p>
  <div class="lbl">How risk is rated</div>
  <div class="legend" style="flex-direction:column; gap:.35rem; margin-top:.4rem;">
    <span><i style="background:#1b7f5c"></i>Low: below {LOW_CUT:.0%} default probability</span>
    <span><i style="background:#d9a43b"></i>Medium: {LOW_CUT:.0%} to {THRESHOLD:.0%}</span>
    <span><i style="background:#b42318"></i>High: {THRESHOLD:.0%} or above, decline or refer for review</span>
  </div>
</div>""", unsafe_allow_html=True)
    elif "unrecognised" in res:
        st.warning("A response was returned, but no probability field was recognised.")
        st.json(res["unrecognised"])
    else:
        r = res
        pin = min(r["prob"], 1.0) * 100
        w1, w2, w3 = LOW_CUT * 100, (THRESHOLD - LOW_CUT) * 100, 100 - THRESHOLD * 100
        lab = ""
        if r["label"] is not None:
            lab = ("Model classification at its 50% cut-off: "
                   + ("<b>predicted to default</b>" if str(r["label"]) in ("1", "True", "true") else "<b>predicted not to default</b>"))
        who = html.escape(r["inp"]["name"]) if r["inp"]["name"] else "No name or reference"
        st.markdown(f"""
<div class="panel {r['cls']}">
  <div class="panel-head"><span class="panel-title">Assessment summary</span><span class="badge {r['cls']}">{r['tag']}</span></div>
  <div class="who">{who} &nbsp;|&nbsp; {r['ref']} &nbsp;|&nbsp; {r['stamp']}</div>
  <div class="lbl">Default probability</div><div class="big">{r['prob']:.1%}</div>
  <div class="lbl" style="margin-top:.9rem">Recommendation</div><div class="rec">{r['verdict']}</div>
  <div class="scale">
    <div class="track">
      <div class="seg low" style="width:{w1}%"></div><div class="seg med" style="width:{w2}%"></div><div class="seg high" style="width:{w3}%"></div>
      <div class="marker" style="left:{pin}%"></div>
    </div>
    <div class="ticks"><span class="l" style="left:0">0%</span><span style="left:{w1}%">{LOW_CUT:.0%}</span>
      <span style="left:{w1+w2}%">{THRESHOLD:.0%}</span><span class="r" style="left:100%">100%</span></div>
    <div class="legend"><span><i style="background:#1b7f5c"></i>Low</span><span><i style="background:#d9a43b"></i>Medium</span><span><i style="background:#b42318"></i>High</span></div>
  </div>
  {f'<div class="note">{lab}</div>' if lab else ''}
</div>
<div class="kpis">
  <div class="kpi"><div class="lbl">Loan-to-income</div><div class="v">{r['lti']:.0%}</div></div>
  <div class="kpi"><div class="lbl">Est. monthly payment</div><div class="v">{r['pay']:,.0f}</div></div>
  <div class="kpi"><div class="lbl">Payment / income</div><div class="v">{r['pti']:.1%}</div></div>
</div>""", unsafe_allow_html=True)

        if r.get("pdf"):
            st.download_button("DOWNLOAD ASSESSMENT REPORT (PDF)", data=r["pdf"], file_name=f"MNF_credit_assessment_{r['ref']}.pdf",
                               mime="application/pdf", use_container_width=True)
        elif r.get("pdf_error"):
            st.caption(f"Report could not be generated: {r['pdf_error']}")

        if r.get("actual") is not None:
            with st.expander("Reveal actual outcome (sample clients only)"):
                st.write(f"**{r['sample']}** " + ("actually defaulted." if r["actual"] else "actually repaid."))
                st.write("Model decision was " + ("correct" if (r["prob"] >= THRESHOLD) == bool(r["actual"]) else "incorrect") + ".")
        with st.expander("Technical details (request / response)"):
            st.json(r["payload"])
            st.json(r["body"])

st.markdown("""
<div class="credit">Designed and developed by <b>Nakaala Mundunda</b><span class="role">Data Scientist</span></div>
<div class="foot">&copy; Mali Nkwali Finance. Scores are model estimates intended to support, not replace, credit officer judgement.<br>
Prototype model trained on synthetic data. Model served on AWS Lambda.</div>""", unsafe_allow_html=True)
