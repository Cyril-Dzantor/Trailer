import sys
import os
from dotenv import load_dotenv

# Ensure the root directory is in sys.path
sys.path.append(os.getcwd())

from models import VideoPrompt
from utils.video_client import generate_video

def test_video_generation():
    print("Testing Video Generation...")
    
    # Create a simple prompt
    prompt = VideoPrompt(
        prompt="A cinematic drone shot of a futuristic city at sunset, cyberpunk style, neon lights.",
        scene_id=999,
        duration_seconds=5,
        resolution="1280x720"
    )
    
    try:
        print(f"Generating video for prompt: {prompt.prompt}")
        result = generate_video(prompt)
        print("\n--- Generation Successful ---")
        print(f"Video Saved to: {result.video_path}")
        print(f"Original URL: {result.video_url}")
        print(f"Revised Prompt: {result.revised_prompt}")
        
    except Exception as e:
        print(f"\n--- Generation Failed ---")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_video_generation()
