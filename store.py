"""SQLite storage: job cache, search quota and subscriptions."""
import datetime
import sqlite3

FREE_SEARCHES = 1
PRICE_INR_PER_MONTH = 350


def connect(path="jobmatch.db"):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(url TEXT PRIMARY KEY, company TEXT, title TEXT,
            location TEXT, description TEXT, source TEXT, fetched_at TEXT);
        CREATE TABLE IF NOT EXISTS searches(email TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS subscriptions(email TEXT PRIMARY KEY, paid_until TEXT);
    """)
    return db


def replace_jobs(db, jobs):
    """Refresh the cache: clear old rows and store the fresh list."""
    now = datetime.datetime.utcnow().isoformat()
    with db:
        db.execute("DELETE FROM jobs")
        db.executemany(
            "INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?)",
            [(j.url, j.company, j.title, j.location, j.description, j.source, now) for j in jobs])


def load_jobs(db):
    from sources import Job
    rows = db.execute("SELECT company,title,location,description,url,source FROM jobs")
    return [Job(c, t, l, d, u, s) for c, t, l, d, u, s in rows]


def is_subscribed(db, email):
    row = db.execute("SELECT paid_until FROM subscriptions WHERE email=?", (email,)).fetchone()
    return bool(row) and row[0] >= datetime.date.today().isoformat()


def can_search(db, email):
    if is_subscribed(db, email):
        return True
    used = db.execute("SELECT COUNT(*) FROM searches WHERE email=?", (email,)).fetchone()[0]
    return used < FREE_SEARCHES


def record_search(db, email):
    with db:
        db.execute("INSERT INTO searches VALUES(?,?)",
                   (email, datetime.datetime.utcnow().isoformat()))


def activate_subscription(db, email, days=30):
    """Call this only after you confirm the Rs 350 payment yourself."""
    until = (datetime.date.today() + datetime.timedelta(days=days)).isoformat()
    with db:
        db.execute("INSERT OR REPLACE INTO subscriptions VALUES(?,?)", (email, until))
