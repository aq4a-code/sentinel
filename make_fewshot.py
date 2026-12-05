import csv, json, re

rows = list(csv.DictReader(open("/workspaces/sentinel/dataset.csv", encoding="utf-8")))
picked = {"restart_container": [], "alert_human": [], "no_action": []}
want = {"restart_container": 2, "alert_human": 2, "no_action": 1}

for r in rows:
    p = r["enhanced_prompt"]
    if len(p) > 450:
        continue
    try:
        c = json.loads(r["enhanced_completion"])
        a = c["recommended_action"]
        c["root_cause"], c["confidence"]
    except Exception:
        continue
    cpu = re.search(r"CPU[^0-9]{0,30}(\d+(?:\.\d+)?)\s*%", p)
    lat = re.search(r"latency[^0-9]{0,30}(\d+(?:\.\d+)?)\s*s", p, re.I)
    if not (cpu and lat):
        continue
    cpu, lat = float(cpu.group(1)), float(lat.group(1))
    if cpu > 80: exp = "restart_container"
    elif lat <= 0.025: exp = "no_action"
    else: exp = "alert_human"
    if a == exp and len(picked[a]) < want[a]:
        picked[a].append({"prompt": p, "answer": c})

out = [x for v in picked.values() for x in v]
json.dump(out, open("/workspaces/sentinel/fewshot.json", "w"), indent=2)
print("saved", len(out), {k: len(v) for k, v in picked.items()})
for x in out:
    print("-", x["answer"]["recommended_action"], "|", x["prompt"][:90])
