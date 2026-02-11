# TrailerBlazer Project Documentation Details

## 1. Project Overview
TrailerBlazer is an automated AI-powered pipeline designed to convert movie scripts or descriptions into cinematic movie trailers. It leverages Large Language Models (LLMs) for script analysis and creative direction, and Generative Video models (Sora) for visual content creation, stitching everything together into a cohesive MP4 video with text overlays.

## 2. Requirements

### 2.1 User Functional Requirements
- **FR-01 Input Script**: The user shall be able to input a movie script or a textual description of a story.
- **FR-02 Run Pipeline**: The user shall be able to execute the generation pipeline via a command-line interface (CLI).
- **FR-03 View Progress**: The user shall receive feedback on the current stage of generation (Analysis, Structure, Video Gen, Assembly).
- **FR-04 Output Video**: The user shall receive a final `.mp4` video file containing the assembled trailer.

### 2.2 System Functional Requirements
- **FR-05 Script Analysis**: The system must analyze the input text to extract genre, tone, logline, and key characters using an LLM.
- **FR-06 Structure Generation**: The system must generate a 7-beat trailer structure (Hook, Setup, Inciting Incident, Escalation, Peak, Button, Title) based on the analysis, which can be flexibly adapted or sanitized if needed.
- **FR-07 Prompt Engineering**: The system must generate detailed, scene-specific text-to-video prompts that adhere to strict formatting guidelines (e.g., camera angles, lighting, motion).
- **FR-08 Video Generation**: The system must verify OpenAI Sora API connectivity and generate 8-second video clips for each scene using the generated prompts. It should support direct text-to-video generation as well as image-to-video.
- **FR-09 Fallback Handling**: The system must handle content moderation blocks (400 Bad Request / Content Filter violations) by automatically retrying with "sanitized" prompts that remove potentially sensitive keywords while maintaining the visual narrative.
- **FR-10 Video Assembly**: The system must combine generated video clips into a single MP4 video file. Transitions are now preferably generated as video files (e.g. Title Cards as video generation outputs) rather than static text overlays in the assembler, though basic fallback text overlays are supported.

### 2.3 Non-Functional Requirements
- **NFR-01 Performance**: The system should handle API latency gracefully, implementing polling mechanisms for video generation status.
- **NFR-02 Reliability**: The system must be robust against API failures, ensuring that a single scene failure does not crash the entire pipeline (fallback mechanisms).
- **NFR-03 Modularity**: The codebase must be modular (Analysis, Generation, Assembly) to allow for easy updates to individual components (e.g., swapping the video model).
- **NFR-04 Output Quality**: The final video resolution should be 1280x720 (Standard HD) to ensure cinematic quality.

## 3. System Architecture

### 3.1 High-Level Architecture
The system follows a **Sequential Pipeline Architecture**:
`Input Data` -> `Analyzer Module` -> `Generator Module` -> `External APIs` -> `Assembler Module` -> `Final Output`

### 3.2 Technology Stack
- **Language**: Python 3.10+
- **Core Logic**:
    - `openai`: Client for Azure OpenAI (GPT-4o for text, Sora for video).
    - `moviepy`: Library for video editing, compositing, and text rendering.
    - `requests`: For raw HTTP API interaction fallback.
    - `python-dotenv`: For environment configuration management.

### 3.3 Data Flow
1.  **Input**: Raw text (Script/Description).
2.  **Analysis Data**: JSON object containing Genre, Tone, Beats.
3.  **Trailer Structure**: JSON object defining the 7 scenes, including voice-overs and screen text.
4.  **Prompts**: Enriched JSON with specific "Video Prompts" for Sora.
5.  **Assets**: Generated `.mp4` files stored in `generated_videos/`.
6.  **Verification**: Optional step to verify if videos are successfully generated; if not, retry with sanitized prompts.
7.  **Output**: Final `trailer_final.mp4`.

## 4. Diagram Details

### 4.1 Use Case Diagram Details
- **Actor**: User
- **Use Cases**:
    - **Provide Script**: User inputs text via `sample_script.txt` or CLI.
    - **Generate Trailer**: User triggers `main.py`.
    - **Review Output**: User watches `trailer_final.mp4`.
- **System Boundaries**: The application acts as a black box that transforms Text -> Video.

### 4.2 Sequence Diagram Details
1.  **User** runs `main.py`.
2.  **Main** calls `analyze_script(text)` in `Analyzer`.
3.  **Analyzer** calls **LLM API** -> Returns `Analysis JSON`.
4.  **Main** calls `generate_trailer(analysis)` in `TrailerGenerator`.
5.  **TrailerGenerator** calls **LLM API** -> Returns `Trailer Structure JSON` (7 Scenes).
6.  **TrailerGenerator** iterates scenes -> Calls **LLM API** for each -> Returns `Video Prompts`.
7.  **Main** calls `generate_videos_for_trailer(prompts)` in `VideoGenerator`.
8.  **VideoGenerator** iterates scenes -> Calls **Sora API** -> Downloads `.mp4` files to `/generated_videos`.
9.  **Main** (or Retry Script) checks for failures -> Note: Content Filter Validation failures trigger `retry_sanitized.py`.
10. **Main** calls `assemble_trailer` in `VideoAssembler`.
11. **VideoAssembler** loads clips (including Transition videos), concatenates -> Saves `trailer_final.mp4`.

### 4.3 Flow Chart Details
1.  **Start**
2.  **Load Config** (.env)
3.  **Read Script**
4.  **Analyze Script** (LLM) -> Extract Metadata
5.  **Generate Structure** (LLM) -> 7 Beats
6.  **Loop** (For each scene 1 to 7):
    - Generate Video Prompt (LLM)
    - Generate Video (Sora API)
    - *Decision*: Success?
        - Yes: Save Video
        - No: Check Error Type
            - If Content Filter: Apply Sanitized Prompt -> Retry
            - If Other: Log Error
    - *Loop Check*: All scenes valid? If no, run `retry_sanitized` Workflow.
7.  **Assemble**:
    - Create Title Cards
    - Stitch Videos & Titles
8.  **Output**: Save `trailer_final.mp4`
9.  **End**

## 5. File Structure
- `main.py`: Pipeline Orchestrator.
- `analysis/`:
    - `analyzer.py`: Logic for script analysis.
- `generation/`:
    - `trailer_generator.py`: Creates structure and prompts.
    - `video_generator.py`: Interfaces with Sora API.
- `assembly/`:
    - `video_assembler.py`: Uses MoviePy for editing.
- `models.py`: Data classes (`VideoPrompt`, `GeneratedVideo`).
- `retry_sanitized.py`: Standalone script to retry failed scenes with cleaner prompts to bypass content filters.
- `verify_text_to_video.py`: Script to verify generated assets before assembly.
- `utils/`: 
    - `video_client.py`: Direct interactions with Azure OpenAI/Sora API.
    - `llm_client.py`: Client for text generation.
