"""Rank jobs against a resume and preferences.

Score (0-100) = 60% resume-to-job text similarity (TF-IDF, normalised)
              + 30% share of the job's skills that the user has
              + 10% title matches one of the user's preferred roles.
Hard filters: location, preferred role (if given), experience gap.
"""
import re
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = """python java javascript typescript react angular node.js django flask fastapi
spring sql mysql postgresql mongodb aws azure gcp docker kubernetes linux git html css
flutter kotlin swift android c++ c# go rust php excel tableau power-bi pandas numpy
machine-learning deep-learning nlp data-analysis devops testing selenium figma seo
marketing sales accounting customer-support""".split()


@dataclass
class Prefs:
    skills: list = field(default_factory=list)
    roles: list = field(default_factory=list)
    city: str = ""
    years: int = 0
    include_remote: bool = True


@dataclass
class Match:
    job: object
    score: int
    matched: list
    missing: list


def _has(term, text):
    pattern = re.escape(term.lower()).replace(r"\-", r"[\s-]")
    return re.search(rf"(?<![\w+#]){pattern}(?![\w+#])", text.lower()) is not None


def required_years(text):
    hits = re.findall(r"(\d{1,2})\s*(?:\+|(?:-|to)\s*\d{1,2})?\s*\+?\s*years?", text.lower())
    return min(map(int, hits)) if hits else 0


def match(jobs, resume_text, prefs, top_n=10):
    candidates = []
    seen = set()
    for j in jobs:
        if j.url in seen:
            continue
        seen.add(j.url)
        loc = j.location.lower()
        if prefs.city and prefs.city.lower() not in loc:
            if not (prefs.include_remote and "remote" in loc):
                continue
        if prefs.roles and not any(_has(r, j.title) for r in prefs.roles):
            continue
        if required_years(j.description) > prefs.years + 1:
            continue
        candidates.append(j)
    if not candidates or not resume_text.strip():
        return []

    docs = [resume_text] + [f"{j.title} {j.title} {j.description}" for j in candidates]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    X = vec.fit_transform(docs)
    sims = cosine_similarity(X[0], X[1:]).ravel()
    top_sim = sims.max() or 1.0

    results = []
    for j, sim in zip(candidates, sims):
        wanted = [s for s in SKILLS if _has(s, f"{j.title} {j.description}")]
        have = [s for s in wanted if s in prefs.skills]
        skill_part = len(have) / len(wanted) if wanted else 0.0
        role_part = 1.0 if prefs.roles else 0.0
        score = 60 * (sim / top_sim) + 30 * skill_part + 10 * role_part
        if sim == 0 and not have:
            continue
        results.append(Match(j, round(score),
                             have, [s for s in wanted if s not in prefs.skills]))
    results.sort(key=lambda m: m.score, reverse=True)
    return results[:top_n]
