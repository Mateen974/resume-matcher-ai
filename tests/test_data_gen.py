import hashlib
import json
from datetime import datetime

from matcher import data_gen


def _digest(dirpath):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(dirpath.glob("*.jsonl"))}


def test_two_runs_same_seed_are_byte_identical(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    data_gen.main(["--seed", "42", "--out", str(a)])
    data_gen.main(["--seed", "42", "--out", str(b)])
    assert _digest(a) == _digest(b)
    assert len(_digest(a)) == 3


def test_different_seed_changes_output(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    data_gen.main(["--seed", "42", "--out", str(a)])
    data_gen.main(["--seed", "7", "--out", str(b)])
    assert _digest(a) != _digest(b)


def test_counts_and_schema():
    d = data_gen.generate(42)
    assert len(d["candidates"]) == 300
    assert len(d["jobs"]) == 60
    assert len(d["applications"]) == 1200
    assert set(d["candidates"][0]) == {"candidate_id", "city", "years_exp", "raw_skills", "resume_text"}
    assert set(d["jobs"][0]) == {"job_id", "title", "required_skills", "preferred_skills", "created_at"}
    assert set(d["applications"][0]) == {"candidate_id", "job_id", "applied_at", "shortlisted"}


def test_referential_integrity_and_unique_pairs():
    d = data_gen.generate(42)
    cids = {c["candidate_id"] for c in d["candidates"]}
    jids = {j["job_id"] for j in d["jobs"]}
    pairs = [(a["candidate_id"], a["job_id"]) for a in d["applications"]]
    assert all(c in cids and j in jids for c, j in pairs)
    assert len(pairs) == len(set(pairs))


def test_timestamps_span_six_months_and_follow_job_creation():
    d = data_gen.generate(42)
    fmt = "%Y-%m-%dT%H:%M:%S"
    created = {j["job_id"]: datetime.strptime(j["created_at"], fmt) for j in d["jobs"]}
    ts = [datetime.strptime(a["applied_at"], fmt) for a in d["applications"]]
    assert min(ts) >= data_gen.WINDOW_START and max(ts) <= data_gen.WINDOW_END
    assert (max(ts) - min(ts)).days >= 150
    assert all(datetime.strptime(a["applied_at"], fmt) >= created[a["job_id"]]
               for a in d["applications"])
    assert {a["shortlisted"] for a in d["applications"]} == {0, 1}


def test_realistic_messiness_present():
    d = data_gen.generate(42)
    skills = [s for c in d["candidates"] for s in c["raw_skills"]]
    assert any(s != s.strip() for s in skills)                 # stray whitespace
    assert any(s.isupper() for s in skills) and any(s.islower() for s in skills)
    assert {"Node.js", "NodeJS"} <= set(skills) or {"nodejs", "NodeJS"} & set(skills)
    sparse = [c for c in d["candidates"] if c["years_exp"] == 0 and len(c["raw_skills"]) <= 3]
    assert len(sparse) >= 20                                   # fresh-grad profiles


def test_jsonl_is_valid(tmp_path):
    data_gen.main(["--out", str(tmp_path)])
    for p in tmp_path.glob("*.jsonl"):
        for line in p.read_text(encoding="utf-8").splitlines():
            json.loads(line)
