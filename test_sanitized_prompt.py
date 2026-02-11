
import os
from generation.video_generator import VideoGenerator, VideoPrompt

def test_sanitized():
    print("Testing sanitized text-only prompt for Scene 3...")
    
    # original was triggering safety filters likely due to "unclothed" or "bio-engineered" context
    sanitized_prompt = (
        "Cinematic sci-fi shot of a bio-android activating in a high-tech lab. "
        "The humanoid figure lies on a metallic table. Glowing blue lines illuminate its structure. "
        "It takes a deep breath, chest rising. "
        "Atmospheric lighting, futuristic, realistic, 8k."
    )
    
    vp = VideoPrompt(
        scene_id="SCENE_3_TEST",
        prompt_text=sanitized_prompt, # Using the sanitized text as the main prompt
        duration="4 seconds",
        image_prompt_refs=[], # No image references
        image_prompt_text=sanitized_prompt # Fallback text if needed
    )
    
    gen = VideoGenerator()
    
    # We pass empty image_paths to force text-only if logic dictates, 
    # but here we set image_prompt_refs=[] so it should be text-only anyway.
    videos = gen.generate_videos([vp], image_paths={})
    
    for v in videos:
        print(f"Scene {v.scene_id} Status: {v.status}")
        print(f"Path: {v.file_path}")

if __name__ == "__main__":
    test_sanitized()
