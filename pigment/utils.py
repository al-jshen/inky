from PIL import Image, ImageEnhance
from io import BytesIO
import subprocess
import requests
import logging
import os
import hashlib
import tempfile

logger = logging.getLogger(__name__)


def download_image(image_url: str):
    response = requests.get(image_url)
    img = None
    if 200 <= response.status_code < 300 or response.status_code == 304:
        img = Image.open(BytesIO(response.content))
    else:
        logger.error(f"Received non-200 response from {image_url}: status_code: {response.status_code}")
    return img


def compute_hash(image: Image):
    """Compute SHA-256 hash of an image."""
    image = image.convert("RGB")
    img_bytes = image.tobytes()
    return hashlib.sha256(img_bytes).hexdigest()


def enhance_image(image: Image, brightness: float = 1.0, contrast: float = 1.0, saturation: float = 1.0, sharpness: float = 1.0):
    image = ImageEnhance.Brightness(image).enhance(brightness)
    image = ImageEnhance.Contrast(image).enhance(contrast)
    image = ImageEnhance.Color(image).enhance(saturation)
    image = ImageEnhance.Sharpness(image).enhance(sharpness)
    return image


def resize_image(
    image,
    size,
    mode="crop",
    no_crop_width=False,
    no_crop_height=False,
    padding_color=(0, 0, 0),
    method=Image.LANCZOS
):
    """
    Resize an image to EXACTLY the target size.

    Parameters
    ----------
    image : PIL.Image
        Input image.
    size : (int, int)
        Output size (width, height).
    mode : str
        One of:
            - "crop": Fill target size by cropping excess
            - "pad": Fit inside target and pad remaining space
            - "stretch": Ignore aspect ratio, resize exactly
    no_crop_width : bool
        Prevent cropping left/right (crop only top/bottom). Only valid in crop mode.
    no_crop_height : bool
        Prevent cropping top/bottom (crop only left/right). Only valid in crop mode.
    padding_color : (int, int, int)
        RGB color to use for padding in pad mode.
    method : Image resampling method
        Typically Image.LANCZOS for high quality.
    """

    target_w, target_h = map(int, size)
    img_w, img_h = image.size
    img_ratio = img_w / img_h
    target_ratio = target_w / target_h

    # ===== STRETCH MODE =====
    if mode == "stretch":
        return image.resize((target_w, target_h), method)

    # ===== CROP MODE =====
    if mode == "crop":
        if no_crop_width and no_crop_height:
            raise ValueError("Cannot set both no_crop_width and no_crop_height.")

        if img_ratio > target_ratio:  # Image too wide
            new_w = int(img_h * target_ratio)
            x_offset = 0 if no_crop_width else (img_w - new_w) // 2
            image = image.crop((x_offset, 0, x_offset + new_w, img_h))
        else:  # Image too tall
            new_h = int(img_w / target_ratio)
            y_offset = 0 if no_crop_height else (img_h - new_h) // 2
            image = image.crop((0, y_offset, img_w, y_offset + new_h))

        return image.resize((target_w, target_h), method)

    # ===== PAD MODE =====
    if mode == "pad":
        # Resize while keeping aspect ratio
        if img_ratio > target_ratio:  # Too wide → fit width
            new_w = target_w
            new_h = int(target_w / img_ratio)
        else:  # Too tall → fit height
            new_h = target_h
            new_w = int(target_h * img_ratio)

        resized = image.resize((new_w, new_h), method)
        padded = Image.new("RGB", (target_w, target_h), padding_color)
        x_offset = (target_w - new_w) // 2
        y_offset = (target_h - new_h) // 2
        padded.paste(resized, (x_offset, y_offset))
        return padded

    raise ValueError(f"Unknown mode: {mode}")


def take_screenshot(target, dimensions=(800, 480), timeout_ms=None):
    image = None
    try:
        # Create a temporary output file for the screenshot
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as img_file:
            img_file_path = img_file.name

        command = [
            "chromium-headless-shell",
            target,
            "--headless=old",
            f"--screenshot={img_file_path}",
            f"--window-size={dimensions[0]},{dimensions[1]}",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--use-gl=swiftshader",
            "--hide-scrollbars",
            "--in-process-gpu",
            "--js-flags=--jitless",
            "--disable-zero-copy",
            "--disable-gpu-memory-buffer-compositor-resources",
            "--disable-extensions",
            "--disable-plugins",
            "--mute-audio",
            "--no-sandbox"
        ]
        if timeout_ms:
            command.append(f"--timeout={timeout_ms}")
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # Check if the process failed or the output file is missing
        if result.returncode != 0 or not os.path.exists(img_file_path):
            logger.error("Failed to take screenshot:")
            logger.error(result.stderr.decode('utf-8'))
            return None

        # Load the image using PIL
        with Image.open(img_file_path) as img:
            image = img.copy()

        # Remove image files
        os.remove(img_file_path)

    except Exception as e:
        logger.error(f"Failed to take screenshot: {str(e)}")

    return image


def write_html(html, filename):
    with open(filename, "w") as f:
        f.write(html)
