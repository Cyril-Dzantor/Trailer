ANALYSIS_SCHEMA = {
    "genre": list,
    "tone": list,
    "logline": str,
    "key_characters": list,
    "trailer_beats": list,
    "visual_motifs": list
}

TRAILER_SCRIPT_SCHEMA = {
    "voice_over": str,
    "on_screen_text": str,
    "music_cue": str
}

SCENE_SCHEMA = {
    "scene_id": int,
    "time_range": str,
    "trailer_script": dict,  # Should match TRAILER_SCRIPT_SCHEMA structure
    "video_prompt": str
}

TRAILER_SCHEMA = {
    "trailer_duration_seconds": int,
    "scenes": list,  # List of SCENE_SCHEMA objects
    "final_button": dict  # Should match TRAILER_SCRIPT_SCHEMA structure
}
