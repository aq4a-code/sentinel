# Project Sentinel: AI Autonomous Operations System

Sentinel watches a containerized app, detects anomalies, asks Gemini for a root cause, and recommends a recovery action. A human approves any risky action, then Sentinel verifies recovery and keeps a history in a dashboard.

TRIVORA 2026 hackathon, solo build (teammates: README review, slides, demo practice).

## What it does

1. **Monitor:** `metrics.py` reads CPU, health-page latency and container logs of `demo-app` every few seconds.
2. **Detect:** 3 bad readings in a row (strikes) create an incident.
3. **Diagnose (GenAI):** `diagnose.py` sends the evidence to Gemini (`gemini-3.5-flash-lite`) and gets JSON: root cause, evidence, action, confidence.
4. **Safeguards:** only 3 actions are allowed: `restart_container`, `no_action`, `alert_human`. A rule-based safety net overrides the AI when it breaks the rules and records `ai_original_action` and `overridden_by_rules`.
5. **Human approval:** a restart waits up to 120 s for Approve/Deny on the dashboard. Timeout counts as Deny.
6. **Recover and verify:** `remediate.py` restarts the container, then checks CPU < 80% and latency < 0.025 s (up to 6 tries).
7. **History:** every incident and approval is saved in SQLite (`sentinel.db`).
8. **Dashboard:** `dashboard.py` (Streamlit) shows the approval panel, live health (🟢 Healthy, 🟠 Degraded, 🔴 Unhealthy) and incident history.
9. **No repeat alerts:** after an `alert_human` incident, Sentinel stays quiet until 3 healthy readings in a row ("Alerts re-armed").
10. **AI fallback:** if Gemini is down, 3 retries, then rule-based decisions.

## Architecture

```mermaid
flowchart LR
  A[demo-app FastAPI :8000] --> B[metrics.py: CPU, latency, logs]
  B --> C[sentinel.py: 3-strike watcher]
  C --> D[diagnose.py: Gemini + rule safety net]
  D -->|restart_container| E[Dashboard approval]
  E -->|Approve| F[remediate.py: restart + verify]
  D -->|alert_human / no_action| H[(sentinel.db)]
  F --> H
  H --> G[dashboard.py: Streamlit]
```

## Decision rules (in order)

1. CPU > 80% means `restart_container` (runaway process).
2. Latency > 5x healthy AND logs mention a database or external dependency means `alert_human` (a restart cannot fix a dependency).
3. All metrics normal means `no_action`.
4. Anything else means `alert_human`.

## Why AI and not only rules

`/break-db` makes the app slow (latency 0.5 s) while CPU stays low and logs show a database timeout. A plain "slow, so restart" rule would restart uselessly. Gemini reads the logs, identifies the database as the cause and chooses `alert_human`.

## Adaption Labs usage

- Dataset `ai_sre_incident_triage` (1,000 rows, instruction dataset) was generated with Adaption's "Invent a Dataset".
- Profile of the rows: 334 had unparseable JSON answers, 5 broke the CPU rule, and 59 said "restart" for slow-but-low-CPU cases, which conflicts with Sentinel's dependency rule.
- `make_fewshot.py` kept 5 rows that agree with Sentinel's rules (2 restart, 2 alert_human, 1 no_action) in `fewshot.json`. `diagnose.py` adds them to the prompt as "past solved incidents". The decision rules still take priority.

## Evaluation of AI outputs

`evaluate.py` runs 10 scenarios (4 CPU, 2 normal, 4 dependency or unclear) and compares the AI's own answer with the expected action. Results are in `eval_results.csv`.

| Measure | Result |
|---|---|
| AI alone correct | 10 / 10 |
| Final (AI + rules) correct | 10 / 10 |
| Rule overrides in this run | 0 |

Notes: in an earlier run, before the Adaption examples were added, the AI answered `no_action` at 100% CPU and the safety net corrected it to `restart_container`. The test set is small and self-written, so it shows consistency on clear cases, not general accuracy.

## Cloud deployment

Runs in **GitHub Codespaces** (2 cores, 8 GB), configured by `.devcontainer/devcontainer.json` (Python 3.12 plus Docker-in-Docker). Azure for Students VMs were tried first but no size was available (`SkuNotAvailable`).

## Reproduce from scratch

1. **Open a Codespace:** GitHub repo `aq4a-code/sentinel` → Code → Codespaces → Create codespace on main. Wait for the container to build.
2. **Install dependencies:**
   ```bash
   cd /workspaces/sentinel && pip install -r requirements.txt
   ```
   If pypi.org times out, add `-i https://mirrors.aliyun.com/pypi/simple/` (see disclosures).
3. **Add your Gemini key** (create one in Google AI Studio). It is stored only in `.env`, which git ignores:
   ```bash
   read -s -p "Gemini key: " K && echo "GEMINI_API_KEY=$K" > .env; unset K; echo
   ```
4. **Start the demo app:**
   ```bash
   docker build -t demo-app ./demo-app && docker run -d --name demo-app -p 8000:8000 demo-app
   curl http://localhost:8000/
   ```
   After a Codespace restart, run `docker start demo-app`.
5. **Start the dashboard** (terminal 1):
   ```bash
   streamlit run dashboard.py --server.port 8501
   ```
   Open forwarded port 8501 and keep it **Private**, because it has an Approve button.
6. **Start Sentinel** (terminal 2):
   ```bash
   python sentinel.py
   ```
7. **Run the demo** (terminal 3):
   - Scenario A, CPU spike: `curl http://localhost:8000/heavy`. Sentinel detects it, Gemini explains, the dashboard asks approval, click Approve, the container restarts and recovery is verified, and a history row is saved.
   - Scenario B, database failure: `curl http://localhost:8000/break-db`. Latency rises, CPU stays low, Gemini reads the logs and chooses `alert_human`, and there is no restart. The dashboard shows 🟠 Degraded.
8. **Run the evaluation:** `python evaluate.py`
9. **Optional, regenerate the Adaption examples:** `python get_dataset.py` (asks for an Adaption API key, hidden), then `python make_fewshot.py`. `fewshot.json` is already committed, so this step is not needed to run Sentinel.

## Files

| File | Purpose |
|---|---|
| `demo-app/` | FastAPI app in Docker: `/`, `/heavy`, `/break-db` |
| `metrics.py` | CPU, latency and log readers |
| `diagnose.py` | Gemini diagnosis, few-shot prompt, safety net |
| `remediate.py` | Restart and verify recovery |
| `history.py` | SQLite incidents and approvals |
| `sentinel.py` | Watcher loop: strikes, approval wait, dedup, fallback |
| `dashboard.py` | Streamlit dashboard |
| `evaluate.py`, `eval_results.csv` | AI output evaluation |
| `fewshot.json`, `make_fewshot.py`, `get_dataset.py` | Adaption dataset usage |
| `.devcontainer/` | Codespaces setup |

## Safeguards

- Only 3 allowed actions. Anything else becomes `alert_human`.
- Restart needs human approval. No answer within 120 s means Deny.
- Rule-based override of unsafe AI answers, logged for audit.
- Secrets live only in `.env` (git ignored). The dashboard port stays private.

## Third-party tools and disclosures

Google Gemini API, Adaption Labs (dataset generation), FastAPI, Streamlit, Docker and Docker-in-Docker, Python docker SDK, requests, python-dotenv, SQLite, GitHub Codespaces, the Aliyun PyPI mirror (used because pypi.org timed out inside the Codespace), and Claude (Anthropic) as a coding tutor during development.

## Limitations

- One demo app and 3 actions.
- Small self-written evaluation set.
- Single human approver on one dashboard.
