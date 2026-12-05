import time
import history
import metrics
from diagnose import diagnose
from remediate import ask_approval, restart_container, verify

CPU_LIMIT = 80
LATENCY_LIMIT = 0.025
STRIKES_NEEDED = 3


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
    print("\n🚨 INCIDENT DETECTED. Investigating...")
    logs = container.logs(tail=15).decode()
    d = get_diagnosis(cpu, lat, logs)
    print(f"Cause: {d['root_cause']}")
    print(f"Action: {d['recommended_action']} (confidence {d.get('confidence')})")

    if d["recommended_action"] != "restart_container":
        print("Needs a human. No automatic action taken.\n")
        history.save_incident(cpu, lat, d, False, False)
        return
    approval_id = history.request_approval("restart_container", d["root_cause"])
    print("⏳ Waiting for approval on the dashboard (2 minutes)...")
    if not wait_for_approval(approval_id):
        print("Denied. No action taken.\n")
        history.save_incident(cpu, lat, d, False, False)
        return

    restart_container()
    ok, cpu2, lat2 = verify()
    history.save_incident(cpu, lat, d, True, ok)
    if ok:
        print(f"✅ Recovered. CPU: {cpu2:.1f}% | Latency: {lat2}s\n")
    else:
        print("❌ Not recovered. Escalating to a human.\n")


def main():
    container = metrics.get_container()
    strikes = 0
    print("Sentinel is watching demo-app. Ctrl+C to stop.")
    while True:
        cpu = metrics.get_cpu(container)
        lat = metrics.get_latency()
        bad = cpu > CPU_LIMIT or lat is None or lat > LATENCY_LIMIT
        strikes = strikes + 1 if bad else 0
        print(f"CPU: {cpu:.1f}% | Latency: {lat}s | strikes: {strikes}/{STRIKES_NEEDED}")

        if strikes >= STRIKES_NEEDED:
            handle_incident(container, cpu, lat)
            strikes = 0
            time.sleep(5)
        time.sleep(2)


if __name__ == "__main__":
    main()