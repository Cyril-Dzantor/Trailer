import sys
import os

# Ensure root is in path
sys.path.append(os.getcwd())

from generation.video_generator import VideoGenerator
from models import VideoPrompt

def test():
    print("Testing Video Generator Integration...")
    
    # Quick test with sample data
    test_prompts = [
        VideoPrompt(
            scene_id="SCENE_001",
            prompt_text="A cinematic drone shot of a futuristic city at sunset, cyberpunk style, neon lights.",
            image_prompt_refs=["SCENE_001_FRAME_1"],
            dialogue="Test dialogue",
            duration="4 seconds"
        ),
    ]
    
    generator = VideoGenerator()
    videos = generator.generate_videos(test_prompts)
    generator.display_summary()

if __name__ == "__main__":
    test()
