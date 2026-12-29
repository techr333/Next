"""Fetch job postings from company career systems. One connector per hiring system."""
import html
import re
from dataclasses import dataclass

import requests

HEADERS = {"User-Agent": "JobMatchTest/0.2 (contact: you@example.com)"}


@dataclass
class Job:
    company: str
    title: str
    location: str
    description: str
    url: str
    source: str


def _text(raw):
    raw = html.unescape(raw or "")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw)).strip()


def _get(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def fetch_greenhouse(c):
    data = _get(f"https://boards-api.greenhouse.io/v1/boards/{c['slug']}/jobs?content=true")
    return [Job(c["name"], j["title"], (j.get("location") or {}).get("name", ""),
                _text(j.get("content")), j["absolute_url"], "greenhouse")
            for j in data.get("jobs", [])]


def fetch_lever(c):
    data = _get(f"https://api.lever.co/v0/postings/{c['slug']}?mode=json")
    return [Job(c["name"], j["text"], j.get("categories", {}).get("location", ""),
                _text(j.get("descriptionPlain") or j.get("description")),
                j["hostedUrl"], "lever")
            for j in data]


def fetch_ashby(c):
    data = _get(f"https://api.ashbyhq.com/posting-api/job-board/{c['slug']}")
    return [Job(c["name"], j["title"], j.get("location", ""),
                _text(j.get("descriptionHtml") or j.get("descriptionPlain")),
                j["jobUrl"], "ashby")
            for j in data.get("jobs", [])]


CONNECTORS = {"greenhouse": fetch_greenhouse, "lever": fetch_lever, "ashby": fetch_ashby}


def collect(companies):
    """Returns (jobs, report). A failing company never stops the others."""
    jobs, report = [], []
    for c in companies:
        fn = CONNECTORS.get(c["system"])
        if fn is None:
            report.append(f"{c['name']}: no connector yet ({c['system']}), skipped")
            continue
        try:
            got = fn(c)
            jobs.extend(got)
            report.append(f"{c['name']}: {len(got)} jobs")
        except Exception as e:
            report.append(f"{c['name']}: failed ({e})")
    return jobs, report
