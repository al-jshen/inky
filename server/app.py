import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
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
from pigment.logger import logger
from pigment.utils import compute_hash, take_screenshot

# Optional display support (hardware may not be available)
try:
    from pigment.display import Display

    DISPLAY_AVAILABLE = True
except ImportError:
    DISPLAY_AVAILABLE = False
    logger.warning(
        "Display hardware not available. Dashboard will only be saved to file."
    )

app = FastAPI(title="Dashboard Configuration UI")

# Create uploads directory if it doesn't exist
uploads_dir = Path(__file__).parent / "uploads"
uploads_dir.mkdir(exist_ok=True)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
templates = Jinja2Templates(directory="templates")

# Initialize display hardware if available
display: Optional[Display] = None
if DISPLAY_AVAILABLE:
    try:
        display = Display()
        logger.info("Display hardware initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize display hardware: {e}")
        display = None

# Track current state for change detection
current_html: Optional[str] = None
current_image_hash: Optional[str] = None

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
                "options": [
                    {
                        "value": "contain",
                        "label": "contain - Fit entire image, may have letterboxing",
                    },
                    {
                        "value": "cover",
                        "label": "cover - Fill space, preserve aspect ratio, may crop image",
                    },
                    {
                        "value": "fill",
                        "label": "fill - Stretch to fill space, may ignore aspect ratio",
                    },
                    {"value": "none", "label": "none - No resizing"},
                ],
                "default": "contain",
                "help": "How the image should fit within its container",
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
                "options": [
                    {"value": "crop", "label": "crop - Center and crop to exact size"},
                    {
                        "value": "pad",
                        "label": "pad - Add borders to maintain aspect ratio",
                    },
                    {
                        "value": "stretch",
                        "label": "stretch - Distort image to exact size",
                    },
                ],
                "default": "crop",
                "help": "How to resize image to target dimensions during preprocessing",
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
            {
                "name": "location",
                "type": "text",
                "label": "Location",
                "default": "Princeton",
            },
            {
                "name": "unit",
                "type": "select",
                "label": "Temperature Unit",
                "options": ["C", "F"],
                "default": "F",
            },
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


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """Handle image uploads and return the saved file path"""
    try:
        logger.info(f"📎 Starting image upload: {file.filename}")

        # Validate file type
        logger.info(f"  • Content type: {file.content_type}")
        if not file.content_type or not file.content_type.startswith("image/"):
            logger.error(f"❌ Invalid file type: {file.content_type}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Expected image, got {file.content_type}",
            )

        # Generate unique filename
        import time

        timestamp = int(time.time() * 1000)
        file_extension = os.path.splitext(file.filename)[1] or ".png"
        unique_filename = f"upload_{timestamp}{file_extension}"
        logger.info(f"  • Generated filename: {unique_filename}")

        # Save file
        file_path = uploads_dir / unique_filename
        content = await file.read()
        file_size = len(content)
        logger.info(f"  • File size: {file_size / 1024:.2f} KB")

        with open(file_path, "wb") as f:
            f.write(content)
        logger.info(f"✓ File saved to: {file_path}")

        # Return relative path that will work in the generated HTML
        relative_path = f"/uploads/{unique_filename}"

        return JSONResponse(
            content={
                "success": True,
                "file_path": relative_path,
                "absolute_path": str(file_path.absolute()),
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")


@app.post("/generate")
async def generate_dashboard(config: DashboardConfig):
    """Generate dashboard HTML from configuration"""
    try:
        logger.info("🔄 Starting dashboard generation...")

        # Validate layout
        logger.info(f"✓ Validating layout: {config.layout}")
        if config.layout not in LAYOUTS:
            raise HTTPException(
                status_code=400, detail=f"Invalid layout: {config.layout}"
            )

        layout_slots = LAYOUTS[config.layout]["slots"]

        # Validate that all slots have modules
        logger.info(f"✓ Validating modules for {len(layout_slots)} slots")
        if set(config.modules.keys()) != set(layout_slots):
            raise HTTPException(
                status_code=400,
                detail=f"Modules must match layout slots. Expected: {layout_slots}, Got: {list(config.modules.keys())}",
            )

        # Instantiate modules
        logger.info("🔨 Creating module instances...")
        modules_map = {}
        for slot, module_config in config.modules.items():
            module_type = module_config.type
            params = module_config.params
            logger.info(f"  - Creating {module_type} for slot '{slot}'")

            try:
                if module_type == "ClockModule":
                    logger.info("    → Creating ClockModule (no params)")
                    modules_map[slot] = ClockModule()

                elif module_type == "SystemStatsModule":
                    logger.info("    → Creating SystemStatsModule (no params)")
                    modules_map[slot] = SystemStatsModule()

                elif module_type == "ImageModule":
                    # Parse resize parameters
                    src = params.get("src", "")
                    fit = params.get("fit", "contain")
                    bg = params.get("bg", "#000")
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
                            logger.info(
                                f"    → ImageModule with resize: {resize_width}x{resize_height} ({resize_mode})"
                            )
                        except (ValueError, TypeError):
                            resize_width = None
                            resize_height = None
                            logger.warning("    ⚠️ Invalid resize dimensions")

                    logger.info(
                        f"    → ImageModule: src={src[:50]}{'...' if len(src) > 50 else ''}, fit={fit}, bg={bg}"
                    )

                    modules_map[slot] = ImageModule(
                        src=src,
                        fit=fit,
                        bg=bg,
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
                    title = params.get("title", "To Do")
                    logger.info(
                        f"    → ToDoListModule: title='{title}', items={len(items)}"
                    )

                    modules_map[slot] = ToDoListModule(title=title, items=items)

                elif module_type == "MarkdownTextModule":
                    markdown_text = params.get("markdown_text", "")
                    text_preview = markdown_text[:50].replace("\n", " ")
                    logger.info(
                        f"    → MarkdownTextModule: {len(markdown_text)} chars, preview='{text_preview}...'"
                    )

                    modules_map[slot] = MarkdownTextModule(markdown_text=markdown_text)

                elif module_type == "WeatherModule":
                    location = params.get("location", "Detroit")
                    unit = params.get("unit", "C")
                    logger.info(
                        f"    → WeatherModule: location='{location}', unit={unit}"
                    )

                    modules_map[slot] = WeatherModule(
                        location=location,
                        unit=unit,
                    )

                else:
                    raise HTTPException(
                        status_code=400, detail=f"Unknown module type: {module_type}"
                    )

            except Exception as e:
                logger.error(
                    f"❌ Error creating {module_type} for slot {slot}: {str(e)}"
                )
                raise HTTPException(
                    status_code=400,
                    detail=f"Error creating {module_type} for slot {slot}: {str(e)}",
                )

        # Create dashboard and render HTML
        logger.info("📝 Generating HTML dashboard...")
        dashboard = Dashboard(config.layout, modules_map)
        html_content = dashboard.render_html()
        logger.info(f"✓ HTML generated ({len(html_content)} bytes)")

        # Save to file
        output_path = Path(__file__).parent / "dashboard.html"
        logger.info(f"💾 Saving dashboard to {output_path}")
        with open(output_path, "w") as f:
            f.write(html_content)
        logger.info("✓ Dashboard saved successfully")

        # Attempt to render on hardware display
        # logger.info("🖥️  Attempting to render on hardware display...")
        display_result = await render_to_display(html_content, output_path)
        logger.info(f"✓ Display render complete: {display_result}")

        return JSONResponse(
            content={
                "success": True,
                "message": "Dashboard generated successfully!",
                "file_path": str(output_path.absolute()),
                "display_status": display_result,
            }
        )

        logger.info("✅ Dashboard generation completed successfully!")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Dashboard generation failed: {str(e)}")
        logger.exception("Full traceback:")
        raise HTTPException(
            status_code=500, detail=f"Error generating dashboard: {str(e)}"
        )


async def render_to_display(html_content: str, html_path: Path) -> dict:
    """Render dashboard HTML to hardware display with change detection."""
    global current_html, current_image_hash

    if not DISPLAY_AVAILABLE or display is None:
        logger.info("⊘ Display hardware not available, skipping")
        return {"rendered": False, "reason": "Display hardware not available"}

    try:
        # Check 1: Has HTML changed?
        if current_html is not None and current_html == html_content:
            logger.info("⊘ HTML unchanged, skipping display update")
            return {"rendered": False, "reason": "HTML content unchanged"}

        # Take screenshot of HTML
        logger.info("📸 Taking screenshot of dashboard...")
        img = take_screenshot(str(html_path.absolute()))

        if img is None:
            logger.error("❌ Failed to take screenshot")
            return {"rendered": False, "reason": "Failed to take screenshot"}
        logger.info("✓ Screenshot captured successfully")

        # Check 2: Has image changed?
        logger.info("🔍 Checking if image content has changed...")
        new_hash = compute_hash(img)
        if current_image_hash is not None and current_image_hash == new_hash:
            logger.info("⊘ Image unchanged, skipping display update")
            # Update HTML but not image since they render the same
            current_html = html_content
            return {
                "rendered": False,
                "reason": "Image content unchanged (same visual output)",
            }

        # Render to display
        logger.info("🖥️  Rendering to hardware display...")
        display.show_image(img)

        # Update state
        current_html = html_content
        current_image_hash = new_hash

        logger.info(f"✅ Successfully rendered to display (hash: {new_hash[:8]}...)")
        return {
            "rendered": True,
            "reason": "Successfully rendered to display",
            "image_hash": new_hash[:16],  # First 16 chars of hash
        }

    except Exception as e:
        logger.error(f"Error rendering to display: {e}")
        return {"rendered": False, "reason": f"Error: {str(e)}"}


@app.get("/display/status")
async def display_status():
    """Get current display status and state."""
    return {
        "available": DISPLAY_AVAILABLE,
        "initialized": display is not None,
        "has_content": current_html is not None,
        "current_hash": current_image_hash[:16] if current_image_hash else None,
    }


@app.post("/display/refresh")
async def refresh_display():
    """Manually force refresh of display with current dashboard."""
    global current_html, current_image_hash

    if not DISPLAY_AVAILABLE or display is None:
        raise HTTPException(status_code=503, detail="Display hardware not available")

    # Check if we have a dashboard to display
    dashboard_path = Path(__file__).parent / "dashboard.html"
    if not dashboard_path.exists():
        raise HTTPException(
            status_code=404,
            detail="No dashboard.html found. Generate a dashboard first.",
        )

    try:
        # Read current HTML
        with open(dashboard_path, "r") as f:
            html_content = f.read()

        # Force reset state to trigger re-render
        old_hash = current_image_hash
        current_html = None
        current_image_hash = None

        # Render to display
        result = await render_to_display(html_content, dashboard_path)

        return JSONResponse(
            content={
                "success": result["rendered"],
                "previous_hash": old_hash[:16] if old_hash else None,
                "new_hash": current_image_hash[:16] if current_image_hash else None,
                "display_status": result,
            }
        )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to refresh display: {str(e)}"
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "display_available": DISPLAY_AVAILABLE,
        "display_initialized": display is not None,
    }


@app.get("/display/clear")
async def clear_display(cycles: int = 3):
    """Clear the hardware display."""
    if not DISPLAY_AVAILABLE or display is None:
        raise HTTPException(status_code=503, detail="Display hardware not available")

    try:
        display.clear_screen(cycles=cycles)
        return JSONResponse(
            content={"success": True, "message": "Display cleared successfully"}
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to clear display: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
