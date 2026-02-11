import os
import requests
from dotenv import load_dotenv

load_dotenv()

# Config 1: SORA
SORA_KEY = os.getenv("SORA_API_KEY")
SORA_ENDPOINT = os.getenv("SORA_ENDPOINT")
SORA_DEPLOYMENT = os.getenv("AZURE_SORA_DEPLOYMENT", "sora-2")

# Config 2: CHAT
CHAT_KEY = os.getenv("AZURE_OPENAI_API_KEY")
CHAT_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")

print(f"--- SORA CONFIG ---")
print(f"Endpoint: {SORA_ENDPOINT}")
print(f"Key: {SORA_KEY[:5]}..." if SORA_KEY else "Key: None")

print(f"\n--- CHAT CONFIG ---")
print(f"Endpoint: {CHAT_ENDPOINT}")
print(f"Key: {CHAT_KEY[:5]}..." if CHAT_KEY else "Key: None")

def list_models_on_endpoint(endpoint, key, name):
    print(f"\nListing models on {name} ({endpoint})...")
    url = f"{endpoint.rstrip('/')}/openai/models?api-version=2024-02-15-preview"
    try:
        resp = requests.get(url, headers={"Api-Key": key})
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            print(f"Found {len(data.get('data', []))} models.")
            for m in data.get('data', []):
                print(f" - {m.get('id')}")
        else:
            print(f"Error: {resp.text[:200]}")
    except Exception as e:
        print(f"Exception: {e}")

# 1. Check Chat Endpoint first (it might host sora too?)
list_models_on_endpoint(CHAT_ENDPOINT, CHAT_KEY, "CHAT_ENDPOINT")

# 2. Check Sora Endpoint
list_models_on_endpoint(SORA_ENDPOINT, SORA_KEY, "SORA_ENDPOINT")
