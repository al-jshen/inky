# Pigment

A modular dashboard framework for creating custom information displays, powering Inky and other e-ink displays!

## Overview

Pigment is a flexible dashboard system that allows you to create beautiful, customizable dashboards with various layouts and modules. It includes a FastAPI-based configuration server with a web UI for easy dashboard creation and management.

## Features

- **Interactive Configuration UI**: Web-based interface to select layouts and configure modules
- **Dynamic Form Generation**: Automatically generates appropriate input fields based on selected modules
- **Multiple Layout Options**: Support for 2x2, left_big, top_big, 1x2, and fullscreen layouts
- **Hardware Display Integration**: Automatic rendering to e-ink/display hardware (optional)
- **Smart Change Detection**: Only updates hardware display when content actually changes
- **Rich Module Library**: 
  - Clock Module (displays current time)
  - System Stats Module (CPU and RAM usage)
  - Image Module (display images with custom fit modes and preprocessing)
  - To-Do List Module (customizable task lists)
  - Markdown Text Module (render markdown content)
  - Weather Module (fetch and display weather data with detailed metrics)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd pigment
```

2. Navigate to the server directory:
```bash
cd server
```

3. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Starting the Server

Run the FastAPI server using uvicorn:

```bash
cd server
uvicorn app:app --reload
```

Or alternatively:

```bash
python app.py
```

The server will start on `http://localhost:8000`

### Configuring a Dashboard

1. Open your web browser and navigate to `http://localhost:8000`
2. Select a layout from the dropdown menu (e.g., "2x2", "left_big", etc.)
3. For each slot that appears, select a module type
4. Fill in any required parameters for the selected modules:
   - **ImageModule**: Provide image URL/path, fit mode, and background color
   - **ToDoListModule**: Enter a title and list items (one per line)
   - **MarkdownTextModule**: Enter markdown content
   - **WeatherModule**: Specify a location (default: Detroit)
   - **ClockModule** and **SystemStatsModule** require no parameters
5. Click "Generate Dashboard"
6. The generated HTML file will be saved to `server/dashboard.html`

### Viewing the Generated Dashboard

After generation, you can open the `dashboard.html` file in any web browser to view your custom dashboard.

## API Endpoints

### `GET /`
Serves the dashboard configuration UI.

### `POST /upload`
Handles image file uploads.

**Request:** Multipart form data with an image file

**Response:**
```json
{
  "success": true,
  "file_path": "/uploads/upload_1234567890.png",
  "absolute_path": "/Users/js5013/programs/pigment/server/uploads/upload_1234567890.png"
}
```

### `POST /generate`
Generates a dashboard HTML file based on the provided configuration.

**Request Body:**
```json
{
  "layout": "2x2",
  "modules": {
    "top_left": {
      "type": "ClockModule",
      "params": {}
    },
    "top_right": {
      "type": "WeatherModule",
      "params": {
        "location": "New York"
      }
    },
    "bottom_left": {
      "type": "SystemStatsModule",
      "params": {}
    },
    "bottom_right": {
      "type": "ToDoListModule",
      "params": {
        "title": "My Tasks",
        "items": "Task 1\\nTask 2\\nTask 3"
      }
    }
  }
}
```

**Response:**
```json
{
  "success": true,
  "message": "Dashboard generated successfully!",
  "file_path": "/Users/js5013/programs/pigment/server/dashboard.html"
}
```

### `GET /display/status`
Get current display hardware status.

**Response:**
```json
{
  "available": true,
  "initialized": true,
  "has_content": true,
  "current_hash": "a3f5b8c1d2e4f6a7"
}
```

### `POST /display/refresh`
Manually force refresh of display hardware with current dashboard.

**Response:**
```json
{
  "success": true,
  "previous_hash": "a3f5b8c1d2e4f6a7",
  "new_hash": "b4f6c9d2e5a7f8b9",
  "display_status": {
    "rendered": true,
    "reason": "Successfully rendered to display",
    "image_hash": "b4f6c9d2e5a7f8b9"
  }
}
```

