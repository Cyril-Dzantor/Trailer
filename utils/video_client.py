import os
import time
import requests
from typing import Optional
from dotenv import load_dotenv
from models import VideoPrompt, GeneratedVideo

load_dotenv()

# Configuration
ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "https://aividgenchat.cognitiveservices.azure.com/")
API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
INITIAL_DEPLOYMENT = os.getenv("AZURE_SORA_DEPLOYMENT", "sora-2")

if not API_KEY:
    print("WARNING: AZURE_OPENAI_API_KEY not found in environment variables.")

# Potential deployments to try
FALLBACK_DEPLOYMENTS = [str(INITIAL_DEPLOYMENT), "sora", "aoai-sora", "sora-v2", "Video", "gpt-video"]

def generate_video(video_prompt: VideoPrompt, output_dir: str = "generated_videos") -> GeneratedVideo:
    """
    Generates a video using Azure OpenAI.
    Attempts multiple deployment names if 404 is encountered.
    """
    api_version = "2024-02-15-preview"
    headers = {
        "Api-Key": API_KEY,
        "Content-Type": "application/json"
    }
    
    last_exception = None
    
    for deployment in FALLBACK_DEPLOYMENTS:
        if not deployment: continue
        print(f"\nTrying deployment: '{deployment}'...")
        
        # Construct URL manually
        # https://{resource}.openai.azure.com/openai/deployments/{deployment}/video/generations?api-version=...
        
        base_url = f"{ENDPOINT.rstrip('/')}/openai/deployments/{deployment}"
        url = f"{base_url}/video/generations?api-version={api_version}"
        
        try:
            print(f"Submitting request to {url}...")
            
            response = requests.post(
                url, 
                headers=headers,
                json={
                    "prompt": video_prompt.prompt,
                    "size": video_prompt.resolution,
                    "n": 1,
                }
            )
            
            # Check Status
            if response.status_code == 404:
                print(f"Deployment '{deployment}' not found (404).")
                continue # Try next
                
            if response.status_code not in [200, 202]:
                print(f"Error {response.status_code}: {response.text}")
                # If 400, maybe parameters are wrong, but deployment exists.
                # If 401, auth error.
                # We raise for non-404 errors as they imply we found the endpoint but failed otherwise
                response.raise_for_status()

            # If we get here, it worked!
            print(f"SUCCESS: Deployment '{deployment}' accepted the request.")
            
            if response.status_code == 202:
                op_location = response.headers.get("operation-location")
                if not op_location:
                     raise ValueError("202 Accepted but no operation-location header found.")
                
                print(f"Polling operation: {op_location}")
                return _poll_and_download(op_location, output_dir, video_prompt)
            
            else:
                 # 200 OK
                 data = response.json()
                 return _process_success_data(data, output_dir, video_prompt)

        except Exception as e:
            print(f"Exception with deployment '{deployment}': {e}")
            last_exception = e
            # Only continue loop on 404-like issues if strictly identified, 
            # but requests 404 is caught above. 
            # Connection errors etc should probably stop or try next?
            # Let's try next for safety.
            continue

    print("\nAll deployments failed.")
    if last_exception:
        raise last_exception
    raise RuntimeError("Could not find a valid video deployment.")

def _poll_and_download(op_url: str, output_dir: str, prompt: VideoPrompt) -> GeneratedVideo:
    headers = {"Api-Key": API_KEY}
    
    print("Waiting for video generation...")
    while True:
        try:
            resp = requests.get(op_url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            print(f"Polling warning: {e}")
            time.sleep(5)
            continue
            
        status = data.get("status")
        # print(f"Status: {status}")
        
        if status == "succeeded":
             result = data.get("result")
             # Handle various result structures
             if result and "data" in result:
                 item = result["data"][0]
             elif "data" in data:
                 item = data["data"][0]
             else:
                 # Fallback
                 item = result if result else data
            
             video_url = item.get("url")
             revised = item.get("revised_prompt")
             
             if not video_url:
                 # Debug
                 print(f"Full response data: {data}")
                 raise ValueError("Success but no video URL found.")
                 
             return _download_video(video_url, output_dir, prompt, revised)
                 
        elif status in ["failed", "cancelled", "failure"]:
             err = data.get("error", "Unknown error")
             raise RuntimeError(f"Job failed: {err}")
             
        time.sleep(5)

def _download_video(url: str, output_dir: str, prompt: VideoPrompt, revised_prompt: Optional[str] = None) -> GeneratedVideo:
    os.makedirs(output_dir, exist_ok=True)
    timestamp = int(time.time())
    filename = f"scene_{prompt.scene_id}_{timestamp}.mp4"
    output_path = os.path.join(output_dir, filename)
    
    print(f"Downloading video from {url} to {output_path}...")
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(output_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
    except Exception as e:
        print(f"Download failed: {e}")
        raise
        
    print("Download complete.")
    return GeneratedVideo(
        video_path=os.path.abspath(output_path),
        video_url=url,
        revised_prompt=revised_prompt
    )

def _process_success_data(data: dict, output_dir: str, prompt: VideoPrompt) -> GeneratedVideo:
    if "data" in data and len(data["data"]) > 0:
        video_url = data["data"][0]["url"]
        revised = data["data"][0].get("revised_prompt")
        return _download_video(video_url, output_dir, prompt, revised)
    raise ValueError(f"Unexpected success data: {data}")