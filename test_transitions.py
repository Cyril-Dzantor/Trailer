
import json
from generation.trailer_generator import _expand_scenes_with_transitions

def test_transitions():
    print("Testing transition scene expansion...")
    
    # Mock data
    mock_trailer = {
        "trailer_duration_seconds": 60,
        "scenes": [
            {
                "scene_id": 1,
                "structure_beat": "Setup",
                "time_range": "00:00-00:10",
                "trailer_script": {
                    "voice_over": "VO Text",
                    "on_screen_text": "THE BEGINNING",
                    "music_cue": "Music"
                }
            },
            {
                "scene_id": 2,
                "structure_beat": "Action",
                "time_range": "00:10-00:20",
                "trailer_script": {
                    "voice_over": "Action VO",
                    "on_screen_text": None,
                    "music_cue": "Loud Music"
                }
            }
        ],
        "final_button": {}
    }
    
    print("Original scenes:", len(mock_trailer["scenes"]))
    
    expanded = _expand_scenes_with_transitions(mock_trailer)
    
    print("Expanded scenes:", len(expanded["scenes"]))
    
    for s in expanded["scenes"]:
        print(f"Scene {s['scene_id']} ({s.get('structure_beat')}):")
        print(f"  Is Transition: {s.get('is_transition', False)}")
        print(f"  Text: {s['trailer_script'].get('on_screen_text')}")
        print("-" * 20)
        
    # Validation
    if len(expanded["scenes"]) == 3:
        print("SUCCESS: Correct number of scenes (1 transition + 2 action)")
    else:
        print(f"FAILURE: Expected 3 scenes, got {len(expanded['scenes'])}")

if __name__ == "__main__":
    test_transitions()
