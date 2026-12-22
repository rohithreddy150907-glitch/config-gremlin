import json
import streamlit as st
from reader import find_risks

st.title("👾 Config Gremlin")
st.write("Catch risky cloud changes before they bite.")

before_file = st.file_uploader("Before (JSON)", type="json")
after_file = st.file_uploader("After (JSON)", type="json")

def risks_from(file):
    config = json.loads(file.getvalue())
    return find_risks({r["name"]: r for r in config["resources"]})

if before_file and after_file:
    try:
        old, new = risks_from(before_file), risks_from(after_file)
    except (ValueError, KeyError, TypeError, AttributeError):
        st.error("Could not read a file. Check that it uses the sample format.")
        st.stop()

    for name, problem in sorted(new.keys() - old.keys()):
        why, fix = new[(name, problem)]
        st.error(f"NEW: {name} {problem}\n\nWhy: {why}\n\nFix: {fix}")
    for name, problem in sorted(old.keys() & new.keys()):
        why, fix = new[(name, problem)]
        st.warning(f"ALREADY THERE: {name} {problem}\n\nWhy: {why}\n\nFix: {fix}")
    for name, problem in sorted(old.keys() - new.keys()):
        st.success(f"FIXED: {name} no longer has the problem: {problem}")
    if not old and not new:
        st.info("No risks found by these three checks.")

if before_file and after_file and st.toggle("What if I fix it?"):
    config = json.loads(after_file.getvalue())
    fixed = {r["name"]: r for r in config["resources"]}
    for r in fixed.values():
        r["public"] = False
        r["encrypted"] = True
        r["access"] = [a for a in r.get("access", [])
                       if "*" not in (a.get("principal"), a.get("action"))]
    st.subheader("Preview")
    st.write(f"Risks now: {len(new)}. After fixing: {len(find_risks(fixed))}.")
    st.caption("Preview only: your files are not changed. Broad access rules are removed here.")