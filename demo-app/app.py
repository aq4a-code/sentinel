from fastapi import FastAPI
import time

app = FastAPI()
DB_FLAG = "/tmp/db_slow_until"


def db_is_slow():
    try:
        return time.time() < float(open(DB_FLAG).read())
    except Exception:
        return False


@app.get("/")
def home():
    if db_is_slow():
        print("ERROR: database query timeout, db-primary:5432 responding in 500ms+ (normal is 5ms)", flush=True)
        time.sleep(0.5)
    return {"status": "ok"}


@app.get("/break-db")
def break_db():
    open(DB_FLAG, "w").write(str(time.time() + 120))
    print("WARNING: db-primary connection pool degraded", flush=True)
    return {"status": "database degraded for 120s"}


@app.get("/heavy")
def heavy():
    print("WARNING: /heavy called - starting CPU-intensive loop (no yield, blocks a worker thread)", flush=True)
    end = time.time() + 120
    while time.time() < end:
        pass
    print("INFO: /heavy loop finished", flush=True)
    return {"status": "done"}