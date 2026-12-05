import csv, time
from diagnose import diagnose

S = [
 ("CPU runaway loop", 100.0, 0.8, "ERROR: worker loop spinning, no progress", "restart_container"),
 ("CPU stuck thread", 95.0, 0.4, "WARN: thread pool saturated, thread stuck in loop", "restart_container"),
 ("CPU high, mild latency", 85.0, 0.03, "WARN: request queue growing", "restart_container"),
 ("CPU boundary 80.5", 80.5, 0.01, "INFO: handling requests", "restart_container"),
 ("Normal baseline", 0.1, 0.003, "INFO: GET / 200 OK", "no_action"),
 ("Normal, light load", 5.0, 0.004, "INFO: health check ok", "no_action"),
 ("DB timeout", 0.1, 0.5, "ERROR: database query timeout, db-primary", "alert_human"),
 ("DB pool exhausted", 2.0, 0.6, "ERROR: database connection pool exhausted", "alert_human"),
 ("External API timeout", 3.0, 0.4, "ERROR: upstream payments API timeout", "alert_human"),
 ("Unclear cause", 10.0, 0.2, "ERROR: unknown error code 0x7f", "alert_human"),
]

rows = []
for name, cpu, lat, logs, exp in S:
    try:
        r = diagnose(cpu, lat, logs)
        final = r["recommended_action"]
        ai = r.get("ai_original_action", final)
        ov = bool(r.get("overridden_by_rules"))
    except Exception as e:
        final = ai = "ERROR:" + str(e)[:40]
        ov = False
    rows.append((name, exp, ai, final, ov))
    time.sleep(1)

print(f"{'Scenario':<24}{'Expected':<19}{'AI said':<19}{'Final':<19}Override")
for n, e, a, f, o in rows:
    print(f"{n:<24}{e:<19}{a:<19}{f:<19}{'YES' if o else '-'}")
n = len(rows)
print("AI alone correct :", sum(a == e for _, e, a, _, _ in rows), "/", n)
print("Final correct    :", sum(f == e for _, e, _, f, _ in rows), "/", n)
print("Overrides        :", sum(o for *_, o in rows))
with open("/workspaces/sentinel/eval_results.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["scenario", "expected", "ai_said", "final", "overridden"])
    w.writerows(rows)
