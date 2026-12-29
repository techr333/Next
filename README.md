# JobMatch

Setup (Mac Terminal, inside this folder):

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python test_all.py
    streamlit run app.py

1. Click "Refresh job data" in the sidebar (fetches companies listed in companies.json).
2. Enter your email, upload a resume, set preferences, click "Find my top 10".

Notes:
- companies.json: "custom" entries (TCS, Wipro) have no connector yet. Their career sites need a
  site-specific parser; check each site's terms before scraping.
- LinkedIn: no public job search API is available for this. The app links to LinkedIn's own search.
- Subscriptions: set PAYMENT_URL to your payment link. Activate users manually with
  store.activate_subscription(db, email) only after confirming payment.
- The email box is not a login. Add real authentication before public launch.
