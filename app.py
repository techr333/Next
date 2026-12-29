import json
import os
from pathlib import Path
from urllib.parse import quote

import streamlit as st

import matcher
import sources
import store
from resume import read_resume

st.set_page_config(page_title="Job matches", page_icon="💼")
db = store.connect()
COMPANIES = json.loads(Path("companies.json").read_text())

st.title("Find your top 10 jobs")

with st.sidebar:
    st.caption(f"{len(store.load_jobs(db))} jobs in cache")
    if st.button("Refresh job data from company sites"):
        with st.spinner("Fetching"):
            jobs, report = sources.collect(COMPANIES)
            if jobs:
                store.replace_jobs(db, jobs)
        for line in report:
            st.write(line)

email = st.text_input("Your email (used to count your free search)")
file = st.file_uploader("Upload your resume (PDF or TXT)", type=["pdf", "txt"])
resume_text = ""
if file:
    try:
        resume_text = read_resume(file)
    except Exception:
        st.error("Couldn't read this file. Try another PDF or a TXT file.")
    if file and not resume_text.strip():
        st.warning("No text found. Scanned resumes won't work; pick your skills below.")

skills = st.multiselect("Your skills", matcher.SKILLS,
                        default=[s for s in matcher.SKILLS if matcher._has(s, resume_text)])
roles = st.text_input("Preferred roles (comma separated)", "software engineer")
city = st.text_input("City", "Bengaluru")
years = st.number_input("Years of experience", 0, 40, 0)
remote = st.checkbox("Include remote jobs", True)

if st.button("Find my top 10", type="primary"):
    if not email or "@" not in email:
        st.error("Enter a valid email first.")
    elif not resume_text.strip() and not skills:
        st.error("Upload a resume or select your skills.")
    elif not store.can_search(db, email):
        st.warning(
            f"You've used your free search. Further searches cost Rs {store.PRICE_INR_PER_MONTH} per month. "
            "Subscribe using the link below, then contact us with your email to activate.")
        link = os.environ.get("PAYMENT_URL")
        if link:
            st.link_button(f"Subscribe for Rs {store.PRICE_INR_PER_MONTH}/month", link)
    else:
        prefs = matcher.Prefs(
            skills=[s.lower() for s in skills],
            roles=[r.strip().lower() for r in roles.split(",") if r.strip()],
            city=city, years=years, include_remote=remote)
        jobs = store.load_jobs(db)
        if not jobs:
            st.error("No job data yet. Click 'Refresh job data' in the sidebar first.")
        else:
            st.session_state.results = matcher.match(jobs, resume_text, prefs, top_n=10)
            store.record_search(db, email)

results = st.session_state.get("results")
if results == []:
    st.info("No matches. Try more skills, another role, or a bigger city.")
for m in results or []:
    with st.container(border=True):
        st.subheader(m.job.title)
        st.write(f"{m.job.company}, {m.job.location} · match {m.score}/100 · via {m.job.source}")
        st.write("You have: " + (", ".join(m.matched) or "none of the listed skills"))
        st.write("Asked for, you may lack: " + (", ".join(m.missing) or "none"))
        st.link_button("Apply on company site", m.job.url)

if results is not None:
    q = quote(roles.split(",")[0].strip() if roles else "jobs")
    loc = quote(city)
    st.divider()
    st.write("Also search LinkedIn directly:")
    st.link_button("Open LinkedIn job search",
                   f"https://www.linkedin.com/jobs/search/?keywords={q}&location={loc}")
