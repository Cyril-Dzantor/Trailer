"""
Test script for image generation only.
Uses an existing trailer JSON file to generate images.
"""
import json
from generation.image_generator import generate_images_for_trailer

if __name__ == "__main__":
    # Load existing trailer (from previous run)
    try:
        with open("output_trailer.txt", "r") as f:
            trailer = json.load(f)
    except FileNotFoundError:
        print("Error: output_trailer.txt not found. Run main.py first.")
        exit(1)
    
    # Generate images for all scenes
    print("Testing image generation...")
    trailer_with_images = generate_images_for_trailer(trailer)
    
    # Save updated trailer with image paths
    with open("output_trailer_with_images.txt", "w") as f:
        f.write(json.dumps(trailer_with_images, indent=2))
    
    print("\nImage generation complete!")
    print(f"Images saved in: generated_images/")
    print(f"Updated trailer saved in: output_trailer_with_images.txt")
