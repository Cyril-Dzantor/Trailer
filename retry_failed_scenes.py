
import json
import os
from generation.video_generator import VideoGenerator, VideoPrompt
from assembly.video_assembler import assemble_trailer

def retry_failed():
    # Load existing data
    with open("output_trailer_with_videos.txt", "r") as f:
        data = json.load(f)
    
    scenes = data.get("scenes", [])
    failed_prompts = []
    image_map = {}
    
    print("Checking for failed scenes...")
    for scene in scenes:
        sid = scene.get("scene_id")
        status = scene.get("video_status", "pending")
        
        # If failed or no video path, add to retry list
        if status != "completed" or not scene.get("video_path") or not os.path.exists(scene.get("video_path", "")):
            print(f"  - Scene {sid} needs retry (Status: {status})")
            
            # Create prompt object
            # Matches logic in video_generator.py:generate_videos_for_trailer
            vp = VideoPrompt(
                scene_id=f"SCENE_{sid}",
                prompt_text=scene.get("video_prompt", ""),
                duration=scene.get("duration", "4 seconds"),
                image_prompt_refs=[],
                dialogue=scene.get("trailer_script", {}).get("voice_over"),
                image_prompt_text=scene.get("image_prompts", [""])[0] if scene.get("image_prompts") else None
            )
            
            # Map image path
            img_path = scene.get("image_path")
            if not img_path and scene.get("image_paths"):
                img_path = scene.get("image_paths")[0]
            
            if img_path:
                 # Ensure we map it correctly for the generator
                 key = f"SCENE_{sid}_FRAME_1"
                 image_map[key] = img_path
                 vp.image_prompt_refs = [key]
            
            failed_prompts.append(vp)
            
    if not failed_prompts:
        print("No failed scenes found to retry.")
        return

    print(f"Retrying {len(failed_prompts)} scenes...")
    
    # Run Generation
    generator = VideoGenerator()
    # verify we are catching errors in the new valid generator
    generated_videos = generator.generate_videos(failed_prompts, image_paths=image_map)
    
    # Update Data
    gen_map = {v.scene_id: v for v in generated_videos}
    
    for scene in scenes:
        sid_key = f"SCENE_{scene.get('scene_id')}"
        if sid_key in gen_map:
            vid = gen_map[sid_key]
            scene["video_path"] = vid.file_path
            scene["video_status"] = vid.status
            print(f"  Scene {scene.get('scene_id')} updated -> {vid.status}")

    # Save
    with open("output_trailer_with_videos.txt", "w") as f:
        json.dump(data, f, indent=2)
        
    print("Saved updated trailer data.")
    
    # Assembly
    assemble_trailer("output_trailer_with_videos.txt", "trailer_final.mp4")

if __name__ == "__main__":
    retry_failed()
