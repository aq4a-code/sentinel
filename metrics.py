import time
import requests
import docker

client = docker.from_env()


def get_container(name="demo-app"):
    return client.containers.get(name)


def get_cpu(container):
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