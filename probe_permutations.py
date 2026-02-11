import os
import requests
from dotenv import load_dotenv

load_dotenv()

SORA_KEY = os.getenv("SORA_API_KEY")
SORA_ENDPOINT = os.getenv("SORA_ENDPOINT", "").rstrip('/')

CHAT_KEY = os.getenv("AZURE_OPENAI_API_KEY")
CHAT_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip('/')

TARGETS = []
if SORA_ENDPOINT and SORA_KEY:
    TARGETS.append((SORA_ENDPOINT, SORA_KEY, "SORA"))
if CHAT_ENDPOINT and CHAT_KEY:
    if CHAT_ENDPOINT != SORA_ENDPOINT:
        TARGETS.append((CHAT_ENDPOINT, CHAT_KEY, "CHAT"))

print("Starting Model List Probe...")

for endpoint, key, label in TARGETS:
    headers = {"Api-Key": key, "Content-Type": "application/json"}
    print(f"\n--- Checking Endpoint: {label} ({endpoint}) ---")
    
    try:
        url = f"{endpoint}/openai/models?api-version=2024-02-15-preview"
        r = requests.get(url, headers={"Api-Key": key})
        print(f"List Models Status: {r.status_code}")
        
        if r.status_code == 200:
            data = r.json()
            models = data.get("data", [])
            print(f"Found {len(models)} models:")
            for m in models:
                print(f" - ID: {m.get('id')} | Owned By: {m.get('owned_by')} | Type: {m.get('object')}")
        else:
            print(f"Error: {r.text[:200]}")
            
    except Exception as e:
        print(f"Connection failed: {e}")
        
    print("-" * 30)

print("\nProbe complete.")
