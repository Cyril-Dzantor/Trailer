
import json
from generation.video_generator import generate_videos_for_trailer

def test_fix():
    print("Loading output_trailer.txt_when...")
    with open("output_trailer.txt_when", "r", encoding="utf-8") as f:
        trailer_data = json.load(f)
    
    print("Running generate_videos_for_trailer...")
    # This calls the updated code in video_generator.py
    updated_trailer = generate_videos_for_trailer(trailer_data)
    
    print("Saving result...")
    with open("output_trailer_with_videos_fixed.txt", "w", encoding="utf-8") as f:
        json.dump(updated_trailer, f, indent=2)
        
    print("Done!")

if __name__ == "__main__":
    test_fix()
