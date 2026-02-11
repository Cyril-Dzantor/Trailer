from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List

@dataclass
class VideoPrompt:
    prompt_text: str  # Renamed from prompt to match user example
    scene_id: str     # Changed to str to match example (e.g. SCENE_001)
    duration: str = "8 seconds"
    image_prompt_refs: List[str] = field(default_factory=list) # To store image references
    dialogue: Optional[str] = None
    resolution: str = "1280x720"
    temperature: float = 1.0
    image_prompt_text: Optional[str] = None  # Added for text-to-video fallback

    # Backwards compatibility properties (if needed for other files)
    @property
    def prompt(self):
        return self.prompt_text

@dataclass
class GeneratedVideo:
    scene_id: str
    file_path: str
    prompt_text: str
    duration: str
    status: str
    image_refs: List[str] = field(default_factory=list)
    video_url: Optional[str] = None
    revised_prompt: Optional[str] = None
    generation_id: Optional[str] = None
    
    def to_dict(self):
        return {
            "scene_id": self.scene_id,
            "file_path": self.file_path,
            "prompt_text": self.prompt_text,
            "duration": self.duration,
            "status": self.status,
            "image_refs": self.image_refs,
            "video_url": self.video_url
        }
