
import os
from generation.video_generator import VideoGenerator, VideoPrompt

def test_text_to_video_only():
    print("Testing Text-to-Video Only Mode with 8s Duration...")
    
    # Test Prompt - No image reference
    vp = VideoPrompt(
        scene_id="TEST_SCENE_T2V",
        prompt_text="Cinematic drone shot of a futuristic cyberpunk city at night. Neon signs reflect in rain-slicked streets. Flying cars weave between skyscrapers. Atmospheric, realistic, 8k.",
        duration="8 seconds", # Explicitly testing 8s
        image_prompt_refs=[], 
        image_prompt_text="Futuristic cyberpunk city at night."
    )
    
    gen = VideoGenerator()
    
    # Empty image paths map to simulate text-only mode
    videos = gen.generate_videos([vp], image_paths={})
    
    for v in videos:
        print(f"Scene {v.scene_id} Status: {v.status}")
        print(f"Path: {v.file_path}")
        print(f"Duration: {v.duration}")
        if v.status == "completed":
            print("SUCCESS: Video generated without image reference.")
        else:
            print("FAILURE: Video generation failed.")

if __name__ == "__main__":
    test_text_to_video_only()
