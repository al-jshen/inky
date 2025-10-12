from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from pigment.dashboard import (
    LAYOUTS,
    ClockModule,
    Dashboard,
    ImageModule,
    MarkdownTextModule,
    SystemStatsModule,
    ToDoListModule,
    WeatherModule,
)

app = FastAPI(title="Dashboard Configuration UI")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Module metadata for the frontend
MODULE_INFO = {
    "ClockModule": {"name": "Clock", "params": []},
    "SystemStatsModule": {"name": "System Stats", "params": []},
    "ImageModule": {
        "name": "Image",
        "params": [
            {
                "name": "src",
                "type": "text",
                "label": "Image URL or Path",
                "required": True,
            },
            {
                "name": "fit",
                "type": "select",
                "label": "Fit Mode",
                "options": ["contain", "cover", "fill"],
                "default": "contain",
            },
            {
                "name": "bg",
                "type": "text",
                "label": "Background Color",
                "default": "#000",
            },
        ],
    },
    "ToDoListModule": {
        "name": "To-Do List",
        "params": [
            {"name": "title", "type": "text", "label": "Title", "default": "To Do"},
            {
                "name": "items",
                "type": "textarea",
                "label": "Items (one per line)",
                "required": True,
            },
        ],
    },
    "MarkdownTextModule": {
        "name": "Markdown Text",
        "params": [
            {
                "name": "markdown_text",
                "type": "textarea",
                "label": "Markdown Content",
                "required": True,
            }
        ],
    },
    "WeatherModule": {
        "name": "Weather",
        "params": [
            {
                "name": "location",
                "type": "text",
                "label": "Location",
                "default": "Detroit",
            }
        ],
    },
}


class ModuleConfig(BaseModel):
    type: str
    params: Dict[str, Any]


class DashboardConfig(BaseModel):
    layout: str
    modules: Dict[str, ModuleConfig]


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Render the dashboard configuration UI"""
    return templates.TemplateResponse(
        "index.html", {"request": request, "layouts": LAYOUTS, "modules": MODULE_INFO}
    )


@app.post("/generate")
async def generate_dashboard(config: DashboardConfig):
    """Generate dashboard HTML from configuration"""
    try:
        # Validate layout
        if config.layout not in LAYOUTS:
            raise HTTPException(
                status_code=400, detail=f"Invalid layout: {config.layout}"
            )

        layout_slots = LAYOUTS[config.layout]["slots"]

        # Validate that all slots have modules
        if set(config.modules.keys()) != set(layout_slots):
            raise HTTPException(
                status_code=400,
                detail=f"Modules must match layout slots. Expected: {layout_slots}, Got: {list(config.modules.keys())}",
            )

        # Instantiate modules
        modules_map = {}
        for slot, module_config in config.modules.items():
            module_type = module_config.type
            params = module_config.params

            try:
                if module_type == "ClockModule":
                    modules_map[slot] = ClockModule()

                elif module_type == "SystemStatsModule":
                    modules_map[slot] = SystemStatsModule()

                elif module_type == "ImageModule":
                    modules_map[slot] = ImageModule(
                        src=params.get("src", ""),
                        fit=params.get("fit", "contain"),
                        bg=params.get("bg", "#000"),
                    )

                elif module_type == "ToDoListModule":
                    # Parse items from textarea (newline-separated)
                    items_text = params.get("items", "")
                    items = [
                        line.strip() for line in items_text.split("\n") if line.strip()
                    ]
                    modules_map[slot] = ToDoListModule(
                        title=params.get("title", "To Do"), items=items
                    )

                elif module_type == "MarkdownTextModule":
                    modules_map[slot] = MarkdownTextModule(
                        markdown_text=params.get("markdown_text", "")
                    )

                elif module_type == "WeatherModule":
                    modules_map[slot] = WeatherModule(
                        location=params.get("location", "Detroit")
                    )

                else:
                    raise HTTPException(
                        status_code=400, detail=f"Unknown module type: {module_type}"
                    )

            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Error creating {module_type} for slot {slot}: {str(e)}",
                )

        # Create dashboard and render HTML
        dashboard = Dashboard(config.layout, modules_map)
        html_content = dashboard.render_html()

        # Save to file
        output_path = Path(__file__).parent / "dashboard.html"
        with open(output_path, "w") as f:
            f.write(html_content)

        return JSONResponse(
            content={
                "success": True,
                "message": "Dashboard generated successfully!",
                "file_path": str(output_path.absolute()),
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating dashboard: {str(e)}"
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
