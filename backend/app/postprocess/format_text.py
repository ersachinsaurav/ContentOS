"""
Text Formatting
================
Post-process generated captions.
"""

import re


def format_caption(text: str, platform: str) -> str:
    """
    Clean and format generated caption.

    - Remove extra whitespace
    - Fix hashtag formatting
    - Platform-specific adjustments
    """
    # Remove excessive newlines
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Strip leading/trailing whitespace
    text = text.strip()

    # Ensure hashtags are properly formatted
    text = re.sub(r'#\s+', '#', text)

    # Platform-specific formatting
    if platform == "twitter":
        # Enforce character limit
        if len(text) > 280:
            # Truncate intelligently
            text = text[:277] + "..."

    elif platform == "linkedin":
        # Ensure proper line breaks for readability
        text = re.sub(r'(?<=[.!?])\s+(?=[A-Z])', '\n\n', text)

    return text

