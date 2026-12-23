import html
import io
import json
from pathlib import Path
from urllib.parse import quote

import plotly.graph_objects as go
import streamlit as st
from docx import Document
from fpdf import FPDF

from reader import find_risks

st.set_page_config(page_title="Config Gremlin", page_icon="👾", layout="wide")
SAMPLES = Path(__file__).resolve().parent.parent / "samples"
RUNS = {"Busy day": "busy", "Gremlin attack": None, "Made public": "public", "Encryption off": "encrypt",
        "Open access": "access", "Public fixed": "fix"}
CHECKS = {"Public storage": ("#9a86b5", 40), "Broad access": ("#d9839c", 35),
          "No encryption": ("#8f9bbd", 25)}


def kind(p):
    return "Public storage" if p == "is public" else "No encryption" if p == "is not encrypted" else "Broad access"


def parse(text):
    return {r["name"]: r for r in json.loads(text)["resources"]}


def score(risks):
    return min(100, sum(CHECKS[kind(p)][1] for _, p in risks))


def counts(risks):
    return [sum(kind(p) == c for _, p in risks) for c in CHECKS]


def busy():
    def bucket(name, public=False, encrypted=True, who="admin"):
        return {"name": name, "public": public, "encrypted": encrypted,
                "access": [{"principal": who, "action": "read"}]}
    before = [bucket("student-files"), bucket("exam-results", encrypted=False), bucket("lab-photos", public=True)]
    after = [bucket("student-files", public=True), bucket("exam-results", encrypted=False, who="*"),
             bucket("lab-photos")]
    return tuple(json.dumps({"resources": r}, indent=2) for r in (before, after))


def demo(pair):
    if pair == "busy":
        return busy()
    if pair:
        return tuple((SAMPLES / f"{pair}-{s}.json").read_text(encoding="utf-8-sig") for s in ("before", "after"))
    safe = {"name": "student-files", "public": False, "encrypted": True,
            "access": [{"principal": "admin", "action": "read"}]}
    bad = dict(safe, public=True, encrypted=False, access=[{"principal": "*", "action": "read"}])
    return tuple(json.dumps({"resources": [r]}, indent=2) for r in (safe, bad))


def card(title, value, note="", alert=False):
    st.markdown(f'<div class="card{" hot" if alert else ""}"><small>{title}</small>'
                f'<div class="num">{value}</div>{note}</div>', unsafe_allow_html=True)


def chart(fig, height=340):
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_color="#263041",
                      margin=dict(l=30, r=20, t=40, b=30))
    fig.update_layout(dragmode=False)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    st.plotly_chart(fig, theme=None, config={"scrollZoom": False, "displayModeBar": False})


def gauge(title, value, color):
    st.markdown(f'<div class="card" style="text-align:center"><b>{title}</b>'
                f'<div style="width:170px;height:170px;margin:14px auto;border-radius:50%;display:grid;place-items:center;'
                f'background:conic-gradient({color} {value}%,#ffffff99 0);box-shadow:0 0 24px {color}55">'
                f'<div style="width:136px;height:136px;border-radius:50%;background:#ffffff;display:grid;place-items:center">'
                f'<span class="num">{value}<small> /100</small></span></div></div></div>', unsafe_allow_html=True)


