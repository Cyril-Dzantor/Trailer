import json
from analysis.analyzer import analyze_script
from generation.trailer_generator import generate_trailer
from generation.image_generator import generate_images_for_trailer
from generation.video_generator import generate_videos_for_trailer
from assembly.video_assembler import assemble_trailer


def run(input_text: str, is_full_script: bool = True):
    if is_full_script:
        analysis = analyze_script(input_text)
        return generate_trailer(analysis)
    else:
        return generate_trailer({"user_input": input_text})


if __name__ == "__main__":
    mode = "script"

    if mode == "script":
        with open("When_brains_meet_script.txt", "r", encoding="utf-8") as f:
            text = f.read()
        trailer = run(text, is_full_script=True)
        
        # Generator outputs (intermediate saving happening in functions or we save here)
        # We should save structure first
        with open("output_trailer.txt_when", "w", encoding="utf-8") as f:
            f.write(json.dumps(trailer, indent=2))

        # Generate images for all scenes
        # trailer = generate_images_for_trailer(trailer)
        # with open("output_trailer.txt", "w") as f:
        #     f.write(json.dumps(trailer, indent=2))
        
        # Generate videos for all scenes
        trailer = generate_videos_for_trailer(trailer)
        with open("output_trailer_with_videos_when.txt", "w", encoding="utf-8") as f:
            f.write(json.dumps(trailer, indent=2))
            
        # Assemble Trailer
        assemble_trailer("output_trailer_with_videos_when.txt", "trailer_final.mp4")

    elif mode == "description":
        with open("trailer_description.txt", "r", encoding="utf-8") as f:
            text = f.read()
        trailer = run(text, is_full_script=False)

    elif mode == "trailer_file":
        with open("existing_trailer.txt", "r", encoding="utf-8") as f:
            trailer = f.read()

    else:
        raise ValueError("Invalid input mode")

    with open("output_trailer.txt", "w", encoding="utf-8") as f:
        if isinstance(trailer, str):
            f.write(trailer)
        else:
            f.write(json.dumps(trailer, indent=2))
