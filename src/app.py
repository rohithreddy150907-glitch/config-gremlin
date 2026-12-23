import json
from pathlib import Path
import streamlit as st
from reader import find_risks

st.set_page_config(page_title="Config Gremlin", page_icon="👾", layout="wide")
SAMPLES = Path(__file__).resolve().parent.parent / "samples"
DEMOS = {"Bucket made public": "public", "Encryption turned off": "encrypt",
         "Access opened to everyone": "access", "Public bucket fixed": "fix"}

def load(data):
    return {r["name"]: r for r in json.loads(data)["resources"]}

st.title("👾 Config Gremlin Dashboard")
st.caption("Catch risky cloud changes before they bite.")

before_data = after_data = None
if st.sidebar.radio("Source", ["Demo scenario", "Upload files"]) == "Demo scenario":
    pair = DEMOS[st.sidebar.selectbox("Scenario", list(DEMOS))]
    before_data = (SAMPLES / f"{pair}-before.json").read_bytes()
    after_data = (SAMPLES / f"{pair}-after.json").read_bytes()
else:
    b_file = st.sidebar.file_uploader("Before (JSON)", type="json")
    a_file = st.sidebar.file_uploader("After (JSON)", type="json")
    if b_file and a_file:
        before_data, after_data = b_file.getvalue(), a_file.getvalue()

if before_data is None:
    st.info("Upload both files in the sidebar.")
    st.stop()

try:
    before, after = load(before_data), load(after_data)
    old, new = find_risks(before), find_risks(after)
except (ValueError, KeyError, TypeError, AttributeError):
    st.error("Could not read a file. Check that it uses the sample format.")
    st.stop()

added = new.keys() - old.keys()
same = old.keys() & new.keys()
fixed = old.keys() - new.keys()

overview, risks, files, preview = st.tabs(["Overview", "Risks", "Files", "What if I fix it?"])

with overview:
    if added:
        st.error(f"This change added {len(added)} risk(s)")
    else:
        st.success("No new risks from this change")
    a, b, c = st.columns(3)
    a.metric("New", len(added))
    b.metric("Already there", len(same))
    c.metric("Fixed", len(fixed))
    total = max(len(old), len(new), 1)
    st.progress(len(old) / total, text=f"Risks before: {len(old)}")
    st.progress(len(new) / total, text=f"Risks after: {len(new)}")

with risks:
    for label, keys, box in (("NEW", added, st.error), ("ALREADY THERE", same, st.warning)):
        for name, problem in sorted(keys):
            why, fix = new[(name, problem)]
            box(f"{label}: {name} {problem}\n\nWhy: {why}\n\nFix: {fix}")
    for name, problem in sorted(fixed):
        st.success(f"FIXED: {name} no longer has the problem: {problem}")
    if not old and not new:
        st.info("No risks found by these three checks.")

with files:
    left, right = st.columns(2)
    left.subheader("Before")
    left.json(before)
    right.subheader("After")
    right.json(after)

with preview:
    safe = load(after_data)
    for r in safe.values():
        r["public"] = False
        r["encrypted"] = True
        r["access"] = [x for x in r.get("access", [])
                       if "*" not in (x.get("principal"), x.get("action"))]
    x, y = st.columns(2)
    x.metric("Risks now", len(new))
    y.metric("After fixing", len(find_risks(safe)))
    st.caption("Preview only: your files are not changed. Broad access rules are removed here.")