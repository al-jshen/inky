import base64
import datetime
import os
from abc import ABC, abstractmethod
from io import BytesIO
from pathlib import Path

import markdown
import psutil
import requests
from PIL import Image

from .utils import download_image, resize_image

LAYOUTS = {
    "2x2": {
        "grid_template": "repeat(2, 1fr) / repeat(2, 1fr)",
        "slots": ["top_left", "top_right", "bottom_left", "bottom_right"],
    },
    "left_big": {
        "grid_template": "1fr 1fr / 1fr 1fr",
        "slots": ["left", "top_right", "bottom_right"],
    },
    "top_big": {
        "grid_template": "1fr 1fr / 1fr",
        "slots": ["top", "bottom_left", "bottom_right"],
    },
    "1x2": {"grid_template": "1fr / repeat(2, 1fr)", "slots": ["left", "right"]},
    "fullscreen": {"grid_template": "1fr / 1fr", "slots": ["main"]},
}


class Dashboard:
    def __init__(self, layout_name, modules_map):
        if layout_name not in LAYOUTS:
            raise ValueError(f"Unknown layout: {layout_name}")
        if len(modules_map) != len(LAYOUTS[layout_name]["slots"]):
            raise ValueError("Number of modules must match layout slots")

        self.layout = LAYOUTS[layout_name]
        self.modules_map = modules_map

    def render_html(self):
        grid_css = self.layout["grid_template"]
        slots = self.layout["slots"]
        layout_name = list(LAYOUTS.keys())[list(LAYOUTS.values()).index(self.layout)]

        module_html = ""
        for slot_id in slots:
            module = self.modules_map.get(slot_id)
            module_html += f'<div class="slot slot-{slot_id}">{module.render()}</div>'

        return f"""
        <html>
        <head>
            <style>
                * {{
                    box-sizing: border-box;
                }}
                body {{
                    margin: 0;
                    padding: 0;
                    background-color: #f5f5f5;
                    width: 800px;
                    height: 480px;
                    overflow: hidden;
                    display: grid;
                    grid-template: {grid_css};
                    gap: 2px;
                }}
                .slot {{
                    background-color: #f5f5f5;
                    color: black;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    overflow: hidden;
                    position: relative;
                }}
                .slot > * {{
                    max-width: 100%;
                    max-height: 100%;
                    overflow: hidden;
                    word-wrap: break-word;
                    overflow-wrap: break-word;
                }}
                /* Make left slot span both rows in left_big layout */
                .slot-left {{
                    grid-row: 1 / 3;
                }}
            </style>
        </head>
        <body>
            {module_html}
        </body>
        </html>
        """


class Module(ABC):
    @abstractmethod
    def render(self):
        """Returns HTML string for this module."""
        pass


class ClockModule(Module):
    def render(self):
        now = datetime.datetime.now().strftime("%H:%M:%S")
        return f"""
        <div class="module" style="width:100%; height:100%; display:flex; align-items:center; justify-content:center;">
            <h1 style="font-size:72px; text-align:center; font-weight:bold; margin:0; padding:10px;">{now}</h1>
        </div>
        """


class SystemStatsModule(Module):
    def render(self):
        cpu = psutil.cpu_percent()
        mem = psutil.virtual_memory().percent
        return f"""
        <div style="width:100%; height:100%; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:36px; line-height:1.5; padding:10px; font-weight:bold;">
            <div style="margin-bottom:8px;"><strong>CPU:</strong> {cpu}%</div>
            <div><strong>RAM:</strong> {mem}%</div>
        </div>
        """


class ImageModule(Module):
    def __init__(
        self,
        src,
        fit="contain",
        bg="#000",
        resize_width=None,
        resize_height=None,
        resize_mode=None,
        no_crop_width=False,
        no_crop_height=False,
        padding_color=None,
    ):
        """
        src: path to image file or URL
        fit: CSS object-fit mode: "contain", "cover", "fill", etc.
        bg: background color behind the image
        resize_width: optional target width for preprocessing
        resize_height: optional target height for preprocessing
        resize_mode: "crop", "pad", or "stretch" (only used if resize dimensions provided)
        no_crop_width: prevent horizontal cropping in crop mode
        no_crop_height: prevent vertical cropping in crop mode
        padding_color: RGB tuple or hex string for padding (default: black)
        """
        # Validate image source
        if not src.startswith("http") and not src.startswith("/uploads/"):
            # For local file paths, check if they exist
            if not os.path.exists(src):
                raise ValueError(f"Image not found: {src}")

        self.original_src = src
        self.fit = fit
        self.bg = bg
        self.resize_width = resize_width
        self.resize_height = resize_height
        self.resize_mode = resize_mode or "crop"
        self.no_crop_width = no_crop_width
        self.no_crop_height = no_crop_height

        # Parse padding color
        if padding_color:
            if isinstance(padding_color, str):
                # Convert hex to RGB
                padding_color = padding_color.lstrip("#")
                self.padding_color = tuple(
                    int(padding_color[i : i + 2], 16) for i in (0, 2, 4)
                )
            else:
                self.padding_color = padding_color
        else:
            self.padding_color = (0, 0, 0)

        # Process image if resize parameters are provided
        self.src = self._preprocess_image()

    def _preprocess_image(self):
        """Preprocess image with resize_image if parameters are provided."""
        # If no resize dimensions specified, return original source
        if not self.resize_width or not self.resize_height:
            return self.original_src

        try:
            # Load image
            if self.original_src.startswith("http"):
                img = download_image(self.original_src)
                if img is None:
                    return self.original_src
            elif self.original_src.startswith("/uploads/"):
                # Convert web path to file system path
                # Assumes we're running from server directory
                file_path = (
                    Path(__file__).parent.parent
                    / "server"
                    / self.original_src.lstrip("/")
                )
                img = Image.open(file_path)
            else:
                img = Image.open(self.original_src)

            # Resize image
            target_size = (int(self.resize_width), int(self.resize_height))
            processed_img = resize_image(
                img,
                target_size,
                mode=self.resize_mode,
                no_crop_width=self.no_crop_width,
                no_crop_height=self.no_crop_height,
                padding_color=self.padding_color,
            )

            # Convert to base64 data URL for embedding
            buffered = BytesIO()
            processed_img.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            return f"data:image/png;base64,{img_str}"

        except Exception as e:
            # If preprocessing fails, return original source
            import logging

            logging.warning(f"Failed to preprocess image: {e}")
            return self.original_src

    def render(self):
        return f"""
        <div style="width:100%;height:100%;background:{self.bg};display:flex;align-items:center;justify-content:center;">
            <img src="{self.src}" style="max-width:100%;max-height:100%;object-fit:{self.fit};"/>
        </div>
        """


