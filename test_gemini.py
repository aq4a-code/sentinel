import os
import requests
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-3.5-flash-lite"

url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
body = {"contents": [{"parts": [{"text": "Say hello in 5 words."}]}]}

r = requests.post(url, headers={"x-goog-api-key": KEY}, json=body, timeout=30)
print("Status:", r.status_code)
if r.status_code == 200:
    print(r.json()["candidates"][0]["content"]["parts"][0]["text"])
else:
    print(r.text[:300])