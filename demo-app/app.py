from fastapi import FastAPI
import time

app = FastAPI()

@app.get("/")
def home():
    return {"status": "ok"}

@app.get("/heavy")
def heavy():
    print("WARNING: /heavy called - starting CPU-intensive loop (no yield, blocks a worker thread)", flush=True)
    end = time.time() + 120
    while time.time() < end:
        pass
    print("INFO: /heavy loop finished", flush=True)
    return {"status": "done"}