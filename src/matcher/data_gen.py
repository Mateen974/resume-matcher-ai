"""Seeded synthetic data generator.

Produces three JSONL files (candidates, jobs, applications). All randomness
flows through a single local ``random.Random(seed)`` and no wall-clock time is
used, so the same seed always yields byte-identical output.

Run:  python -m matcher.data_gen --seed 42 --out data/synthetic
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

N_CANDIDATES = 300
N_JOBS = 60
N_APPLICATIONS = 1200

# Fixed 6-month window (never datetime.now(), or runs would differ).
WINDOW_START = datetime(2026, 1, 1)
WINDOW_END = datetime(2026, 6, 30, 23, 59, 59)

CITIES = ["Lahore", "Karachi", "Islamabad", "Rawalpindi", "Faisalabad",
          "Multan", "Peshawar", "Bahawalpur", "Remote"]

# canonical skill -> spellings people actually write
SKILLS: dict[str, list[str]] = {
    "Python": ["Python", "python", "PYTHON", "Python3", "py"],
    "SQL": ["SQL", "sql", "Sql", "MySQL/SQL"],
    "JavaScript": ["JavaScript", "javascript", "JS", "Javascript"],
    "TypeScript": ["TypeScript", "typescript", "TS"],
    "Node.js": ["Node.js", "NodeJS", "node js", "nodejs", "Node"],
    "React": ["React", "ReactJS", "React.js", "react"],
    "Django": ["Django", "django"],
    "FastAPI": ["FastAPI", "fastapi", "Fast API"],
    "Flask": ["Flask", "flask"],
    "Docker": ["Docker", "docker", "Dockerize"],
    "Kubernetes": ["Kubernetes", "k8s", "K8S"],
    "AWS": ["AWS", "aws", "Amazon Web Services"],
    "Git": ["Git", "git", "GitHub", "git/github"],
    "Pandas": ["Pandas", "pandas"],
    "NumPy": ["NumPy", "numpy", "Numpy"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit Learn"],
    "PyTorch": ["PyTorch", "pytorch", "torch"],
    "TensorFlow": ["TensorFlow", "tensorflow", "TF"],
    "Machine Learning": ["Machine Learning", "ML", "machine learning"],
    "NLP": ["NLP", "nlp", "Natural Language Processing"],
    "Java": ["Java", "java", "JAVA"],
    "C++": ["C++", "cpp", "c++"],
    "Excel": ["Excel", "MS Excel", "excel"],
    "Power BI": ["Power BI", "PowerBI", "power bi"],
    "Streamlit": ["Streamlit", "streamlit"],
}
SKILL_NAMES = sorted(SKILLS)

TITLES = ["Machine Learning Engineer", "Data Scientist", "Backend Developer",
          "Full Stack Developer", "Data Analyst", "DevOps Engineer",
          "NLP Engineer", "Python Developer", "Frontend Developer",
          "AI Engineer"]

# title -> skills that cluster around that role
TITLE_CORE: dict[str, list[str]] = {
    "Machine Learning Engineer": ["Python", "scikit-learn", "PyTorch", "Machine Learning", "Pandas", "NumPy", "Docker"],
    "Data Scientist": ["Python", "Pandas", "NumPy", "scikit-learn", "SQL", "Machine Learning", "Excel"],
    "Backend Developer": ["Python", "Django", "FastAPI", "Flask", "SQL", "Docker", "Git", "Node.js"],
    "Full Stack Developer": ["JavaScript", "TypeScript", "React", "Node.js", "SQL", "Git", "Docker"],
    "Data Analyst": ["SQL", "Excel", "Power BI", "Python", "Pandas", "Streamlit"],
    "DevOps Engineer": ["Docker", "Kubernetes", "AWS", "Git", "Python", "SQL"],
    "NLP Engineer": ["Python", "NLP", "PyTorch", "TensorFlow", "Machine Learning", "Pandas"],
    "Python Developer": ["Python", "Django", "Flask", "FastAPI", "SQL", "Git", "Pandas"],
    "Frontend Developer": ["JavaScript", "TypeScript", "React", "Git", "Node.js"],
    "AI Engineer": ["Python", "PyTorch", "TensorFlow", "NLP", "Machine Learning", "FastAPI", "Docker"],
}

FIRST_LINES = [
    "Motivated professional with hands-on experience in {s}.",
    "Engineer focused on building reliable systems using {s}.",
    "Detail-oriented developer; daily user of {s}.",
    "Results-driven candidate comfortable with {s}.",
]
PROJECT_LINES = [
    "Built a project using {a} and {b}.",
    "Delivered a production feature with {a}, tested with {b}.",
    "Automated a workflow in {a}; reporting done in {b}.",
    "Worked in a small team on {a} and {b}.",
]
FRESH_LINES = [
    "Fresh graduate seeking first opportunity. Coursework and projects in {s}.",
    "Recent BS graduate, eager to learn. Final year project used {s}.",
    "Entry level. Academic projects: {s}.",
]


def _messy(rng: random.Random, canonical: str) -> str:
    """Pick an alias, then maybe add stray whitespace / odd casing."""
    s = rng.choice(SKILLS[canonical])
    r = rng.random()
    if r < 0.12:
        s = s + " "
    elif r < 0.20:
        s = " " + s
    elif r < 0.26:
        s = s.upper()
    elif r < 0.32:
        s = s.lower()
    return s


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def generate_candidates(rng: random.Random, n: int = N_CANDIDATES) -> list[dict]:
    out = []
    for i in range(1, n + 1):
        fresh = rng.random() < 0.22  # sparse / fresh-grad profile
        if fresh:
            years = rng.choice([0, 0, 0, 1])
            k = rng.randint(1, 3)
            base = rng.choice(TITLES)
        else:
            years = rng.randint(1, 15)
            k = rng.randint(4, 10)
            base = rng.choice(TITLES)
        pool = list(dict.fromkeys(TITLE_CORE[base] + rng.sample(SKILL_NAMES, 4)))
        chosen = rng.sample(pool, min(k, len(pool)))
        raw = [_messy(rng, c) for c in chosen]
        if rng.random() < 0.10:  # occasional duplicate in a different spelling
            raw.append(_messy(rng, rng.choice(chosen)))
        if fresh:
            text = rng.choice(FRESH_LINES).format(s=", ".join(raw))
        else:
            parts = [rng.choice(FIRST_LINES).format(s=", ".join(raw[:3]))]
            for _ in range(rng.randint(1, 3)):
                a, b = rng.choice(raw), rng.choice(raw)
                parts.append(rng.choice(PROJECT_LINES).format(a=a, b=b))
            parts.append(f"{years} years of experience.")
            text = " ".join(parts)
        out.append({
            "candidate_id": f"C{i:04d}",
            "city": rng.choice(CITIES),
            "years_exp": years,
            "raw_skills": raw,
            "resume_text": text,
        })
    return out


def generate_jobs(rng: random.Random, n: int = N_JOBS) -> list[dict]:
    out = []
    # jobs posted in first ~5 months so applications still fit in the window
    span = int((WINDOW_END - WINDOW_START).total_seconds() * 0.8)
    for i in range(1, n + 1):
        title = rng.choice(TITLES)
        core = TITLE_CORE[title]
        req = rng.sample(core, rng.randint(2, min(4, len(core))))
        rest = [s for s in SKILL_NAMES if s not in req]
        pref = rng.sample(rest, rng.randint(1, 4))
        created = WINDOW_START + timedelta(seconds=rng.randint(0, span))
        out.append({
            "job_id": f"J{i:03d}",
            "title": title,
            "required_skills": [_messy(rng, s) for s in req],
            "preferred_skills": [_messy(rng, s) for s in pref],
            "created_at": _iso(created),
            "_req": req,  # stripped before writing; used for outcomes
        })
    return out


def _canon(skill_list: list[str]) -> set[str]:
    lookup = {a.strip().lower(): c for c, al in SKILLS.items() for a in al}
    return {lookup[s.strip().lower()] for s in skill_list if s.strip().lower() in lookup}


def generate_applications(rng: random.Random, candidates: list[dict],
                          jobs: list[dict], n: int = N_APPLICATIONS) -> list[dict]:
    cand_skills = {c["candidate_id"]: _canon(c["raw_skills"]) for c in candidates}
    cand_years = {c["candidate_id"]: c["years_exp"] for c in candidates}
    seen: set[tuple[str, str]] = set()
    out = []
    while len(out) < n:
        c = rng.choice(candidates)
        j = rng.choice(jobs)
        key = (c["candidate_id"], j["job_id"])
        if key in seen:
            continue
        seen.add(key)
        created = datetime.strptime(j["created_at"], "%Y-%m-%dT%H:%M:%S")
        room = int((WINDOW_END - created).total_seconds())
        applied = created + timedelta(seconds=rng.randint(0, min(room, 30 * 86400)))
        req = set(j["_req"])
        overlap = len(cand_skills[c["candidate_id"]] & req) / len(req)
        p = 0.05 + 0.6 * overlap + 0.02 * min(cand_years[c["candidate_id"]], 5)
        out.append({
            "candidate_id": c["candidate_id"],
            "job_id": j["job_id"],
            "applied_at": _iso(applied),
            "shortlisted": 1 if rng.random() < min(p, 0.9) else 0,
        })
    out.sort(key=lambda r: (r["applied_at"], r["candidate_id"], r["job_id"]))
    return out


def generate(seed: int = 42) -> dict[str, list[dict]]:
    rng = random.Random(seed)  # local RNG: no global state leakage
    candidates = generate_candidates(rng)
    jobs = generate_jobs(rng)
    apps = generate_applications(rng, candidates, jobs)
    for j in jobs:
        j.pop("_req")
    return {"candidates": candidates, "jobs": jobs, "applications": apps}


def write_jsonl(rows: list[dict], path: Path) -> None:
    # newline="\n" + sort_keys + fixed separators => identical bytes on any OS
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Generate seeded synthetic data.")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=Path("data/synthetic"))
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    data = generate(args.seed)
    for name, rows in data.items():
        write_jsonl(rows, args.out / f"{name}.jsonl")
        print(f"wrote {len(rows):>5} rows -> {args.out / (name + '.jsonl')}")


if __name__ == "__main__":
    main()
