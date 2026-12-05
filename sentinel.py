import time
import history
import metrics
from diagnose import diagnose
from remediate import restart_container, verify

CPU_LIMIT = 80
LATENCY_LIMIT = 0.025
STRIKES_NEEDED = 3
HEALTHY_NEEDED = 3


def get_diagnosis(cpu, lat, logs):
    for _ in range(3):
        try:
            return diagnose(cpu, lat, logs)
        except Exception as e:
            print(f"AI call failed ({e.__class__.__name__}), retrying...")
            time.sleep(3)
    print("AI unavailable. Using rule-based fallback.")
    return {
        "root_cause": "AI unavailable; rule-based detection only (CPU or latency above limit)",
        "evidence": [f"CPU: {cpu}%", f"Latency: {lat}s"],
        "recommended_action": "restart_container",
        "confidence": 0.5,
        "fallback": True,
    }


def wait_for_approval(approval_id, timeout=120):
    waited = 0
    while waited < timeout:
        status = history.get_status(approval_id)
        if status == "approved":
            return True
        if status == "denied":
            return False
        time.sleep(1)
        waited += 1
    history.set_decision(approval_id, "expired")
    return False


def handle_incident(container, cpu, lat):
    """Returns True if a human still needs to act, False if Sentinel fixed it."""
    print("\n🚨 INCIDENT DETECTED. Investigating...")
    logs = container.logs(tail=15).decode()
    d = get_diagnosis(cpu, lat, logs)
    print(f"Cause: {d['root_cause']}")
    print(f"Action: {d['recommended_action']} (confidence {d.get('confidence')})")

    if d["recommended_action"] != "restart_container":
        print("Needs a human. No automatic action taken.\n")
        history.save_incident(cpu, lat, d, False, False)
        return True

    approval_id = history.request_approval("restart_container", d["root_cause"])
    print("⏳ Waiting for approval on the dashboard (2 minutes)...")
    if not wait_for_approval(approval_id):
        print("Denied or expired. No action taken.\n")
        history.save_incident(cpu, lat, d, False, False)
        return True

    restart_container()
    ok, cpu2, lat2 = verify()
    history.save_incident(cpu, lat, d, True, ok)
    if ok:
        print(f"✅ Recovered. CPU: {cpu2:.1f}% | Latency: {lat2}s\n")
        return False
    print("❌ Not recovered. Escalating to a human.\n")
    return True


def main():
    container = metrics.get_container()
    strikes = 0
    healthy_streak = 0
    waiting_for_human = False
    print("Sentinel is watching demo-app. Ctrl+C to stop.")
    while True:
        cpu = metrics.get_cpu(container)
        lat = metrics.get_latency()
        bad = cpu > CPU_LIMIT or lat is None or lat > LATENCY_LIMIT

        if bad:
            strikes += 1
            healthy_streak = 0
        else:
            strikes = 0
            healthy_streak += 1

        note = ""
        if waiting_for_human:
            note = " | ⚠️ known issue, waiting for a human"
        print(f"CPU: {cpu:.1f}% | Latency: {lat}s | strikes: {strikes}/{STRIKES_NEEDED}{note}")

        if waiting_for_human and healthy_streak >= HEALTHY_NEEDED:
            waiting_for_human = False
            print("✅ Service is healthy again. Alerts re-armed.\n")

        if strikes >= STRIKES_NEEDED and not waiting_for_human:
            waiting_for_human = handle_incident(container, cpu, lat)
            strikes = 0
            time.sleep(5)
        time.sleep(2)


if __name__ == "__main__":
    main()