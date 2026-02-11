"""
Standalone test script for FFmpeg + Sora frame-locking workflow.

Workflow:
  STEP 0: Normalize images (ensure consistent size)
  STEP 1: Create anchor video from start/end frames
  STEP 2: Generate motion pass via Sora API
  STEP 3: Hard-lock start & end frames using FFmpeg

Usage:
  python test_frame_interpolation.py --start <start_image> --end <end_image> --prompt "<video prompt>"
"""

import os
import sys
import argparse
import subprocess
import tempfile
from pathlib import Path

# Import the existing Sora video client
from utils.video_client import generate_video_from_prompt


def run_ffmpeg(cmd: list, description: str):
    """Run an FFmpeg command and handle errors."""
    print(f"\n[FFmpeg] {description}")
    print(f"  Command: {' '.join(cmd)}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"  ERROR: {result.stderr}")
        raise RuntimeError(f"FFmpeg failed: {description}")
    
    print(f"  ✓ Success")
    return result


def normalize_image(input_path: str, output_path: str, width: int = 1920, height: int = 1080):
    """STEP 0: Normalize image to target resolution."""
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        output_path
    ]
    run_ffmpeg(cmd, f"Normalizing {Path(input_path).name} to {width}x{height}")


def create_anchor_video(start_img: str, end_img: str, output_path: str, frame_duration: float = 0.25, fps: int = 24):
    """STEP 1: Create anchor video from start and end frames."""
    
    # Create temp videos for each frame
    temp_dir = Path(output_path).parent
    start_video = temp_dir / "temp_start.mp4"
    end_video = temp_dir / "temp_end.mp4"
    
    # Create start frame video
    cmd_start = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", start_img,
        "-t", str(frame_duration),
        "-r", str(fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(start_video)
    ]
    run_ffmpeg(cmd_start, "Creating start frame video")
    
    # Create end frame video
    cmd_end = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", end_img,
        "-t", str(frame_duration),
        "-r", str(fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(end_video)
    ]
    run_ffmpeg(cmd_end, "Creating end frame video")
    
    # Concatenate into anchor video
    cmd_concat = [
        "ffmpeg", "-y",
        "-i", str(start_video),
        "-i", str(end_video),
        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        output_path
    ]
    run_ffmpeg(cmd_concat, "Creating anchor video")
    
    # Cleanup temp files
    start_video.unlink(missing_ok=True)
    end_video.unlink(missing_ok=True)


def generate_motion_pass(prompt: str, reference_image: str, output_path: str):
    """STEP 2: Generate motion pass using Sora API."""
    print(f"\n[Sora] Generating motion pass...")
    print(f"  Prompt: {prompt[:80]}...")
    print(f"  Reference: {reference_image}")
    
    result = generate_video_from_prompt(
        prompt=prompt,
        image_path=reference_image,
        output_filename=output_path
    )
    
    print(f"  ✓ Motion pass saved to {output_path}")
    return result


def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def lock_start_end_frames(motion_video: str, start_img: str, end_img: str, output_path: str, fps: int = 24):
    """STEP 3: Hard-lock start and end frames."""
    
    # Get motion video duration
    duration = get_video_duration(motion_video)
    print(f"\n[FFmpeg] Motion video duration: {duration}s")
    
    # Calculate frame duration (1 frame at given fps)
    frame_time = 1.0 / fps
    
    # Trim points
    start_trim_end = frame_time
    end_trim_start = duration - frame_time
    
    filter_complex = (
        f"[1:v]loop=1:1:0,setpts=PTS-STARTPTS,fps={fps}[s];"
        f"[0:v]trim={start_trim_end}:{end_trim_start},setpts=PTS-STARTPTS[m];"
        f"[2:v]loop=1:1:0,setpts=PTS-STARTPTS,fps={fps}[e];"
        f"[s][m][e]concat=n=3:v=1:a=0[out]"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-i", motion_video,
        "-i", start_img,
        "-i", end_img,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        output_path
    ]
    run_ffmpeg(cmd, "Locking start and end frames")


def main():
    parser = argparse.ArgumentParser(description="Test FFmpeg + Sora frame interpolation workflow")
    parser.add_argument("--start", required=True, help="Path to start frame image")
    parser.add_argument("--end", required=True, help="Path to end frame image")
    parser.add_argument("--prompt", required=True, help="Video generation prompt")
    parser.add_argument("--output", default="output_interpolated.mp4", help="Output video path")
    parser.add_argument("--width", type=int, default=1920, help="Target width")
    parser.add_argument("--height", type=int, default=1080, help="Target height")
    parser.add_argument("--fps", type=int, default=24, help="Frame rate")
    parser.add_argument("--skip-sora", action="store_true", help="Skip Sora step (use existing motion.mp4)")
    
    args = parser.parse_args()
    
    # Validate inputs
    if not os.path.exists(args.start):
        print(f"Error: Start image not found: {args.start}")
        sys.exit(1)
    if not os.path.exists(args.end):
        print(f"Error: End image not found: {args.end}")
        sys.exit(1)
    
    # Setup working directory
    output_dir = Path(args.output).parent or Path(".")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # File paths for intermediate outputs
    start_norm = str(output_dir / "start_norm.png")
    end_norm = str(output_dir / "end_norm.png")
    anchor_video = str(output_dir / "anchor.mp4")
    motion_video = str(output_dir / "motion.mp4")
    
    print("=" * 60)
    print("FFmpeg + Sora Frame Interpolation Test")
    print("=" * 60)
    
    # STEP 0: Normalize images
    print("\n--- STEP 0: Normalize Images ---")
    normalize_image(args.start, start_norm, args.width, args.height)
    normalize_image(args.end, end_norm, args.width, args.height)
    
    # STEP 1: Create anchor video
    print("\n--- STEP 1: Create Anchor Video ---")
    create_anchor_video(start_norm, end_norm, anchor_video, fps=args.fps)
    
    # STEP 2: Generate motion pass (Sora)
    print("\n--- STEP 2: Generate Motion Pass (Sora) ---")
    if args.skip_sora:
        print("  [Skipped - using existing motion.mp4]")
        if not os.path.exists(motion_video):
            print(f"  Error: motion.mp4 not found at {motion_video}")
            sys.exit(1)
    else:
        generate_motion_pass(args.prompt, start_norm, motion_video)
    
    # STEP 3: Lock frames
    print("\n--- STEP 3: Hard-Lock Start & End Frames ---")
    lock_start_end_frames(motion_video, start_norm, end_norm, args.output, args.fps)
    
    print("\n" + "=" * 60)
    print(f"✓ Done! Output saved to: {args.output}")
    print("=" * 60)


if __name__ == "__main__":
    main()
