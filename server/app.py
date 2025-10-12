import base64
import os
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form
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

# Create uploads directory if it doesn't exist
uploads_dir = Path(__file__).parent / "uploads"
uploads_dir.mkdir(exist_ok=True)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
templates = Jinja2Templates(directory="templates")

# Module metadata for the frontend
MODULE_INFO = {
    "ClockModule": {"name": "Clock", "params": []},
    "SystemStatsModule": {"name": "System Stats", "params": []},
    "ImageModule": {
        "name": "Image",
        "params": [
            {
                "name": "src_type",
                "type": "select",
                "label": "Image Source Type",
                "options": ["url", "upload"],
                "default": "url",
            },
            {
                "name": "src",
                "type": "text",
                "label": "Image URL or Path",
                "required": False,
            },
            {
                "name": "upload",
                "type": "file",
                "label": "Upload Image",
                "required": False,
                "accept": "image/*",
            },
            {
                "name": "fit",
                "type": "select",
                "label": "CSS Fit Mode",
                "options": ["contain", "cover", "fill"],
                "default": "contain",
            },
            {
                "name": "bg",
                "type": "text",
                "label": "Background Color",
                "default": "#000",
            },
            {
                "name": "use_resize",
                "type": "select",
                "label": "Use Advanced Resize/Crop",
                "options": ["no", "yes"],
                "default": "no",
            },
            {
                "name": "resize_width",
                "type": "text",
                "label": "Resize Width (px)",
                "required": False,
            },
            {
                "name": "resize_height",
                "type": "text",
                "label": "Resize Height (px)",
                "required": False,
            },
            {
                "name": "resize_mode",
                "type": "select",
                "label": "Resize Mode",
                "options": ["crop", "pad", "stretch"],
                "default": "crop",
            },
            {
                "name": "no_crop_width",
                "type": "select",
                "label": "No Crop Width (crop mode only)",
                "options": ["false", "true"],
                "default": "false",
            },
            {
                "name": "no_crop_height",
                "type": "select",
                "label": "No Crop Height (crop mode only)",
                "options": ["false", "true"],
                "default": "false",
            },
            {
                "name": "padding_color",
                "type": "text",
                "label": "Padding Color (hex for pad mode)",
                "default": "#000000",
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
            {"name": "location", "type": "text", "label": "Location", "default": "Detroit"},
            {"name": "unit", "type": "select", "label": "Temperature Unit", "options": ["C", "F"], "default": "C"}
        ]
    }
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


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """Handle image uploads and return the saved file path"""
    try:
        # Validate file type
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Expected image, got {file.content_type}"
            )
        
        # Generate unique filename
        import time
        timestamp = int(time.time() * 1000)
        file_extension = os.path.splitext(file.filename)[1] or ".png"
        unique_filename = f"upload_{timestamp}{file_extension}"
        
        # Save file
        file_path = uploads_dir / unique_filename
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Return relative path that will work in the generated HTML
        relative_path = f"/uploads/{unique_filename}"
        
        return JSONResponse(
            content={
                "success": True,
                "file_path": relative_path,
                "absolute_path": str(file_path.absolute())
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error uploading file: {str(e)}"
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
                    # Parse resize parameters
                    use_resize = params.get("use_resize", "no") == "yes"
                    resize_width = None
                    resize_height = None
                    resize_mode = params.get("resize_mode", "crop")
                    no_crop_width = params.get("no_crop_width", "false") == "true"
                    no_crop_height = params.get("no_crop_height", "false") == "true"
                    padding_color = params.get("padding_color", "#000000")
                    
                    if use_resize:
                        try:
                            resize_width = int(params.get("resize_width", 0))
                            resize_height = int(params.get("resize_height", 0))
                        except (ValueError, TypeError):
                            resize_width = None
                            resize_height = None
                    
                    modules_map[slot] = ImageModule(
                        src=params.get("src", ""),
                        fit=params.get("fit", "contain"),
                        bg=params.get("bg", "#000"),
                        resize_width=resize_width,
                        resize_height=resize_height,
                        resize_mode=resize_mode,
                        no_crop_width=no_crop_width,
                        no_crop_height=no_crop_height,
                        padding_color=padding_color,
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
                        location=params.get("location", "Detroit"),
                        unit=params.get("unit", "C")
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
