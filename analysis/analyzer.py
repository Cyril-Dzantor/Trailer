import json
from config import ANALYSIS_MODEL, MAX_ANALYSIS_TOKENS, ENABLE_FULL_SCRIPT_ANALYSIS
from utils.llm_client import call_llm
from schemas import ANALYSIS_SCHEMA
from utils.validators import validate_schema


def _extract_json(text: str) -> dict:
    """Try to parse JSON from the LLM output. If the LLM includes extra text, extract the first {...} block."""
    try:
        return json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end >= start:
            try:
                return json.loads(text[start:end+1])
            except Exception:
                pass
    raise ValueError("LLM did not return valid JSON")


def analyze_script(script_text: str) -> dict:
    """Analyze a full movie script and return structured data matching ANALYSIS_SCHEMA.

    This function sends the script to the analysis LLM, extracts JSON from the response
    and validates it against the `ANALYSIS_SCHEMA` defined in `schemas.py`.
    """
    if not ENABLE_FULL_SCRIPT_ANALYSIS:
        # Return an empty, schema-shaped object when analysis is disabled
        return {
            "genre": [],
            "tone": [],
            "logline": "",
            "key_characters": [],
            "trailer_beats": [],
            "visual_motifs": []
        }

    prompt = (
        "You are a script analysis assistant. Given a full movie script, produce a JSON object with the following keys:\n"
        "- genre: list of genres (e.g., ['Action', 'Sci-Fi'])\n"
        "- tone: list describing the tone(s) (e.g., ['dark', 'suspenseful'])\n"
        "- logline: single-sentence logline summarizing the film\n"
        "- key_characters: list of objects like {name: str, description: str}\n"
        "- trailer_beats: list of short beats (strings) suitable for trailer scenes\n"
        "- visual_motifs: list of short strings describing visual motifs\n\n"
        "Respond with JSON only (no explanatory text). Here is the script to analyze:\n\n"
        f"{script_text}"
    )

    messages = [
        {"role": "system", "content": "You analyze movie scripts and output structured JSON only."},
        {"role": "user", "content": prompt}
    ]

    raw_output = call_llm(
        deployment_name=ANALYSIS_MODEL,
        messages=messages,
        max_tokens=MAX_ANALYSIS_TOKENS,
        temperature=0.2,
    )

    data = _extract_json(raw_output)

    # Validate the shape/types of the returned data
    validate_schema(data, ANALYSIS_SCHEMA)

    return data
