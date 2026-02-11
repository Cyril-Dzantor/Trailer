from utils.image_client import generate_image_from_prompt


def generate_image(scene_id: int, image_prompt: str, output_dir: str = "generated_images") -> str:
    """
    Generate a single image for a scene using the REST-based image_client helper.
    """
    try:
        image_path = generate_image_from_prompt(scene_id, image_prompt, output_dir=output_dir)
        print(f"  Generated image for scene {scene_id}: {image_path}")
        return image_path
    except Exception as e:
        print(f"  Error generating image for scene {scene_id}: {e}")
        raise


def generate_images_for_trailer(trailer: dict, output_dir: str = "generated_images") -> dict:
    """
    Generate images for all scenes in a trailer.
    Handles multiple prompts per scene (Start, Middle, End).
    
    Args:
        trailer: Trailer dictionary with scenes containing image_prompts
        output_dir: Directory to save generated images
        
    Returns:
        Updated trailer dictionary with image_paths added to each scene
    """
    print(f"Generating images for {len(trailer['scenes'])} scenes...")
    
    for scene in trailer['scenes']:
        scene_id = scene['scene_id']
        
        # Support both new list format and old single string format
        prompts = []
        if 'image_prompts' in scene and isinstance(scene['image_prompts'], list):
            prompts = scene['image_prompts']
        elif 'image_prompt' in scene and isinstance(scene['image_prompt'], str):
            prompts = [scene['image_prompt']]
        
        if not prompts:
            print(f"  Warning: Scene {scene_id} missing image_prompts, skipping...")
            continue
        
        scene_image_paths = []
        
        for i, prompt in enumerate(prompts):
            # Determine suffix based on position and count
            suffix = ""
            count = len(prompts)
            
            if count == 1:
                suffix = "_1"
            elif count == 2:
                suffix = "_start" if i == 0 else "_end"
            elif count >= 3:
                if i == 0:
                    suffix = "_start"
                elif i == count - 1:
                    suffix = "_end"
                else:
                    suffix = f"_middle_{i}"
            
            try:
                # Pass named argument for suffix
                image_path = generate_image_from_prompt(
                    scene_id, 
                    prompt, 
                    output_dir=output_dir, 
                    filename_suffix=suffix
                )
                print(f"  Generated image for scene {scene_id} ({suffix.strip('_')}): {image_path}")
                scene_image_paths.append(image_path)
            except Exception as e:
                print(f"  Failed to generate image for scene {scene_id} prompt {i+1}: {e}")
        
        scene['image_paths'] = scene_image_paths
        # Maintain backward compatibility for single path if needed, or just point to first/start
        scene['image_path'] = scene_image_paths[0] if scene_image_paths else None
    
    return trailer

