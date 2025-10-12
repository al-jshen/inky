from abc import ABC, abstractmethod
import datetime
import psutil
import os
import markdown
import requests


LAYOUTS = {
    "2x2": {
        "grid_template": "repeat(2, 1fr) / repeat(2, 1fr)",
        "slots": ["top_left", "top_right", "bottom_left", "bottom_right"]
    },
    "left_big": {
        "grid_template": "repeat(2, 1fr) / 2fr 1fr",
        "slots": ["left", "top_right", "bottom_right"]
    },
    "top_big": {
        "grid_template": "1fr 1fr / 1fr",
        "slots": ["top", "bottom_left", "bottom_right"]
    },
    "1x2": {
        "grid_template": "1fr / repeat(2, 1fr)",
        "slots": ["left", "right"]
    },
    "fullscreen": {
        "grid_template": "1fr / 1fr",
        "slots": ["main"]
    }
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

        module_html = ""
        for slot_id in slots:
            module = self.modules_map.get(slot_id)
            module_html += f'<div class="slot">{module.render()}</div>'

        return f"""
        <html>
        <head>
            <style>
                body {{
                    margin: 0;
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
        <div class="module">
            <h1 style="font-size:48px; text-align:center;">{now}</h1>
        </div>
        """

class SystemStatsModule(Module):
    def render(self):
        cpu = psutil.cpu_percent()
        mem = psutil.virtual_memory().percent
        return f"""
        <div style="text-align:center; font-size:24px;">
            <div>CPU: {cpu}%</div>
            <div>RAM: {mem}%</div>
        </div>
        """


class ImageModule(Module):
    def __init__(self, src, fit="contain", bg="#000"):
        """
        src: path to image file or URL
        fit: CSS object-fit mode: "contain", "cover", "fill", etc.
        bg: background color behind the image
        """
        if not src.startswith("http") and not os.path.exists(src):
            raise ValueError(f"Image not found: {src}")
        self.src = src
        self.fit = fit
        self.bg = bg

    def render(self):
        return f"""
        <div style="width:100%;height:100%;background:{self.bg};display:flex;align-items:center;justify-content:center;">
            <img src="{self.src}" style="max-width:100%;max-height:100%;object-fit:{self.fit};"/>
        </div>
        """

class ToDoListModule(Module):
    def __init__(self, title="To Do", items=None, checked=None):
        """
        items: list of task strings
        checked: list of booleans same length as items
        """
        self.title = title
        self.items = items or []
        self.checked = checked or [False] * len(self.items)

    def render(self):
        list_items = ""
        for task, is_checked in zip(self.items, self.checked):
            status = "✅" if is_checked else "⬜"
            list_items += f"<div>{status} {task}</div>"

        return f"""
        <div style="font-family:sans-serif; padding:10px;">
            <div style="font-size:20px; font-weight:bold; margin-bottom:8px;">
                {self.title}
            </div>
            <div style="font-size:18px; line-height:1.4;">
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
        <div style="font-family:sans-serif; padding:10px; overflow:auto;">
            {html}
        </div>
        """


class WeatherModule(BaseModule):
    """
    Weather module fetching data from wttr.in.
    Example URL: http://wttr.in/Detroit?format=j1
    """
    def __init__(self, location="Detroit"):
        self.location = location
        self.temp_c = None
        self.condition = None
        self.icon = None

    def fetch_weather(self):
        try:
            url = f"https://wttr.in/{self.location}?format=j1"
            resp = requests.get(url, timeout=5)
            data = resp.json()
            # current_condition is a list of dicts
            current = data.get("current_condition", [{}])[0]
            self.temp_c = current.get("temp_C", "N/A")
            self.condition = current.get("weatherDesc", [{}])[0].get("value", "N/A")
            self.icon = current.get("weatherIconUrl", [{}])[0].get("value", "")
        except Exception as e:
            self.temp_c = "N/A"
            self.condition = f"Error: {e}"
            self.icon = ""

    def render_html(self):
        self.fetch_weather()
        icon_html = f'<img src="{self.icon}" alt="{self.condition}" style="height:48px">' if self.icon else ""
        html = f"""
        <div style="display:flex;align-items:center;flex-direction:column;font-family:sans-serif;">
            <h3>Weather in {self.location}</h3>
            {icon_html}
            <p>{self.temp_c} °C — {self.condition}</p>
        </div>
        """
        return html
