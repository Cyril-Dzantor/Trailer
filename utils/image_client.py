import os
import base64
from io import BytesIO

import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

from config import IMAGE_MODEL, AZURE_IMAGE_API_VERSION

# These env vars should match your Azure GPT-IMAGE-1-MINI resource
endpoint = os.getenv("AZURE_IMAGE_ENDPOINT", "https://jnels-mkv1p2bh-eastus2.cognitiveservices.azure.com/")
deployment = os.getenv("AZURE_IMAGE_DEPLOYMEN", "gpt-image-1-mini-image-generation")
api_version = os.getenv("AZURE_IMAGE_API_VERSION", "2025-04-01-preview")
subscription_key = os.getenv("AZURE_IMAGE_API_KEY")

if not endpoint or not subscription_key:
    raise RuntimeError(
        "Missing GPT_IMAGE_1_MINI configuration. "
        "Set AZURE_GPT_IMAGE_1_MINI_ENDPOINT and AZURE_GPT_IMAGE_1_MINI_API_KEY in your .env file."
    )


def decode_and_save_image(b64_data: str, output_filename: str) -> str:
    """Decode base64 image data and save to disk."""
    image = Image.open(BytesIO(base64.b64decode(b64_data)))
    # Avoid image.show() in server/CLI environments; just save
    image.save(output_filename)
    return output_filename


def save_response(response_data: dict, filename_prefix: str, output_dir: str) -> list[str]:
    """Save all images from the Azure image-generation JSON response."""
    os.makedirs(output_dir, exist_ok=True)

    saved_paths: list[str] = []
    data = response_data.get("data", [])
    for idx, item in enumerate(data):
        b64_img = item.get("b64_json")
        if not b64_img:
            continue
        filename = os.path.join(output_dir, f"{filename_prefix}_{idx+1}.png")
        decode_and_save_image(b64_img, filename)
        print(f"Image saved to: '{filename}'")
        saved_paths.append(filename)

    if not saved_paths:
        raise ValueError(f"No image data found in response: {response_data}")

    return saved_paths


def generate_image_from_prompt(
    scene_id: int,
    prompt: str,
    output_dir: str = "generated_images",
    size: str = "1536x1024",
    quality: str = "medium",
    filename_suffix: str = "",
) -> str:
    """Call Azure GPT-IMAGE-1-MINI via REST and save the generated image.

    Returns the path to the first saved image file.
    """
    endpoint_url = endpoint
    if not endpoint_url.startswith("http"):
        raise ValueError(f"Invalid AZURE_GPT_IMAGE_1_MINI_ENDPOINT: {endpoint_url}")

    # Sanitize endpoint if it contains the full path
    if "/openai/deployments" in endpoint_url:
        endpoint_url = endpoint_url.split("/openai/deployments")[0]

    base_path = f"openai/deployments/{deployment}/images"
    params = f"?api-version={api_version}"
    generation_url = f"{endpoint_url.rstrip('/')}/{base_path}/generations{params}"
    
    print(f"\nDEBUG: Image Generation Configuration:")
    print(f"  Endpoint (from env): {endpoint}")
    print(f"  Endpoint (sanitized): {endpoint_url}")
    print(f"  Deployment: {deployment}")
    print(f"  API Version: {api_version}")
    print(f"  Key Length: {len(subscription_key) if subscription_key else 'None'}")
    if subscription_key:
        print(f"  Key (masked): {subscription_key[:4]}...{subscription_key[-4:]}")
        # Check for whitespace/quotes
        print(f"  Key (repr start/end): {repr(subscription_key[:5])}...{repr(subscription_key[-5:])}")
    print(f"  Full URL: {generation_url}")

    body = {
        "prompt": prompt,
        "n": 1,
        "size": size,
        "quality": quality,
        "output_format": "png",
    }

    resp = requests.post(
        generation_url,
        headers={
            "Api-Key": subscription_key,
            "Content-Type": "application/json",
        },
        json=body,
        timeout=60,
    )

    if resp.status_code != 200:
        raise RuntimeError(
            f"Image generation failed (status {resp.status_code}): {resp.text}"
        )

    response_json = resp.json()
    prefix = f"scene_{scene_id:02d}{filename_suffix}"
    saved_paths = save_response(response_json, prefix, output_dir)
    # Return first image path
    return saved_paths[0]
