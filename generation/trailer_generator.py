# generation/trailer_generator.py

import json
import os
from config import CORE_MODEL, MAX_CORE_TOKENS
from utils.llm_client import call_llm
from schemas import TRAILER_SCHEMA
from utils.validators import validate_schema


def _load_format_file(filename: str) -> str:
    """Load format file content."""
    filepath = os.path.join(os.path.dirname(os.path.dirname(__file__)), filename)
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"Format file not found: {filename}")


def _extract_json(text: str) -> dict:
    """Try to parse JSON from the LLM output. If the LLM includes extra text, extract the first {...} block."""
    if not text or not text.strip():
        raise ValueError("LLM returned empty response")
    
    # Try direct parse first
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    
    # Try to find JSON block
    start = text.find("{")
    if start == -1:
        # Try finding ```json blocks
        json_start = text.find("```json")
        if json_start != -1:
            start = text.find("{", json_start)
        else:
            json_start = text.find("```")
            if json_start != -1:
                start = text.find("{", json_start)
    
    if start != -1:
        # Find matching closing brace
        brace_count = 0
        end = start
        for i in range(start, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end = i
                    break
        
        # Check if JSON was truncated (unclosed braces)
        if brace_count > 0:
            print(f"WARNING: Response appears to be truncated. JSON incomplete (unclosed braces: {brace_count}).")
            print(f"Response length: {len(text)} characters")
            print(f"Last 300 chars: {text[-300:]}")
            raise ValueError(
                f"LLM response was truncated. JSON incomplete with {brace_count} unclosed brace(s). "
                f"Consider increasing MAX_CORE_TOKENS or reducing number of scenes. "
                f"Response ended at position {len(text)}"
            )
        
        if brace_count == 0:
            json_str = text[start:end+1]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError as e:
                # Save partial response for debugging
                print(f"JSON parsing error at position {e.pos}: {e.msg}")
                print(f"Attempted to parse (first 500 chars): {json_str[:500]}...")
                print(f"Error location context: ...{json_str[max(0, e.pos-50):e.pos+50]}...")
                raise ValueError(f"LLM did not return valid JSON. Error: {e.msg}")
    
    # Last resort: print what we got
    print(f"Raw LLM output (first 500 chars): {text[:500]}")
    raise ValueError("LLM did not return valid JSON. No JSON object found in response.")


def _generate_trailer_structure(input_data: dict) -> dict:
    """Generate the trailer structure (duration, scenes with scripts, final_button) without prompts."""
    # Load structure template
    structure_template = _load_format_file("trailer_structure.txt")

    prompt = (
        "You are a trailer script writer. Create the structure and script for a cinematic movie trailer "
        "based on the provided analysis data.\n\n"
        
        "TRAILER STRUCTURE REQUIREMENTS (Follow this EXACTLY):\n"
        f"{structure_template}\n\n"
        
        "OUTPUT SCHEMA (follow exactly):\n"
        "{\n"
        '  "trailer_duration_seconds": <integer>,\n'
        '  "scenes": [\n'
        "    {\n"
        '      "scene_id": <integer starting at 1>,\n'
        '      "structure_beat": "<Name of the beat from template, e.g., The Hook>",\n'
        '      "time_range": "<start>-<end>" (e.g., "00:00-00:10"),\n'
        '      "trailer_script": {\n'
        '        "voice_over": "<voice over text>",\n'
        '        "on_screen_text": "<text to display>",\n'
        '        "music_cue": "<music description>"\n'
        '      }\n'
        "    },\n"
        "    ... (Generate scenes for ALL 7 beats defined in the structure)\n"
        "  ],\n"
        '  "final_button": {\n'
        '    "on_screen_text": "<text>",\n'
        '    "voice_over": "<text>",\n'
        '    "music_cue": "<description>"\n'
        '  }\n'
        "}\n\n"
        
        "REQUIREMENTS:\n"
        "1. You MUST generate scenes corresponding to the 7 beats in the structure template.\n"
        "2. Time ranges should be sequential and cover the full trailer duration.\n"
        "3. Ensure the tone matches the analysis data.\n\n"
        
        "Analysis data:\n"
        f"{json.dumps(input_data, indent=2)}\n\n"
        
        "Output JSON only (no explanatory text, no markdown formatting)."
    )
    
    messages = [
        {
            "role": "system", 
            "content": "You are a trailer script writer. Output structured JSON only with trailer structure and scripts."
        },
        {"role": "user", "content": prompt}
    ]

    raw_output = call_llm(
        deployment_name=CORE_MODEL,
        messages=messages,
        max_tokens=MAX_CORE_TOKENS
    )

    structure = _extract_json(raw_output)
    # Validate structure (without prompts)
    if "trailer_duration_seconds" not in structure or "scenes" not in structure or "final_button" not in structure:
        raise ValueError("Trailer structure missing required fields")
    return structure


def _generate_scene_prompts(scene: dict, trailer_structure: dict, analysis_data: dict, video_format: str) -> dict:
    """Generate video prompts for a single scene."""
    is_transition = scene.get('is_transition', False)
    text_overlay = scene.get('trailer_script', {}).get('on_screen_text')
    
    # Customize prompt based on scene type
    if is_transition and text_overlay:
        scene_context = (
            "SCENE TYPE: TRANSITION / TEXT CARD\n"
            f"TEXT TO DISPLAY: \"{text_overlay}\"\n"
            "GOAL: Create a cinematic text reveal or title card.\n"
        )
        format_instruction = (
            "CRITICAL REQUIREMENTS:\n"
            "1. Video prompt MUST describe the text appearing on screen (e.g. \"The words 'THE TRUTH' emerge from darkness...\")\n"
            "2. Focus on typography, background texture, and motion of the text.\n"
            "3. Flatten the response into a SINGLE STRING as per schema.\n"
        )
    else:
        scene_context = (
            "SCENE TYPE: ACTION / NARRATIVE\n"
            f"Scene ID: {scene['scene_id']}\n"
            f"Structure Beat: {scene.get('structure_beat', 'N/A')}\n"
            f"Time Range: {scene['time_range']}\n"
            f"Trailer Script: {json.dumps(scene['trailer_script'], indent=2)}\n"
        )
        format_instruction = (
            "CRITICAL REQUIREMENTS:\n"
            "1. Video prompt MUST follow sora2_video_prompt_format.txt EXACTLY\n"
            "2. Prompts should match the scene's narrative and visual intent\n"
            "3. Flatten the response into a SINGLE STRING as per schema.\n"
        )

    prompt = (
        "You are a prompt generator for image and video generation. Generate prompts for a single trailer scene.\n\n"
        
        f"{scene_context}\n"
        
        "TRAILER CONTEXT:\n"
        f"Duration: {trailer_structure['trailer_duration_seconds']} seconds\n"
        f"Genre: {analysis_data.get('genre', 'N/A')}\n"
        f"Tone: {analysis_data.get('tone', 'N/A')}\n"
        f"Logline: {analysis_data.get('logline', 'N/A')}\n\n"
        
        "OUTPUT SCHEMA (follow exactly):\n"
        "{\n"
        '  "video_prompt": "<SINGLE STRING containing the full video prompt. Do NOT use nested JSON objects. Flatten the sections into one text block.>"\n'
        "}\n\n"
        
        f"{format_instruction}\n\n"
        
        "VIDEO PROMPT FORMAT REQUIREMENTS:\n"
        f"{video_format}\n\n"
        
        "Output JSON only (no explanatory text, no markdown formatting)."
    )
    
    messages = [
        {
            "role": "system", 
            "content": "You generate image and video prompts following strict format requirements. Output structured JSON only."
        },
        {"role": "user", "content": prompt}
    ]

    raw_output = call_llm(
        deployment_name=CORE_MODEL,
        messages=messages,
        max_tokens=MAX_CORE_TOKENS
    )

    prompts = _extract_json(raw_output)
    if "video_prompt" not in prompts:
        raise ValueError(f"Scene {scene['scene_id']} prompts missing required fields")
    
    return prompts


def _expand_scenes_with_transitions(trailer: dict) -> dict:
    """
    Scan scenes for 'on_screen_text'. If found, create a separate
    'Transition Scene' for the text and insert it before/after as appropriate.
    For this implementation, we will insert it BEFORE the scene if it's an intro/setup,
    or keep it as part of the scene flow.
    
    Actually, a simpler approach requested by user: "use sora to generate the transition scenes".
    We will split any scene with on_screen_text into:
    1. Text Scene (Sora generated text video)
    2. Action Scene (The original video)
    
    If strict time ranges are needed, we might need to adjust them. 
    For now, we'll give the text scene a default 3s duration and slightly shift times or just ignore strict clock if not critical.
    """
    new_scenes = []
    
    # We need to re-index scenes
    current_index = 1
    
    for scene in trailer['scenes']:
        script = scene.get('trailer_script', {})
        text = script.get('on_screen_text')
        
        # If there is text, create a transition scene first
        if text:
            print(f"  Splitting scene {scene['scene_id']} for text: {text}")
            
            # Create Transition Scene
            transition_scene = {
                "scene_id": current_index,
                "structure_beat": f"Transition / {scene.get('structure_beat', 'Text')}",
                "time_range": "00:00-00:03", # Placeholder time
                "trailer_script": {
                    "on_screen_text": text,
                    "voice_over": None,
                    "music_cue": script.get("music_cue") # Keep music continuity
                },
                "is_transition": True
            }
            new_scenes.append(transition_scene)
            current_index += 1
            
            # Modify original scene to remove text (so we don't duplicate or confuse assembler)
            # We copy specific fields to avoid reference issues
            action_scene = scene.copy()
            action_scene["scene_id"] = current_index
            if "trailer_script" in action_scene:
                action_scene["trailer_script"] = action_scene["trailer_script"].copy()
                action_scene["trailer_script"]["on_screen_text"] = None # Remove text
                
            new_scenes.append(action_scene)
            current_index += 1
            
        else:
            # No text, just re-index and add
            scene["scene_id"] = current_index
            new_scenes.append(scene)
            current_index += 1
            
    trailer['scenes'] = new_scenes
    print(f"Expanded to {len(trailer['scenes'])} scenes (including transitions).")
    return trailer


def generate_trailer(input_data: dict) -> dict:
    """Generate trailer with scene-by-scene prompt generation."""
    # Load format files once
    video_format = _load_format_file("sora2_video_prompt_format.txt")
    
    # Step 1: Generate trailer structure (without prompts)
    print("Generating trailer structure...")
    trailer = _generate_trailer_structure(input_data)
    
    # NEW STEP: Expand scenes to include transitions
    print("Expanding scenes for text transitions...")
    trailer = _expand_scenes_with_transitions(trailer)
    
    # Step 2: Generate prompts for each scene sequentially
    print(f"Generating prompts for {len(trailer['scenes'])} scenes...")
    for i, scene in enumerate(trailer['scenes'], 1):
        print(f"  Generating prompts for scene {i}/{len(trailer['scenes'])}...")
        prompts = _generate_scene_prompts(scene, trailer, input_data, video_format)
        scene['video_prompt'] = prompts['video_prompt']
    
    # Validate final structure
    validate_schema(trailer, TRAILER_SCHEMA)
    return trailer
