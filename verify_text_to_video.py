
import sys
import os
import json
from unittest.mock import MagicMock, patch

# Add project root to path
sys.path.append(os.getcwd())

from generation import trailer_generator
from generation import video_generator

def test_text_to_video_pipeline():
    print("Verifying Text-to-Video Pipeline...")
    
    # 1. Test Trailer Generator (Prompt Generation)
    print("\n[Step 1] Verifying Trailer Generator (Prompt Separation)...")
    
    dummy_input = {"genre": "Sci-Fi", "tone": "Epic"}
    dummy_structure = {
        "trailer_duration_seconds": 30,
        "scenes": [
            {
                "scene_id": 1,
                "structure_beat": "The Hook",
                "time_range": "00:00-00:05",
                "trailer_script": {"voice_over": "VO"}
            }
        ],
        "final_button": {}
    }
    
    # Mock LLM to return strict JSON without image prompts
    def mock_llm_response(*args, **kwargs):
        return json.dumps({
            "video_prompt": "Visual Style: Cyberpunk... [0s-3s] Action..." 
            # Note: No image_prompts here
        })

    with patch('generation.trailer_generator.call_llm', side_effect=mock_llm_response):
        with patch('generation.trailer_generator._generate_trailer_structure', return_value=dummy_structure):
             # Mock load format file to avoid file reading issues
            with patch('generation.trailer_generator._load_format_file', return_value="FORMAT INSTRUCTIONS"):
                try:
                    trailer = trailer_generator.generate_trailer(dummy_input)
                except Exception as e:
                    import traceback
                    with open("verify_error.log", "w") as f:
                        f.write(f"CRITICAL FAILURE IN generate_trailer: {e}\n")
                        traceback.print_exc(file=f)
                    return
                
    scene = trailer['scenes'][0]
    if "image_prompts" in scene:
        print("FAILURE: 'image_prompts' still present in scene data.")
    else:
        print("SUCCESS: 'image_prompts' correctly absent from scene data.")
        
    if "video_prompt" in scene and "Cyberpunk" in scene["video_prompt"]:
        print("SUCCESS: 'video_prompt' generated.")
    else:
        print("FAILURE: 'video_prompt' missing or incorrect.")

    # 2. Test Video Generator (Image Ignoring)
    print("\n[Step 2] Verifying Video Generator (Image Ignoring)...")
    
    # Create input data that MIGHT have residual image paths
    trailer_data_with_residue = {
        "scenes": [
            {
                "scene_id": "1",
                "video_prompt": "Test Prompt",
                "image_path": "/tmp/residual_image.png", # Should be ignored
                "image_prompts": ["Residual Prompt"] # Should be ignored
            }
        ]
    }
    
    # Mock VideoGenerator.generate_videos to intercept arguments
    with patch('generation.video_generator.VideoGenerator.generate_videos') as mock_gen_videos:
        # We need to construct the Real VideoGenerator to test the orchestration logic
        video_generator.generate_videos_for_trailer(trailer_data_with_residue)
        
        # Check arguments passed to generate_videos
        args, kwargs = mock_gen_videos.call_args
        prompts = args[0]
        image_paths_map = kwargs.get('image_paths')
        
        if image_paths_map and len(image_paths_map) > 0:
            print(f"FAILURE: 'image_paths' passed to generator: {image_paths_map}")
        else:
            print("SUCCESS: No image paths passed to generator (Text-to-Video enforced).")
            
        if prompts[0].image_prompt_refs:
             print(f"FAILURE: VideoPrompt still has image refs: {prompts[0].image_prompt_refs}")
        else:
             print("SUCCESS: VideoPrompt has no image refs.")

if __name__ == "__main__":
    test_text_to_video_pipeline()
