import json
import os
import sys

# Ensure root is in path
sys.path.append(os.getcwd())

from generation.video_generator import generate_videos_for_trailer

INPUT_FILE = "output_trailer.txt"
OUTPUT_FILE = "output_trailer_with_videos.txt"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    print(f"Reading trailer data from {INPUT_FILE}...")
    try:
        with open(INPUT_FILE, "r") as f:
            trailer_data = json.load(f)
    except json.JSONDecodeError:
        print("Error: Could not decode JSON. File might be plain text or corrupted.")
        # Try evaluating if it's a python dict string (risky generally, but helpful locally)
        with open(INPUT_FILE, "r") as f:
            content = f.read()
            try:
                trailer_data = eval(content)
            except Exception as e:
                print(f"Failed to parse as python dict: {e}")
                return

    # Run Video Generation
    updated_trailer = generate_videos_for_trailer(trailer_data)
    
    # Save Output
    print(f"Saving updated trailer data to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w") as f:
        json.dump(updated_trailer, f, indent=2)
        
    print("Done!")

if __name__ == "__main__":
    main()
