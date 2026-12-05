import os
import json
import requests
import docker
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.5-flash-lite"
ALLOWED_ACTIONS = ["restart_container", "no_action", "alert_human"]


def _load_examples():
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fewshot.json")
        items = json.load(open(path, encoding="utf-8"))
    except Exception:
        return "(none)"
    lines = []
    for i, x in enumerate(items, 1):
        q = " ".join(x["prompt"].split())[:300]
        ans = x["answer"]
        lines.append(f"Example {i}: {q}\n  -> {ans['recommended_action']}: {ans['root_cause'][:150]}")
    return "\n".join(lines)


FEWSHOT = _load_examples()


def diagnose(cpu, latency, logs):
    prompt = f"""You are Sentinel, an SRE assistant. A container named demo-app
shows abnormal behavior.

Evidence:
- CPU: {cpu}%
- Latency of health page: {latency}s (healthy is about 0.005s)
- Recent container logs:
{logs}
Past solved incidents (reference only; the decision rules below always take priority):
{FEWSHOT}

Decision rules (follow exactly, in order):
1. If CPU is above 80%, recommended_action MUST be "restart_container" (a runaway process; a restart stops it).
2. Else if latency is more than 5x the healthy value AND the logs mention a database or other external dependency problem, recommended_action MUST be "alert_human" (restarting this container cannot fix a dependency).
3. Else if all metrics look normal, recommended_action is "no_action".
4. Else recommended_action is "alert_human".

Respond ONLY with JSON in this shape:
{{"root_cause": "...", "evidence": ["quote or cite from the data above"],
"recommended_action": "one of {ALLOWED_ACTIONS}", "confidence": 0.0}}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    r = requests.post(url, headers={"x-goog-api-key": KEY}, json=body, timeout=60)
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    result = json.loads(text)

    if result.get("recommended_action") not in ALLOWED_ACTIONS:
        result["recommended_action"] = "alert_human"

    cpu_high = cpu > 80
    latency_high = latency is not None and latency > 0.025
    dependency_issue = any(w in logs.lower() for w in ["database", "db-primary"])

    if cpu_high and result["recommended_action"] != "restart_container":
        result["ai_original_action"] = result["recommended_action"]
        result["recommended_action"] = "restart_container"
        result["overridden_by_rules"] = True
    elif (not cpu_high) and latency_high and dependency_issue and result["recommended_action"] == "restart_container":
        result["ai_original_action"] = "restart_container"
        result["recommended_action"] = "alert_human"
        result["overridden_by_rules"] = True
    return result


if __name__ == "__main__":
    c = docker.from_env().containers.get("demo-app")
    logs = c.logs(tail=15).decode()
    cpu = 100.5  # test value; watcher will supply the real one later
    try:
        lat = round(requests.get("http://localhost:8000/", timeout=3).elapsed.total_seconds(), 3)
    except Exception:
        lat = None
    print(json.dumps(diagnose(cpu, lat, logs), indent=2))