import sys
import os

# Ensure root is in path
sys.path.append(os.getcwd())

from generation.video_generator import VideoGenerator
from models import VideoPrompt

def test():
    print("Testing Video Generator Integration (IMG2VIDEO)...")
    
    img_path = "generated_images/scene_01_start_1.png"
    if not os.path.exists(img_path):
        # try referencing with backslash just in case
        img_path = r"generated_images\scene_01_start_1.png"
        if not os.path.exists(img_path):
             print(f"Error: Test image not found at {img_path}")
             return

    # Quick test with sample data
    test_prompts = [
        VideoPrompt(
            scene_id="SCENE_001_IMG2VID",
            prompt_text="Detailed view of the alleyway, atmospheric lighting, video from image.",
            image_prompt_refs=["IMG_REF_1"],
            dialogue="Img2Vid Test",
            duration="4 seconds"
        ),
    ]
    
    image_paths = {
        "IMG_REF_1": img_path
    }
    
    generator = VideoGenerator()
    videos = generator.generate_videos(test_prompts, image_paths=image_paths)
    generator.display_summary()

if __name__ == "__main__":
    test()
