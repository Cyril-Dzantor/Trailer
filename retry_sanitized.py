
import json
import os
from generation.video_generator import VideoGenerator, VideoPrompt
from assembly.video_assembler import assemble_trailer

# Manually sanitized prompts to avoid moderation triggers
SANITIZED_PROMPTS = {
    2: "Cinematic shot of a pilot in a dark sci-fi cockpit. He sits in the pilot's chair, silhouette against dim control panels. Atmosphere of isolation and silence. Realistic, 8k.",
    3: "Cinematic sci-fi shot of a bio-android activating in a high-tech lab. The humanoid figure lies on a metallic table. Glowing blue lines illuminate its structure. It takes a deep breath. Atmospheric lighting.",
    4: "Sci-fi containment tank breaking. Glass shards falling in slow motion. A humanoid figure emerging from the mist. High-tech lab environment. Cinematic lighting.",
    5: "A sci-fi character standing in a bioluminescent alien jungle. Glowing plants, atmospheric mist. The figure looks around in awe. Cinematic, photorealistic.",
    6: "A sci-fi character standing on a rocky ridge overlooking an alien landscape. Purple sky. Wind blowing. Cinematic wide shot."
}

def retry_sanitized():
    # Load existing data
    json_path = "output_trailer_with_videos.txt"
    if not os.path.exists(json_path):
        print("Error: output_trailer_with_videos.txt not found")
        return

    with open(json_path, "r") as f:
        data = json.load(f)
    scenes = data.get("scenes", [])
    
    prompts_to_run = []
    
    print("Checking for scenes to retry with sanitized prompts...")
    for scene in scenes:
        sid = scene.get("scene_id")
        
        # Only retry specific scenes known to fail due to content filters
        if sid in SANITIZED_PROMPTS:
            # Check if video is missing or marked failed
            status = scene.get("video_status", "pending")
            video_path = scene.get("video_path")
            
            # If generated video exists, double check if it's valid? 
            # Actually, let's just force regenerate if it's 'failed' OR if we want to overwrite the fallback behavior
            # The previous run marked them as 'failed'.
            if status != "completed" or not video_path or not os.path.exists(video_path):
                print(f"  - Scene {sid} -> QUEUEING (Sanitized Prompt)")
                
                clean_text = SANITIZED_PROMPTS[sid]
                
                vp = VideoPrompt(
                    scene_id=f"SCENE_{sid}",
                    prompt_text=clean_text, # Use sanitized text
                    duration=scene.get("duration", "4 seconds"),
                    image_prompt_refs=[], # EXPLICITLY NO IMAGE REFERENCE
                    image_prompt_text=clean_text # Use sanitized text for fallback logic too
                )
                prompts_to_run.append(vp)
            else:
                print(f"  - Scene {sid} -> SKIPPING (Already completed: {status})")

    if not prompts_to_run:
        print("No scenes need retrying.")
        return

    print(f"Generating {len(prompts_to_run)} videos with sanitized prompts...")
    
    generator = VideoGenerator()
    # Pass empty image_map to force text-only generation
    generated_videos = generator.generate_videos(prompts_to_run, image_paths={})
    
    # Update Data
    gen_map = {v.scene_id: v for v in generated_videos}
    
    for scene in scenes:
        sid_key = f"SCENE_{scene.get('scene_id')}"
        if sid_key in gen_map:
            vid = gen_map[sid_key]
            if vid.status == "completed":
                scene["video_path"] = vid.file_path
                scene["video_status"] = vid.status
                print(f"  Scene {scene.get('scene_id')} SUCCESS -> {vid.file_path}")
            else:
                print(f"  Scene {scene.get('scene_id')} FAILED -> {vid.status}")

    # Save
    with open(json_path, "w") as f:
        json.dump(data, f, indent=2)
    print("Saved updated trailer data.")

    # Assembly
    print("Re-assembling trailer...")
    assemble_trailer(json_path, "trailer_final.mp4")

if __name__ == "__main__":
    retry_sanitized()