### `GET /health`
Health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "display_available": true,
  "display_initialized": true
}
```

## Project Structure

```
pigment/
├── server/
│   ├── app.py                 # FastAPI application
│   ├── requirements.txt       # Python dependencies
│   ├── README.md             # Server-specific documentation
│   ├── .gitignore            # Git ignore file
│   ├── templates/
│   │   └── index.html        # Configuration UI template
│   ├── static/
│   │   └── style.css         # Optional CSS styles
│   ├── uploads/              # Uploaded image files (auto-created, git-ignored)
│   └── dashboard.html        # Generated dashboard output
└── README.md                 # This file
```

## Module Parameters

### ClockModule
No parameters required.

### SystemStatsModule
No parameters required.

### ImageModule

**Basic Parameters:**
- `src_type` (required): Image source type - "url" or "upload" (default: "url")
- `src` (conditional): Image URL or file path (required if src_type is "url")
- `upload` (conditional): Image file upload (required if src_type is "upload")
- `fit` (optional): CSS object-fit mode (contain/cover/fill, default: contain)
- `bg` (optional): Background color (default: #000)

**Advanced Resize/Crop Parameters:**
- `use_resize`: Enable advanced image preprocessing ("yes" or "no", default: "no")
- `resize_width`: Target width in pixels (required if use_resize is "yes")
- `resize_height`: Target height in pixels (required if use_resize is "yes")
- `resize_mode`: Resize strategy:
  - **crop**: Fill target size by cropping excess (maintains aspect ratio)
  - **pad**: Fit inside target and pad remaining space (maintains aspect ratio)
  - **stretch**: Ignore aspect ratio, resize exactly to target dimensions
- `no_crop_width`: Prevent horizontal cropping ("true" or "false", crop mode only)
- `no_crop_height`: Prevent vertical cropping ("true" or "false", crop mode only)
- `padding_color`: Hex color for padding in pad mode (default: #000000)

**Image Sources:**
1. **URL/Path**: Enter a direct URL or file path to an image
2. **Upload**: Upload an image file from your computer (automatically saved to the `uploads/` directory)

**Image Processing:**
When advanced resize is enabled, images are preprocessed using the `resize_image` utility:
- Downloaded/loaded from source
- Resized according to specified mode and dimensions
- Embedded as base64 data URL in the generated HTML
- No external files needed for resized images

### ToDoListModule
- `title` (optional): List title (default: "To Do")
- `items` (required): Newline-separated list of task items

### MarkdownTextModule
- `markdown_text` (required): Markdown formatted text content

### WeatherModule
- `location` (optional): Location name (default: "Detroit")
- `unit` (optional): Temperature unit - "C" for Celsius or "F" for Fahrenheit (default: "C")

Displays:
- Current temperature and feels-like temperature
- Weather condition with icon
- Humidity percentage
- UV Index
- Cloud cover percentage

## Development

To run in development mode with auto-reload:

```bash
cd server
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

## Hardware Display Integration

The server includes optional integration with e-ink/display hardware via the `Display` class. When hardware is available, dashboards are automatically rendered to the physical display.

### Requirements

- Compatible display hardware (e.g., Inky impression)
- `inky` Python library installed
- `chromium-headless-shell` for taking screenshots

### How It Works

1. **Automatic Detection**: Server attempts to initialize display hardware on startup
2. **Dashboard Generation**: When you generate a dashboard via the UI
3. **Change Detection (HTML)**: Compares new HTML with previously displayed HTML
   - If identical, skips rendering (saves time)
4. **Screenshot Generation**: Converts HTML to PNG using `take_screenshot()`
5. **Change Detection (Image)**: Compares image hash with previous hash using `compute_hash()`
   - If visually identical, skips rendering (saves display cycles)
6. **Hardware Rendering**: Only updates display if content actually changed

### Smart Change Detection

The system performs **two levels of change detection** to minimize unnecessary display updates:

#### Level 1: HTML Comparison
```python
if current_html == new_html:
    return "HTML unchanged, skipping"
```
- Fastest check (string comparison)
- Catches exact duplicates immediately
- Example: Regenerating same config twice

#### Level 2: Image Hash Comparison
```python
image_hash = compute_hash(screenshot)
if current_hash == image_hash:
    return "Visual output unchanged, skipping"
```
- Catches visually identical outputs
- Example: Clock showing same time, weather unchanged
- Uses SHA-256 hash of image bytes

### Benefits

✅ **Efficient**: Only renders when content actually changes  
✅ **Fast**: HTML comparison is instant  
✅ **Reliable**: Image hash catches subtle differences  
✅ **Hardware-friendly**: Minimizes e-ink refresh cycles  
✅ **Graceful Degradation**: Works without hardware (file-only mode)

### Display Status

Check hardware status:
```bash
curl http://localhost:8000/display/status
```

Response:
```json
{
  "available": true,
  "initialized": true,
  "has_content": true,
  "current_hash": "a3f5b8c1d2e4f6a7"
}
```

### Manual Refresh

Force display update:
```bash
curl -X POST http://localhost:8000/display/refresh
```

This resets change detection and forces a re-render of the current dashboard.

### Response Messages

When generating dashboards, the response includes display status:

**Success (rendered):**
```
Dashboard generated successfully!
File saved to: /path/to/dashboard.html
🖥️ Display: Rendered successfully!
Image hash: b4f6c9d2e5a7f8b9
```

**Success (skipped - unchanged):**
```
Dashboard generated successfully!
File saved to: /path/to/dashboard.html
🖥️ Display: HTML content unchanged
```

**Success (skipped - same visual):**
```
Dashboard generated successfully!
File saved to: /path/to/dashboard.html
🖥️ Display: Image content unchanged (same visual output)
```

**No Hardware:**
```
Dashboard generated successfully!
File saved to: /path/to/dashboard.html
🖥️ Display: Display hardware not available
```

### Without Hardware

The server works perfectly fine without display hardware:
- Dashboards are still generated and saved to `dashboard.html`
- Screenshot can still be taken (requires `chromium-headless-shell`)
- Display-specific features gracefully disabled
- All other functionality remains available

## Troubleshooting

### Module Import Errors
If you encounter import errors, ensure you're running the server from the `server/` directory and that the parent `pigment` package is accessible.

### Static Files Not Loading
Make sure the `static/` directory exists and contains `style.css`.

### Weather Module Not Working
The Weather Module requires an active internet connection to fetch data from wttr.in. Check your network connection if weather data fails to load.

## License

This project is part of the Pigment dashboard framework.
