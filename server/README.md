# Dashboard Configuration Server

A FastAPI web application for configuring and generating custom dashboard HTML files using the Pigment dashboard framework.

## Features

- **Interactive Configuration UI**: Web-based interface to select layouts and configure modules
- **Dynamic Form Generation**: Automatically generates appropriate input fields based on selected modules
- **Multiple Layout Options**: Support for 2x2, left_big, top_big, 1x2, and fullscreen layouts
- **Rich Module Library**: 
  - Clock Module (displays current time)
  - System Stats Module (CPU and RAM usage)
  - Image Module (display images with custom fit modes)
  - To-Do List Module (customizable task lists)
  - Markdown Text Module (render markdown content)
  - Weather Module (fetch and display weather data)

## Installation

1. Navigate to the server directory:
```bash
cd /Users/js5013/programs/pigment/server
```

2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Starting the Server

Run the FastAPI server using uvicorn:

```bash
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

### `GET /health`
Health check endpoint.

## Project Structure

```
server/
├── app.py                 # FastAPI application
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── templates/
│   └── index.html        # Configuration UI template
├── static/
│   └── style.css         # Optional CSS styles
└── dashboard.html        # Generated dashboard output
```

## Module Parameters

### ClockModule
No parameters required.

### SystemStatsModule
No parameters required.

### ImageModule
- `src` (required): Image URL or file path
- `fit` (optional): CSS object-fit mode (contain/cover/fill, default: contain)
- `bg` (optional): Background color (default: #000)

### ToDoListModule
- `title` (optional): List title (default: "To Do")
- `items` (required): Newline-separated list of task items

### MarkdownTextModule
- `markdown_text` (required): Markdown formatted text content

### WeatherModule
- `location` (optional): Location name (default: "Detroit")

## Development

To run in development mode with auto-reload:

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

## Troubleshooting

### Module Import Errors
If you encounter import errors, ensure you're running the server from the `server/` directory and that the parent `pigment` package is accessible.

### Static Files Not Loading
Make sure the `static/` directory exists and contains `style.css`.

### Weather Module Not Working
The Weather Module requires an active internet connection to fetch data from wttr.in. Check your network connection if weather data fails to load.

## License

This project is part of the Pigment dashboard framework.
