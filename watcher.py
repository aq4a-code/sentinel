import time
import statistics
import requests
import docker

CPU_LIMIT = 80
Z_LIMIT = 3
STRIKES_NEEDED = 3
BASELINE_SAMPLES = 10

client = docker.from_env()
container = client.containers.get("demo-app")


def get_cpu():
    s = container.stats(stream=False)
    cpu_delta = s["cpu_stats"]["cpu_usage"]["total_usage"] - s["precpu_stats"]["cpu_usage"].get("total_usage", 0)
    sys_delta = s["cpu_stats"]["system_cpu_usage"] - s["precpu_stats"].get("system_cpu_usage", 0)
    cpus = s["cpu_stats"].get("online_cpus", 1)
    if sys_delta > 0:
        return cpu_delta / sys_delta * cpus * 100
    return 0.0


def get_latency():
    try:
        start = time.time()
        requests.get("http://localhost:8000/", timeout=3)
        return round(time.time() - start, 3)
    except Exception:
        return None


print("Learning what normal looks like...")
samples = []
while len(samples) < BASELINE_SAMPLES:
    lat = get_latency()
    if lat is not None:
        samples.append(lat)
    time.sleep(1)

mean = statistics.mean(samples)
std = max(statistics.stdev(samples), 0.002)
print(f"Normal latency: {mean:.4f}s (std {std:.4f})")

strikes = 0
while True:
    cpu = get_cpu()
    latency = get_latency()

    cpu_bad = cpu > CPU_LIMIT
    if latency is None:
        lat_bad = True
        z = float("inf")
    else:
        z = (latency - mean) / std
        lat_bad = z > Z_LIMIT

    if cpu_bad or lat_bad:
        strikes += 1
    else:
        strikes = 0

    status = "OK"
    if strikes >= STRIKES_NEEDED:
        status = "🚨 ANOMALY"
    elif strikes > 0:
        status = f"suspicious ({strikes}/{STRIKES_NEEDED})"

    print(f"CPU: {cpu:.1f}% | Latency: {latency}s | z: {z:.1f} | {status}")
    time.sleep(2)