import os
import tempfile

import matcher
import store
from sources import Job

jobs = [
    Job("Acme", "Data Analyst", "Bengaluru", "SQL, Excel and Python. 1-2 years experience.", "u1", "t"),
    Job("Acme", "Senior Data Engineer", "Bengaluru", "8+ years of experience. Spark, AWS.", "u2", "t"),
    Job("Beta", "Sales Lead", "London", "sales and marketing", "u3", "t"),
    Job("Beta", "Data Analyst", "Remote - India", "Python, SQL, Tableau", "u4", "t"),
    Job("Gamma", "Data Analyst", "Bengaluru", "Python SQL", "u1", "t"),  # duplicate url
]
resume = "Analyst with 2 years of experience in Python, SQL and Excel dashboards."
prefs = matcher.Prefs(skills=["python", "sql", "excel"], roles=["data analyst"],
                      city="Bengaluru", years=2, include_remote=True)

res = matcher.match(jobs, resume, prefs, top_n=10)
urls = [m.job.url for m in res]
assert "u3" not in urls, "wrong city must be filtered"
assert "u2" not in urls, "8+ years must be filtered for a 2-year candidate"
assert urls.count("u1") == 1, "duplicates removed"
assert urls[0] == "u1" or "u4" in urls
assert res[0].score >= res[-1].score
assert "python" in res[0].matched
assert all(0 <= m.score <= 100 for m in res)

assert matcher.required_years("minimum 3-5 years of experience") == 3
assert matcher._has("node.js", "we use node.js daily")
assert not matcher._has("java", "we use javascript")

db = store.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
store.replace_jobs(db, jobs)
assert len(store.load_jobs(db)) == 4  # duplicate url stored once
assert store.can_search(db, "a@b.com")
store.record_search(db, "a@b.com")
assert not store.can_search(db, "a@b.com"), "second search must need payment"
store.activate_subscription(db, "a@b.com")
assert store.can_search(db, "a@b.com"), "subscriber can search"
print("All tests passed")
