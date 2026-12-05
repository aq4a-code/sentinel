import time
import metrics

CPU_LIMIT = 80
LATENCY_LIMIT = 0.025


def ask_approval(action):
    answer = input(f"Sentinel wants to run: {action}. Approve? (y/n): ")
    return answer.strip().lower() == "y"


def restart_container(name="demo-app"):
    metrics.get_container(name).restart()


def verify(tries=6, wait=3):
    cpu, lat = None, None
    for _ in range(tries):
        time.sleep(wait)
        cpu = metrics.get_cpu(metrics.get_container())
        lat = metrics.get_latency()
        if lat is not None and cpu < CPU_LIMIT and lat < LATENCY_LIMIT:
            return True, cpu, lat
    return False, cpu, lat


if __name__ == "__main__":
    if ask_approval("restart_container"):
        restart_container()
        print("Restarted. Verifying...")
        ok, cpu, lat = verify()
        print(f"Recovered: {ok} | CPU: {cpu} | Latency: {lat}")
    else:
        print("Denied. No action taken.")