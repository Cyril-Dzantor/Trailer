
from moviepy import TextClip, ColorClip, CompositeVideoClip
import os

def test_text_render(text, filename):
    print(f"Testing text: '{text}'")
    size = (1280, 720)
    fontsize = 70
    
    bg = ColorClip(size=size, color=(0, 0, 0), duration=2.0)
    
    try:
        # Exact logic from video_assembler.py
        txt_clip = TextClip(
            text=text,
            font="C:/Windows/Fonts/arial.ttf",
            font_size=fontsize,
            color='white',
            text_align="center",
            size=(size[0] - 100, None), 
            method='caption'
        )
        txt_clip = txt_clip.with_position('center').with_duration(2.0)
        
        final = CompositeVideoClip([bg, txt_clip], size=size).with_duration(2.0)
        final.write_videofile(filename, fps=24)
        print(f"Saved to {filename}")
        
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    # Test cases from the actual trailer
    test_text_render("A World Beyond Imagination", "debug_text_1.mp4")
    test_text_render("Once a hero. Now forgotten.", "debug_text_2.mp4")
    test_text_render("Survival is not guaranteed.", "debug_text_3.mp4")
