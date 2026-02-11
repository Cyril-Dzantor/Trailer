ANALYSIS_MODEL = "gpt-4o"      
CORE_MODEL = "gpt-4o"

IMAGE_MODEL = "gpt-image-1-mini-image-generation"
AZURE_IMAGE_API_VERSION="2025-04-01-preview"

VIDEO_MODEL = "sora-2"  # Assuming this deployment name
AZURE_VIDEO_API_VERSION = "preview"  # Azure AI Foundry Sora uses 'preview'

MAX_ANALYSIS_TOKENS = 2000
MAX_CORE_TOKENS = 4096  # Adjusted to standard output limit to avoid truncation issues

ENABLE_FULL_SCRIPT_ANALYSIS = True

TARGET_COST_PER_TRAILER = 0.40
