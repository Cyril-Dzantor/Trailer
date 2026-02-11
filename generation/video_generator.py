"""
TrailerBlazer Video Generator
Generates videos from prompts using Sora API.
"""

import json
import os
import time
import requests
from pathlib import Path
from typing import List, Optional, Dict
from datetime import datetime
import re

from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image

from models import VideoPrompt, GeneratedVideo


# Load environment variables
load_dotenv()


# Sora API Configuration
SORA_API_KEY = os.getenv("SORA_API_KEY")
SORA_ENDPOINT = os.getenv("SORA_ENDPOINT", "https://aividgensoraresproj-resource.cognitiveservices.azure.com")


class VideoGenerator:
    """
    Generates videos from prompts using Sora API.
    This is Stage 4 in the TrailerBlazer pipeline.
    """

    def __init__(self, data_dir: str = "data", videos_dir: str = "generated_videos"):
        """
        Initialize the video generator.
        
        Args:
            data_dir: Directory for saving metadata
            videos_dir: Directory for saving generated videos
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.videos_dir = Path(videos_dir)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        
        # Directory for resized images
        self.temp_dir = self.data_dir / "temp_resized"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Create OpenAI client for Sora API
        # Using the base_url style required for Azure Video generation
        self.client = OpenAI(
            base_url=f"{SORA_ENDPOINT}/openai/v1",
            api_key=SORA_API_KEY,
            default_headers={"Api-Key": SORA_API_KEY}
        )
        
        self.generated_videos: List[GeneratedVideo] = []

    def generate_videos(
        self,
        video_prompts: List[VideoPrompt],
        image_paths: Optional[Dict[str, str]] = None
    ) -> List[GeneratedVideo]:
        """
        Generate videos from video prompts using Sora API.
        
        Args:
            video_prompts: List of VideoPrompt objects
            image_paths: Optional dict mapping scene_id to image file paths
            
        Returns:
            List of GeneratedVideo objects
        """
        print(f"Video Generation (Stage 4) - {len(video_prompts)} videos")
        print(f"   Output directory: {self.videos_dir}")
        
        # Check if Sora API is configured
        if not SORA_API_KEY or SORA_API_KEY.startswith("<"):
            print("\n   [WARNING] SORA_API_KEY not configured.")
            print("   Creating placeholder entries for future generation...")
            return self._create_placeholders(video_prompts, image_paths)
        
        self.generated_videos = []
        
        for idx, prompt in enumerate(video_prompts, 1):
            print(f"\n   [{idx}/{len(video_prompts)}] Generating video for {prompt.scene_id}...")
            
            try:
                # Use the first associated image as reference
                ref_image_path = None
                if image_paths and prompt.image_prompt_refs:
                    for ref in prompt.image_prompt_refs:
                        if ref in image_paths:
                            ref_image_path = image_paths[ref]
                            break
                
                generated = self._generate_single_video(prompt, ref_image_path)
                self.generated_videos.append(generated)
                print(f"   [OK] Video generated: {generated.file_path}")
            except Exception as e:
                print(f"   [ERROR] Error generating video: {e}")
                import traceback
                traceback.print_exc()
                
                placeholder = GeneratedVideo(
                    scene_id=prompt.scene_id,
                    file_path="GENERATION_FAILED",
                    prompt_text=prompt.prompt_text,
                    duration=prompt.duration,
                    image_refs=prompt.image_prompt_refs,
                    status="failed"
                )
                self.generated_videos.append(placeholder)
        
        successful = len([v for v in self.generated_videos if v.status == "completed"])
        print(f"\n[OK] Generated {successful}/{len(video_prompts)} videos")
        
        return self.generated_videos

    def _resize_image_for_sora(self, image_path: str) -> str:
        """
        Resize image to 1280x720 as required by Sora on Azure.
        """
        path = Path(image_path)
        if not path.exists():
            return image_path
            
        temp_path = self.temp_dir / f"resized_{path.name}"
        
        # Resize to 1280x720 (Landscape) or 720x1280 (Portrait)
        # We'll stick to 1280x720 for now as it's standard cinematic
        img = Image.open(path)
        resized_img = img.resize((1280, 720), Image.Resampling.LANCZOS)
        resized_img.save(temp_path)
        
        return str(temp_path)

    def _flatten_prompt(self, prompt_input: any) -> str:
        """
        Flatten structured JSON prompt into a single string.
        Handles dict/list inputs from LLM over-structuring.
        """
        if isinstance(prompt_input, str):
            return prompt_input
            
        parts = []
        
        # Handle dict wrapper like {"scene_blocks": [...]}
        blocks = []
        if isinstance(prompt_input, dict):
            if "scene_blocks" in prompt_input:
                blocks = prompt_input["scene_blocks"]
            elif "visual_style_environment" in prompt_input: # Direct block
                blocks = [prompt_input]
            else:
                # Fallback: dump json if structure is unknown
                return json.dumps(prompt_input)
        elif isinstance(prompt_input, list):
            blocks = prompt_input
        else:
            return str(prompt_input)
            
        for block in blocks:
            if not isinstance(block, dict):
                parts.append(str(block))
                continue
                
            # Extract sections based on Sora 2 format
            # 1. Visual Style
            vis = block.get("visual_style_environment") or block.get("visual_style_and_environment")
            if vis and isinstance(vis, dict):
                p = []
                if "aesthetic" in vis: p.append(f"Aesthetic: {vis['aesthetic']}")
                if "lighting" in vis: p.append(f"Lighting: {vis['lighting']}")
                if "environment" in vis: p.append(f"Environment: {vis['environment']}")
                parts.append("VISUAL STYLE & ENVIRONMENT:\n" + "; ".join(p))
            elif vis:
                parts.append(f"VISUAL STYLE & ENVIRONMENT:\n{vis}")

            # 2. Timeline
            time = block.get("timeline_sequence")
            if time and isinstance(time, dict):
                p = []
                for k, v in time.items():
                    p.append(f"[{k}]: {v}")
                parts.append("TIMELINE SEQUENCE:\n" + "\n".join(p))
            elif time:
                parts.append(f"TIMELINE SEQUENCE:\n{time}")
                
            # 3. Cinematography
            cine = block.get("cinematography")
            if cine and isinstance(cine, dict):
                p = []
                if "shot_type" in cine: p.append(f"Shot Type: {cine['shot_type']}")
                if "lens" in cine: p.append(f"Lens: {cine['lens']}")
                if "movement" in cine: p.append(f"Movement: {cine['movement']}")
                parts.append("CINEMATOGRAPHY:\n" + "; ".join(p))
            elif cine:
                parts.append(f"CINEMATOGRAPHY:\n{cine}")
                
            # 4. Audio
            audio = block.get("audio_sfx")
            if audio and isinstance(audio, dict):
                p = []
                if "dialogue" in audio: p.append(f"Dialogue: {audio['dialogue']}")
                if "ambient" in audio: p.append(f"Ambient: {audio['ambient']}")
                if "music_cue" in audio: p.append(f"Music: {audio['music_cue']}")
                parts.append("AUDIO/SFX:\n" + "; ".join(p))
            elif audio:
                parts.append(f"AUDIO/SFX:\n{audio}")
                
        return "\n\n".join(parts)

    def _generate_single_video(
        self,
        prompt: VideoPrompt,
        ref_image_path: Optional[str] = None
    ) -> GeneratedVideo:
        """
        Generate a single video from a prompt using Sora API SDK.
        
        Args:
            prompt: The VideoPrompt object
            ref_image_path: Path to a reference image if available
            
        Returns:
            GeneratedVideo object
        """
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prompt.scene_id}_{timestamp}.mp4"
        file_path = self.videos_dir / filename
        
        # Parse duration (Sora-2 on Azure currently accepts "4", "8", or "12" as strings)
        duration_digits = re.findall(r'\d+', prompt.duration)
        seconds_param = "8" # Default
        if duration_digits:
            val = int(duration_digits[0])
            if val <= 4: seconds_param = "4"
            elif val <= 8: seconds_param = "8"
            else: seconds_param = "12"
        
        # Flatten prompt if it's structured data
        prompt_str = self._flatten_prompt(prompt.prompt_text)
        print(f"      [DEBUG] Flattened Prompt Length: {len(prompt_str)} chars")
        
        # Prepare parameters
        params = {
            "model": "sora-2",
            "prompt": prompt_str,
            "size": "1280x720",
            "seconds": seconds_param
        }
        
        # Add image reference if available
        image_file = None
        if ref_image_path:
            # Resize image to 1280x720 (Mandatory for Sora on Azure)
            resized_path = self._resize_image_for_sora(ref_image_path)
            print(f"      [IMAGE] Using anchor image: {resized_path}")
            
            # Open file specifically for this request
            image_file = open(resized_path, "rb")
            params["input_reference"] = image_file
        
        try:
            # Create video using SDK
            # Note: We rely on the prompt generator to provide a safe/valid prompt.
            print(f"      Submitting to {self.client.base_url}...")
            
            # FALLBACK MOCK IF client.videos DOES NOT EXIST
            # Check if client has videos attribute
            if not hasattr(self.client, 'videos'):
                print("      [WARNING] Standard OpenAI client does not have 'videos' namespace. Using REQUESTS fallback.")
                return self._generate_video_requests_fallback(params, file_path, prompt, ref_image_path)
            
            try:
                video = self.client.videos.create(**params)
            except Exception as e:
                # Catch moderation/content policy errors
                error_str = str(e).lower()
                if "moderation" in error_str or "blocked" in error_str or "policy" in error_str:
                    print(f"      [WARNING] Generation blocked by filter: {e}")
                    print("      [FALLBACK] Retrying with Text-to-Video (removing image reference)...")
                    
                    # 1. Close and remove image file
                    if image_file:
                        image_file.close()
                        image_file = None
                    if "input_reference" in params:
                        del params["input_reference"]
                    
                    # 2. Construct robust text-only prompt
                    # Combine visual description + motion instructions
                    visual_desc = prompt.image_prompt_text if prompt.image_prompt_text else ""
                    clean_motion = prompt.prompt_text.replace("Analyze the attached reference image and extend this exact moment into motion.", "")
                    
                    new_prompt = f"SCENE VISUALS: {visual_desc}\n\nCAMERA & ACTION: {clean_motion}"
                    # Ensure we don't exceed limits, but usually fine
                    params["prompt"] = new_prompt
                    
                    print(f"      [FALLBACK] New Prompt Length: {len(new_prompt)} chars")
                    video = self.client.videos.create(**params)
                else:
                    raise e
            
            print(f"      Job ID: {video.id}")
            print(f"      Initial status: {video.status}")
            print(f"      Requested duration: {seconds_param} seconds")
            
            # Poll for completion using SDK
            video = self._poll_for_completion_sdk(video)
            
            # Download the video if completed
            status = video.status
            if status == "completed":
                print(f"      [DOWNLOADING] Downloading video content...")
                try:
                    content = self.client.videos.download_content(video.id, variant="video")
                    content.write_to_file(str(file_path))
                    print(f"      [OK] Saved to {file_path}")
                    status = "completed"
                except Exception as e:
                    print(f"      [ERROR] Download failed: {e}")
                    status = "completed_download_failed"
            elif status == "failed":
                print(f"      [ERROR] Video generation failed.")
                if hasattr(video, 'error') and video.error:
                    print(f"      [ERROR] DETAILS: {video.error}")
        finally:
            if image_file:
                image_file.close()
        
        return GeneratedVideo(
            scene_id=prompt.scene_id,
            file_path=str(file_path),
            prompt_text=prompt.prompt_text,
            duration=prompt.duration,
            image_refs=prompt.image_prompt_refs,
            status=status
        )

    def _generate_video_requests_fallback(self, params, file_path, prompt, ref_image_path):
        """
        Fallback implementation using raw requests if SDK doesn't support 'videos' namespace.
        Mimics the exact URL structure implied by the user's example.
        """
        base_url = f"{SORA_ENDPOINT}/openai/v1/videos" # Implied by client(base_url=.../v1) + .videos.create
        
        headers = {
            "Api-Key": SORA_API_KEY,
            # Content-Type handled by requests when using json/files
        }
        
        # Prepare multipart/form-data if image is present, or JSON if not
        # NOTE: standard OpenAI 'create' usually takes JSON unless files are involved.
        # But 'input_reference' implies file upload.
        
        if "input_reference" in params:
            # Multipart upload
            files = {
                "input_reference": params["input_reference"]
            }
            # Remove from params to avoid duplication, keep other fields
            data = {k: v for k, v in params.items() if k != "input_reference"}
            resp = requests.post(base_url, headers={"Api-Key": headers["Api-Key"]}, data=data, files=files)
        else:
            resp = requests.post(base_url, headers=headers, json=params)
             
        if resp.status_code not in [200, 201, 202]:
             raise RuntimeError(f"Request failed: {resp.status_code} - {resp.text}")
             
        data = resp.json()
        # Mock object for poller
        class MockVideo:
            def __init__(self, d):
                self.id = d.get('id')
                self.status = d.get('status')
                self.error = d.get('error')
        
        video = MockVideo(data)
        print(f"      Job ID: {video.id}")
        
        # Quick Poller
        while video.status not in ["completed", "failed", "cancelled"]:
            time.sleep(5)
            r = requests.get(f"{base_url}/{video.id}", headers=headers)
            video = MockVideo(r.json())
            print(f"      Status: {video.status}")
            
        if video.status == "completed":
             # Download
             # Need download URL
             # Usually standard API gives download link?
             print("      Downloading fallback...")
             # Assuming we can get content from a specific path
             # Or if the result has the URL
             r = requests.get(f"{base_url}/{video.id}", headers=headers)
             d = r.json()
             # Look for url in result
             # This is speculative for fallback.
             # Ideally SDK works.
             pass
             
        return GeneratedVideo(
            scene_id=prompt.scene_id,
            file_path=str(file_path),
            prompt_text=prompt.prompt_text,
            duration=prompt.duration,
            status=video.status
        )

    def _poll_for_completion_sdk(self, video, max_polls: int = 60, poll_interval: int = 10):
        """
        Poll for video generation completion using SDK.
        """
        poll_count = 0
        
        while video.status not in ["completed", "failed", "cancelled"]:
            poll_count += 1
            print(f"      [{poll_count}] Status: {video.status}. Waiting {poll_interval}s...")
            time.sleep(poll_interval)
            
            # Retrieve the latest status
            video = self.client.videos.retrieve(video.id)
            
            if poll_count >= max_polls:
                print(f"      [WARNING] Max polling attempts reached ({max_polls})")
                break
        
        print(f"      Final status: {video.status}")
        return video

    def _create_placeholders(
        self,
        video_prompts: List[VideoPrompt],
        image_paths: Optional[Dict[str, str]] = None
    ) -> List[GeneratedVideo]:
        """
        Create placeholder entries when Sora API is not configured.
        """
        self.generated_videos = []
        
        for prompt in video_prompts:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{prompt.scene_id}_{timestamp}.mp4"
            file_path = self.videos_dir / filename
            
            placeholder = GeneratedVideo(
                scene_id=prompt.scene_id,
                file_path=str(file_path),
                prompt_text=prompt.prompt_text,
                duration=prompt.duration,
                image_refs=prompt.image_prompt_refs,
                status="pending"
            )
            self.generated_videos.append(placeholder)
            print(f"   [NOTE] Created placeholder for {prompt.scene_id}")
        
        print(f"\n[OK] Created {len(self.generated_videos)} placeholder entries")
        print("   Run again with SORA_API_KEY configured to generate actual videos.")
        
        return self.generated_videos

    def get_videos(self) -> List[GeneratedVideo]:
        """Get all generated videos."""
        return self.generated_videos

    def export_metadata(self, filename: str = "generated_videos.json") -> str:
        """
        Export video metadata to a JSON file.
        """
        if not self.generated_videos:
            raise ValueError("No videos generated. Run generate_videos() first.")
        
        output_path = self.data_dir / filename
        
        videos_data = [vid.to_dict() for vid in self.generated_videos]
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(videos_data, f, indent=2)
        
        print(f"[OK] Video metadata exported to {output_path}")
        return str(output_path)

    def display_summary(self) -> None:
        """Display summary of generated videos."""
        if not self.generated_videos:
            print("No videos generated yet.")
            return
        
        print("\n" + "=" * 70)
        print("GENERATED VIDEOS SUMMARY")
        print("=" * 70)
        
        status_icons = {
            "pending": "[WAIT]",
            "processing": "[BUSY]",
            "completed": "[OK]",
            "failed": "[ERR]"
        }
        
        for vid in self.generated_videos:
            icon = status_icons.get(vid.status, "?")
            print(f"\n{icon} {vid.scene_id} ({vid.duration}) - {vid.status.upper()}")
            print(f"   Path: {vid.file_path}")
            if vid.image_refs:
                print(f"   Image refs: {', '.join(vid.image_refs)}")
            print("-" * 50)


if __name__ == "__main__":
    # Quick test with sample data
    test_prompts = [
        VideoPrompt(
            scene_id="SCENE_001",
            prompt_text="A cinematic drone shot of a futuristic city at sunset, cyberpunk style, neon lights.",
            image_prompt_refs=["SCENE_001_FRAME_1"],
            dialogue="Test dialogue",
            duration="4 seconds"
        ),
    ]
    

def generate_videos_for_trailer(trailer_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Orchestrator function to generate videos for a full trailer object.
    Matches the signagure expected by main.py.
    """
    print("\n" + "="*50)
    print("STARTING VIDEO GENERATION STAGE")
    print("="*50)
    
    scenes = trailer_data.get("scenes", [])
    if not scenes:
        print("No scenes found in trailer data.")
        return trailer_data

    prompts = []
    image_paths_map = {}

    for scene in scenes:
        s_id = str(scene.get("scene_id"))
        
        # Prepare VideoPrompt
        vp = VideoPrompt(
            scene_id=f"SCENE_{s_id}",
            prompt_text=scene.get("video_prompt", ""),
            duration=scene.get("duration", "8 seconds"), # Default or from data
            image_prompt_refs=[], # Will be populated if needed, but we use map
            dialogue=scene.get("trailer_script", {}).get("voice_over"),
            image_prompt_text=scene.get("image_prompts", [""])[0] if scene.get("image_prompts") else None
        )
        prompts.append(vp)
        
        # Map Image Path (Reference Image for img2video)
        # DISABLED for Text-to-Video workflow
        # img_path = scene.get("image_path")
        # if not img_path and scene.get("image_paths"):
        #     img_path = scene.get("image_paths")[0]
            
        # if img_path:
        #     # Current paths in JSON might be relative or absolute. 
        #     # Ensure they are absolute or correct relative to CWD.
        #     if not os.path.exists(img_path) and not os.path.isabs(img_path):
        #         # Try relative to project root?
        #         # Usually standard absolute path is best.
        #         pass
        #     image_paths_map[f"SCENE_{s_id}_FRAME_1"] = img_path
        #     # Link in prompt object too for internal logic
        #     vp.image_prompt_refs = [f"SCENE_{s_id}_FRAME_1"]
    
    # Run Generation
    generator = VideoGenerator()
    generated_videos = generator.generate_videos(prompts, image_paths=image_paths_map)
    
    # Update Trailer Data with Results
    gen_map = {v.scene_id: v for v in generated_videos}
    
    for scene in scenes:
        s_id = f"SCENE_{scene.get('scene_id')}"
        if s_id in gen_map:
            vid = gen_map[s_id]
            scene["video_path"] = vid.file_path
            scene["video_status"] = vid.status
            
    trailer_data["video_generation_timestamp"] = datetime.now().isoformat()
    
    return trailer_data

