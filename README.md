# resume-matcher-ai

Explainable resume ↔ job matching. CPU-only, reproducible, **no paid API keys**.

## Setup (3 steps)

```bash
# 1. clone and enter
git clone <your-repo-url> && cd resume-matcher-ai

# 2. create env + install pinned deps
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. generate the synthetic dataset (seed=42)
PYTHONPATH=src python -m matcher.data_gen --seed 42 --out data/synthetic
```
(Windows PowerShell: `$env:PYTHONPATH="src"; python -m matcher.data_gen --seed 42 --out data/synthetic`)

Output in `data/synthetic/`: `candidates.jsonl` (300), `jobs.jsonl` (60),
`applications.jsonl` (1,200, Jan–Jun 2026).

## Run tests

```bash
pytest -q
```
`tests/test_data_gen.py` proves two runs with `seed=42` are byte-identical.

## Layout

| Path | Purpose |
|---|---|
| `src/matcher/data_gen.py` | Seeded synthetic candidates, jobs, outcomes |
| `src/matcher/taxonomy/` | Week 2 skill normalizer |
| `src/matcher/ranking/` | Week 3 hybrid matcher |
| `src/matcher/safety/` | Week 4 fairness & prompt guardrails |
| `src/matcher/api/` | Week 3 FastAPI routes |

## Reproducibility notes
Single local `random.Random(seed)`, fixed date window (no `datetime.now()`),
sorted JSON keys and `\n` newlines — same bytes on any OS.
The data is intentionally messy (mixed casing, whitespace, aliases like
`Node.js`/`NodeJS`, sparse fresh-grad profiles) for the Week 2 normalizer.