def make_pdf(lines):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in lines:
        pdf.multi_cell(0, 8, line.encode("latin-1", "replace").decode("latin-1") or " ",
                       new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def make_word(lines):
    doc = Document()
    doc.add_heading(lines[0], 0)
    for line in lines[1:]:
        doc.add_paragraph(line)
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


st.sidebar.title("👾 Config Gremlin")
st.sidebar.caption("Spot the risk before you ship")
page = st.sidebar.radio("Pages", ["Overview", "Results", "Compare", "Monitoring", "3D view",
                                  "History", "Fix lab", "Settings"])
run = st.sidebar.selectbox("Scenario", list(RUNS) + ["Upload files"])
motion = st.sidebar.toggle("Motion effects", True)

st.markdown("""<style>
.stApp {background:linear-gradient(#ffffff,#ffffff) fixed; color:#263041;}
header[data-testid="stHeader"] {background:transparent;}
section[data-testid="stSidebar"] {background:#ffffff70; backdrop-filter:blur(20px); border-right:1px solid #fff;}
.card {background:linear-gradient(135deg,#ffffffb0,#ffffff45); border:1px solid #fff; border-radius:18px;
  backdrop-filter:blur(16px); padding:14px 18px; margin-bottom:14px; box-shadow:0 10px 30px #64748b33;}
.hot {border-color:#e2558f; box-shadow:0 0 24px #e2558f66;}
.num {font-size:1.9rem; font-weight:700;}
.orb {width:130px; height:130px; margin:10px auto 0; border-radius:50%;
  background:radial-gradient(circle at 35% 30%,#fff,#d9b8d2 35%,#7f7398 75%,#6e5f8c);
  box-shadow:0 0 50px #ffffff;}
.ring {width:300px; max-width:90%; height:60px; margin:-20px auto 14px; border-radius:50%;
  border:3px double #8f9bbd; box-shadow:0 0 20px #ffffff99, inset 0 0 20px #fff;}
</style>""", unsafe_allow_html=True)
if motion:
    st.markdown("""<style>@keyframes float {50% {transform:translateY(-12px);}}
    @keyframes glow {50% {box-shadow:0 0 36px #e2558faa;}}
    .orb {animation:float 3s ease-in-out infinite;} .hot, .ring {animation:glow 2s infinite;}</style>""",
                unsafe_allow_html=True)

st.markdown("""<style>
section[data-testid="stSidebar"] h1 {font-size:1.9rem;}
section[data-testid="stSidebar"] [role="radiogroup"] label {width:100%; padding:9px 14px; margin-bottom:6px;
  border-radius:14px; border:1px solid #ffffffaa; background:#ffffff40;}
section[data-testid="stSidebar"] [role="radiogroup"] label p {font-size:1.25rem; font-weight:600;}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#ffffffd0;
  box-shadow:0 0 18px #9a86b588;}
h1 {font-size:2.8rem !important;}
[data-testid="stPlotlyChart"], [data-testid="stTable"], [data-testid="stJson"], textarea,
div[data-baseweb="select"] > div, [data-testid="stFileUploader"] section {
  background:#ffffff55 !important; border:1px solid #d5dbe3 !important; border-radius:18px !important;
  backdrop-filter:blur(16px); box-shadow:0 10px 30px #64748b2b;}
[data-testid="stPlotlyChart"], [data-testid="stTable"], [data-testid="stJson"] {padding:8px; overflow:hidden;}
.stButton button, .stDownloadButton button {background:#ffffff70; border:1px solid #fff; border-radius:14px;}
</style>""", unsafe_allow_html=True)
if motion:
    st.markdown("""<style>
.stApp::before, .stApp::after {content:""; position:fixed; width:420px; height:420px; border-radius:50%;
  filter:blur(70px); pointer-events:none; opacity:.45; animation:drift 16s ease-in-out infinite alternate;}
.stApp::before {background:#ffffff; top:-80px; left:20%;}
.stApp::after {background:#ffffff; bottom:-100px; right:5%; animation-delay:-8s;}
@keyframes drift {to {transform:translate(160px,110px) scale(1.25);}}
@keyframes rise {from {opacity:0; transform:translateY(16px);}}
.card, [data-testid="stPlotlyChart"] {animation:rise .6s ease-out backwards;}
.card, [data-testid="stPlotlyChart"], [data-testid="stTable"], .stButton button,
section[data-testid="stSidebar"] [role="radiogroup"] label {transition:translate .25s, box-shadow .25s, scale .25s;}
.card:hover {translate:0 -7px; scale:1.02; box-shadow:0 18px 40px #9a86b566;}
[data-testid="stPlotlyChart"]:hover, [data-testid="stTable"]:hover {translate:0 -4px; box-shadow:0 18px 40px #9a86b555;}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover {translate:8px 0;}
.stButton button:hover, .stDownloadButton button:hover {translate:0 -3px; box-shadow:0 10px 22px #9a86b566;}
.card {position:relative; overflow:hidden;}
.card::after {content:""; position:absolute; top:0; left:-70%; width:45%; height:100%;
  background:linear-gradient(100deg,transparent,#ffffffaa,transparent); transition:left .7s; pointer-events:none;}
.card:hover::after {left:130%;}
@media (prefers-reduced-motion:reduce) {* {animation:none !important; transition:none !important;}}
</style>""", unsafe_allow_html=True)

st.markdown("""<style>
.stApp {background:linear-gradient(#ffffff,#ffffff) fixed !important; color:#263041 !important;}
.stApp::before, .stApp::after {display:none !important;}
section[data-testid="stSidebar"] {background:#ffffff33 !important; backdrop-filter:blur(28px) saturate(160%); border-right:1px solid #ffffffcc !important;}
section[data-testid="stSidebar"] h1 {font-size:1.6rem !important;}
section[data-testid="stSidebar"] [role="radiogroup"] label {background:#ffffff26 !important; border-color:#ffffff99 !important; padding:7px 12px !important;}
section[data-testid="stSidebar"] [role="radiogroup"] label p {font-size:1.06rem !important;}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#ffffff99 !important; box-shadow:0 0 18px #9a86b588 !important;}
.card, [data-testid="stPlotlyChart"], [data-testid="stTable"], [data-testid="stJson"], textarea,
div[data-baseweb="select"] > div, [data-testid="stFileUploader"] section, .stButton button, .stDownloadButton button {
  background:linear-gradient(135deg,#ffffff59,#ffffff1f) !important; border:1px solid #c9d8e6 !important;
  backdrop-filter:blur(22px) saturate(170%); box-shadow:inset 0 1px 0 #ffffff, 0 10px 30px #64748b26 !important; color:#263041 !important;}
.card.hot {border-color:#ff6bc4 !important; box-shadow:0 0 24px #ff6bc466 !important;}
.card:hover, [data-testid="stPlotlyChart"]:hover {box-shadow:0 0 30px #7aa8ff77 !important;}
.trails {position:fixed; inset:0; pointer-events:none; overflow:hidden; opacity:.5; z-index:0;}
.trails i {position:absolute; left:8%; top:58%; width:84%; height:130px; border-radius:50%;
  border:1.5px solid #9a86b5; box-shadow:0 0 18px #9a86b599; transform:rotate(-5deg);}
.trails i:nth-child(2) {top:62%; left:14%; width:70%; height:90px; border-color:#5f9bff; box-shadow:0 0 16px #5f9bff99; transform:rotate(4deg);}
.trails b {position:absolute; top:66%; left:0; width:35%; height:3px; border-radius:50%;
  background:linear-gradient(90deg,transparent,#8f9bbd,#9a86b5,#d9839c,transparent); box-shadow:0 0 22px #c78bff;}
</style><div class="trails"><i></i><i></i><b></b></div>""", unsafe_allow_html=True)
if motion:
    st.markdown("""<style>
.trails i {animation:sway 12s ease-in-out infinite alternate;}
.trails i:nth-child(2) {animation-duration:16s; animation-direction:alternate-reverse;}
.trails b {animation:sweep 9s ease-in-out infinite;}
@keyframes sway {to {rotate:6deg; translate:3% -28px;}}
@keyframes sweep {0% {translate:-100% 40px; opacity:0;} 25%,75% {opacity:1;} 100% {translate:300% -90px; opacity:0;}}
@media (prefers-reduced-motion:reduce) {.trails i, .trails b {animation:none !important;}}
</style>""", unsafe_allow_html=True)

def svg(body, w, h):
    head = f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
    return f'url("data:image/svg+xml,{quote(head + body + "</svg>")}")'


nodes = [(90, 620), (300, 480), (520, 680), (760, 560), (1010, 700), (1310, 520),
         (1180, 210), (880, 120), (560, 190), (240, 110)]
net = ""
for i, ((x1, y1), (x2, y2)) in enumerate(zip(nodes, nodes[1:] + nodes[:1])):
    path = f"M{x1} {y1} Q{(x1 + x2) / 2} {(y1 + y2) / 2 - 90} {x2} {y2}"
    net += (f"<path d='{path}' fill='none' stroke='#9a86b5' stroke-width='1.2' opacity='.55'/>"
            f"<circle cx='{x1}' cy='{y1}' r='6' fill='#ffffff' stroke='#9a86b5' stroke-width='2'/>")
    if motion:
        net += (f"<circle r='5' fill='#e8806f'><animateMotion path='{path}' dur='{4 + i % 4}s' "
                f"begin='{i * .5}s' repeatCount='indefinite'/></circle>")


def cube(x, y, z):
    return (f"<g transform='translate({x},{y}) scale({z})' stroke='#8f7fb0' stroke-width='1.5' fill='#ffffff'>"
            "<path fill-opacity='.8' d='M30 0L60 16L30 32L0 16z'/><path fill-opacity='.45' d='M0 16L30 32V66L0 50z'/>"
            "<path fill-opacity='.25' d='M60 16L30 32V66L60 50z'/></g>")


mesh = svg(net, 1400, 800)
blocks = svg(cube(50, 60, .9) + cube(330, 230, .55) + cube(190, 390, .4), 480, 520)
st.markdown(f"""<style>
.trails {{display:none !important;}}
.stApp::before, .stApp::after {{content:"" !important; display:block !important; position:fixed !important;
  top:0 !important; left:0 !important; right:0 !important; bottom:0 !important; width:auto !important; height:auto !important;
  border-radius:0 !important; filter:none !important; pointer-events:none; z-index:0;}}
.stApp::before {{background:{mesh} center / cover no-repeat !important; opacity:.5 !important; animation:none !important;}}
.stApp::after {{background:{blocks} repeat !important; opacity:.32 !important;
  animation:{"rise-blocks 30s linear infinite" if motion else "none"} !important;}}
@keyframes rise-blocks {{to {{background-position:0 -520px;}}}}
@media (prefers-reduced-motion:reduce) {{.stApp::before, .stApp::after {{animation:none !important;}}}}
</style>""", unsafe_allow_html=True)

st.markdown("""<style>
.stApp, section[data-testid="stSidebar"] {background:#ffffff !important;}
section[data-testid="stSidebar"] {border-right:1px solid #d5dbe3 !important;}
.card, section[data-testid="stSidebar"] [role="radiogroup"] label {border:1px solid #d5dbe3 !important;}
.card.hot {border-color:#e2558f !important;}
</style>""", unsafe_allow_html=True)

st.markdown("""<style>
.stApp {background:radial-gradient(ellipse at 55% 35%,#f6f3f8 0%,#dcd9e2 40%,#bbb9c6 100%) fixed !important;}
section[data-testid="stSidebar"] {background:#ffffff2e !important; backdrop-filter:blur(14px) saturate(140%);
  border-right:1px solid #ffffffaa !important;}
.card, section[data-testid="stSidebar"] [role="radiogroup"] label, [data-testid="stPlotlyChart"],
[data-testid="stTable"], [data-testid="stJson"], textarea, div[data-baseweb="select"] > div,
[data-testid="stFileUploader"] section, .stButton button, .stDownloadButton button {
  background:linear-gradient(135deg,#ffffff40,#ffffff14) !important; border:1px solid #ffffffb3 !important;
  backdrop-filter:blur(10px) saturate(140%); box-shadow:inset 0 0 18px #ffffff80, 0 10px 28px #5e587a26 !important;}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#ffffff80 !important;
  box-shadow:0 0 18px #c79bc899 !important;}
.card.hot {border-color:#e8806f !important; box-shadow:0 0 22px #e8806f66 !important;}
</style>""", unsafe_allow_html=True)

if run == "Upload files":
    b = st.sidebar.file_uploader("Before (JSON)", type="json")
    a = st.sidebar.file_uploader("After (JSON)", type="json")
    if not (b and a):
        st.info("Upload both files in the sidebar.")
        st.stop()
    before_text, after_text = (f.getvalue().decode("utf-8-sig", errors="replace") for f in (b, a))
else:
    before_text, after_text = demo(RUNS[run])

try:
    before, after = parse(before_text), parse(after_text)
    old, new = find_risks(before), find_risks(after)
except (ValueError, KeyError, TypeError, AttributeError):
    st.error("Could not read the config. Check that it uses the sample format.")
    st.stop()

added, same, fixed = new.keys() - old.keys(), old.keys() & new.keys(), old.keys() - new.keys()
all_runs = {n: [find_risks(parse(t)) for t in demo(p)] for n, p in RUNS.items()}
names = list(all_runs)

st.title(page)
if added:
    card("Alert", f"🚨 {len(added)} new risk(s)", "Review before applying this change.", True)
    if st.session_state.get("seen") != run:
        st.toast(f"{len(added)} new risk(s) found", icon="🚨")
st.session_state["seen"] = run

if page == "Overview":
    st.markdown('<div class="orb"></div><div class="ring"></div>', unsafe_allow_html=True)
    for col, args in zip(st.columns(4), (("Scenario", run), ("Resources", len(after)),
                                         ("New risks", len(added)), ("Fixed", len(fixed)))):
        with col:
            card(*args)
    left, right = st.columns(2)
    with left:
        gauge("Config health", 100 - score(new), "#9a86b5")
    with right:
        gauge("Threat score", score(new), "#d9839c")
    for col, check, n in zip(st.columns(3), CHECKS, counts(new)):
        with col:
            card(check, "ALERT" if n else "CLEAR", f"{n} found", bool(n))

elif page == "Results":
    fig = go.Figure([go.Bar(name=label, x=names, y=[score(all_runs[n][i]) for n in names])
                     for i, label in enumerate(("Before", "After"))])
    fig.update_layout(title="Threat score by demo scenario", colorway=["#c3bdd6", "#9a86b5"])
    chart(fig, 380)
    st.table([{"Scenario": n, "Before": score(o), "After": score(a)} for n, (o, a) in all_runs.items()])
    report = ["Config Gremlin report", f"Scenario: {run}", f"Score: {score(old)} -> {score(new)}"]
    for label, keys in (("NEW", added), ("ALREADY THERE", same), ("FIXED", fixed)):
        for key in sorted(keys):
            report.append(f"[{label}] {key[0]} {key[1]}")
            if key in new:
                report += [f"Why: {new[key][0]}", f"Fix: {new[key][1]}"]
    st.subheader("Save final report")
    fmt = st.selectbox("Format", ["PDF", "Word"])
    data = make_pdf(report) if fmt == "PDF" else make_word(report)
    ext = "pdf" if fmt == "PDF" else "docx"
    if st.download_button(f"Download {fmt} report", data, f"gremlin-report.{ext}"):
        st.balloons()

elif page == "Compare":
    for col, title, data in zip(st.columns(2), ("Before", "After"), (before, after)):
        col.subheader(title)
        col.json(data)
    for label, keys in (("NEW", added), ("ALREADY THERE", same), ("FIXED", fixed)):
        for name, problem in sorted(keys):
            why, fix = new.get((name, problem), ("This problem is gone.", ""))
            card(label, html.escape(f"{name} {problem}"), html.escape(f"{why} {fix}"), label == "NEW")

elif page == "Monitoring":
    fig = go.Figure([go.Scatter(name=label, x=names, fill="tozeroy",
                                y=[score(all_runs[n][i]) for n in names])
                     for i, label in enumerate(("Before", "After"))])
    fig.add_hline(y=40, line_dash="dash", line_color="#d6336c", annotation_text="alert limit")
    chart(fig, 380)
    st.caption("Each point is a separate demo scenario, not a timeline of real events.")
    st.table([{"Alert scenario": n, "Score": score(a)} for n, (o, a) in all_runs.items() if score(a) >= 40])

elif page == "3D view":
    ribbons = go.Figure()
    for i, (check, (color, weight)) in enumerate(CHECKS.items()):
        ribbons.add_trace(go.Scatter3d(x=names, y=[check] * len(names), name=check,
                                       z=[counts(all_runs[n][1])[i] * weight for n in names],
                                       mode="lines+markers", line=dict(color=color, width=9)))
    ribbons.update_layout(title="Risk ribbons: drag to rotate")
    chart(ribbons, 560)
    surface = go.Figure(go.Surface(x=list(CHECKS), y=names, colorscale="Purples",
                                   z=[[n * w for n, (_, w) in zip(counts(all_runs[s][1]), CHECKS.values())]
                                      for s in names]))
    surface.update_layout(title="Risk surface")
    chart(surface, 560)

elif page == "History":
    log = st.session_state.setdefault("log", [])
    if st.button("Record this scan"):
        log.insert(0, (run, len(added), len(fixed), score(new)))
    if not log:
        st.info("Pick a scenario and record it to build a timeline.")
    for i, (name, n, f, s) in enumerate(log):
        card(f"Scan {len(log) - i}", html.escape(name), f"{n} new, {f} fixed, score {s}", n > 0)

elif page == "Fix lab":
    text = st.text_area("Edit the config, then press Ctrl+Enter", after_text, height=300, key=f"e-{run}")
    try:
        safe = parse(text)
        current = find_risks(safe)
        flags = [st.toggle(t) for t in ("Make storage private", "Turn encryption on",
                                        "Remove broad access rules")]
        for r in safe.values():
            if flags[0]:
                r["public"] = False
            if flags[1]:
                r["encrypted"] = True
            if flags[2]:
                r["access"] = [x for x in r.get("access", [])
                               if "*" not in (x.get("principal"), x.get("action"))]
        left, right = st.columns(2)
        with left:
            card("Score now", score(current))
        with right:
            card("Score with fixes", score(find_risks(safe)))
        st.download_button("Download fixed config",
                           json.dumps({"resources": list(safe.values())}, indent=2), "fixed-config.json")
    except (ValueError, KeyError, TypeError, AttributeError):
        st.error("That JSON is not valid yet.")

else:
    st.write("How this scan works.")
    st.json({"format": "Config Gremlin sample JSON", "alert limit": 40,
             "weights": {c: w for c, (_, w) in CHECKS.items()}, "scenario": run})