class ToDoListModule(Module):
    def __init__(self, title="To Do", items=None):
        """
        items: list of task strings
        """
        self.title = title
        self.items = items or []

    def render(self):
        list_items = ""
        for task in self.items:
            list_items += f"<div style='margin-bottom:6px;'>• {task}</div>"

        return f"""
        <div style="width:100%; height:100%; overflow:auto; font-family:sans-serif; padding:15px; font-weight:bold;">
            <div style="font-size:32px; font-weight:bold; margin-bottom:12px;">
                {self.title}
            </div>
            <div style="font-size:26px; line-height:1.5; font-weight:bold;">
                {list_items}
            </div>
        </div>
        """


class MarkdownTextModule(Module):
    def __init__(self, markdown_text):
        self.text = markdown_text

    def render(self):
        html = markdown.markdown(self.text)
        return f"""
        <div style="width:100%; height:100%; overflow:auto; font-family:sans-serif; padding:15px; font-size:24px; line-height:1.6; font-weight:bold;">
            <style scoped>
                h1 {{ font-size: 36px; margin: 8px 0; font-weight: bold; }}
                h2 {{ font-size: 32px; margin: 8px 0; font-weight: bold; }}
                h3 {{ font-size: 28px; margin: 8px 0; font-weight: bold; }}
                p {{ font-size: 24px; margin: 6px 0; word-wrap: break-word; font-weight: bold; }}
                li {{ font-size: 24px; margin: 4px 0; word-wrap: break-word; font-weight: bold; }}
                code {{ font-size: 22px; word-wrap: break-word; font-weight: bold; }}
            </style>
            {html}
        </div>
        """


class WeatherModule(Module):
    """
    Weather module fetching data from wttr.in.
    Example URL: https://wttr.in/Princeton?format=j1
    """

    def __init__(self, location="Princeton", unit="F"):
        self.location = location
        self.unit = unit.upper()  # "C" or "F"
        self.temp = None
        self.feels_like = None
        self.condition = None
        self.humidity = None
        self.uv_index = None
        self.cloud_cover = None

    def fetch_weather(self):
        try:
            url = f"https://wttr.in/{self.location}?format=j1"
            resp = requests.get(url, timeout=5)
            data = resp.json()
            # current_condition is a list of dicts
            current = data.get("current_condition", [{}])[0]

            # Get temperature in the selected unit
            if self.unit == "F":
                self.temp = current.get("temp_F", "N/A")
                self.feels_like = current.get("FeelsLikeF", "N/A")
            else:
                self.temp = current.get("temp_C", "N/A")
                self.feels_like = current.get("FeelsLikeC", "N/A")

            self.condition = current.get("weatherDesc", [{}])[0].get("value", "N/A")
            self.humidity = current.get("humidity", "N/A")
            self.uv_index = current.get("uvIndex", "N/A")
            self.cloud_cover = current.get("cloudcover", "N/A")
        except Exception as e:
            self.temp = "N/A"
            self.feels_like = "N/A"
            self.condition = f"Error: {e}"
            self.humidity = "N/A"
            self.uv_index = "N/A"
            self.cloud_cover = "N/A"

    def render(self):
        self.fetch_weather()
        unit_symbol = "°F" if self.unit == "F" else "°C"

        html = f"""
        <div style="width:100%; height:100%; overflow:auto; display:flex;align-items:center;flex-direction:column;font-family:sans-serif;padding:15px; font-weight:bold;">
            <h3 style="margin:0 0 10px 0; font-size:32px; text-align:center; font-weight:bold;">{self.location}</h3>
            <div style="font-size:48px;font-weight:bold;margin:8px 0;">{self.temp}{unit_symbol}</div>
            <div style="font-size:22px;color:#333;margin-bottom:12px;font-weight:bold;">Feels like {self.feels_like}{unit_symbol}</div>
            <div style="font-size:26px;margin-bottom:10px;text-align:center;font-weight:bold;">{self.condition}</div>
            <div style="font-size:20px;color:#333;line-height:1.8;text-align:center;font-weight:bold;">
                <div style="margin:4px 0;">Humidity: {self.humidity}%</div>
                <div style="margin:4px 0;">UV Index: {self.uv_index}</div>
                <div style="margin:4px 0;">Cloud Cover: {self.cloud_cover}%</div>
            </div>
        </div>
        """
        return html
