"""
Image Post-processing
======================
Add overlays, watermarks, etc.
"""

from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont


def add_watermark(
    image_path: str,
    watermark_text: Optional[str] = None,
    output_path: Optional[str] = None
) -> str:
    """
    Add watermark to image.

    Args:
        image_path: Path to source image
        watermark_text: Text to overlay (optional)
        output_path: Where to save (optional, overwrites if None)

    Returns:
        Path to processed image
    """
    if not watermark_text:
        # No watermark requested
        return image_path

    img = Image.open(image_path)
    draw = ImageDraw.Draw(img)

    # Use default font
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
    except:
        font = ImageFont.load_default()

    # Position in bottom-right corner
    text_bbox = draw.textbbox((0, 0), watermark_text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]

    x = img.width - text_width - 20
    y = img.height - text_height - 20

    # Semi-transparent text
    draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, 128))

    save_path = output_path or image_path
    img.save(save_path)

    return save_path

