# Media metadata analyzer and editor

[![Python](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)

A desktop application for viewing, analyzing, and editing image and video metadata with an intuitive graphical interface. Supports multiple image and video formats and provides three different metadata visualization modes.

## 🌟 Features

- **Multi-format Support**: Work with JPEG, PNG, TIFF, BMP, GIF and a range of video formats (MP4, MKV, AVI, MOV, WebM, etc.)
- **Three Metadata Views**:
  - **Hex View**: Raw byte-level inspection of file content
  - **Pretty View**: Hierarchical tree display of structured metadata
  - **Edit View**: JSON-based editor for easy metadata modification
- **EXIF Editing**: Modify image EXIF tags including:
  - Artist, Copyright, and Description
  - Date/Time information
  - GPS coordinates
  - Lens and camera information
- **Dark Mode Support**: Comfortable viewing in low-light environments
- **Adjustable Font Sizes**: Customize text display (Small, Medium, Large)
 - **User-Friendly GUI**: Built with Tkinter for cross-platform compatibility
 - **Video support (read + write)**: Uses `ffprobe` to read video metadata and `ffmpeg` to write metadata (remuxing with `-c copy`).

## 📋 Prerequisites

- **Python 3.7** or higher
- **pip** (Python package manager)
 - **Tkinter** (usually included with Python; on Linux, install via OS package manager)
 - **FFmpeg / ffprobe** (required for video metadata read/write). See installation notes below.

## 📦 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/archibald-carrion/Media-metadata-analyzer-and-editor.git
cd Media-metadata-analyzer-and-editor
```

### 2. Install Dependencies

```bash
pip install Pillow piexif
```

### Dependency Details

| Package | Version | Purpose |
|---------|---------|---------|
| Pillow | 11.3.0 | Image processing and format support |
| piexif | 1.1.3 | EXIF data reading and writing |

Note: `ffmpeg` / `ffprobe` are not Python packages and must be installed on your system (see below).

## 🚀 How to Run

### Launch the Application

```bash
# From the repository root directory
python src/metadata_editor.py
```

Or on some systems:

```bash
python3 src/metadata_editor.py
```

### Create Test Images (Optional)

To generate sample test images with metadata:

```bash
python utils/create_tests_images.py
```

This creates:
- `no_metadata.jpg` - Green 100×100 image without metadata
- `with_metadata.jpg` - Red 100×100 image with sample EXIF data

You can also open video files directly in the app. To test video metadata features, open any local MP4/MKV/AVI file.

## 📖 Usage Guide

### Opening an Image

1. Click **File -> Open** or press **Ctrl+O**
2. Select an image or video file from your computer
3. The application displays the file in three different views

### Viewing Metadata

#### Hex View
- Display the raw bytes of the image file in hexadecimal format
- Shows offset, hex values, and ASCII representation
- Useful for low-level file inspection

#### Pretty View
- Hierarchical tree view of all metadata organized by category
- Expandable/collapsible nodes for easy navigation
- Shows structured data in a readable format

#### Edit View
- Displays metadata as JSON
- Fully editable - make changes directly in this view
- Click "Apply Changes" or **Edit -> Save Changes** to write modifications

### Editing Metadata

1. Navigate to the **Edit View** tab
2. Modify the JSON content as needed
3. Click the **Apply Changes** button
4. Confirm the save operation in the dialog
5. For videos, ensure `ffmpeg` is installed and on your PATH; otherwise writing will be disabled.

For videos: editing the JSON's top-level `Format.tags` object will update global container tags. The app remuxes the file with `ffmpeg -c copy` so streams are not re-encoded. A backup (`.bak`) is created before replacement.

### Customization

#### Dark Mode
- Go to **View -> Dark Mode** to toggle dark/light theme

#### Font Size
- Go to **View -> Font Size** and select Small (8pt), Medium (10pt), or Large (12pt)

## 📁 Project Structure

```
Media-metadata-analyzer-and-editor/
├── README.md                       # This file
├── requirements.txt                # Python dependencies
├── media/                          # Sample media files (if any)
├── src/
│   └── metadata_editor.py          # Main application (GUI)
└── utils/
  └── create_tests_images.py      # Test image generator
```

## 🔍 Supported Formats

| Format | Read Metadata | Write Metadata |
|--------|---------------|----------------|
| JPEG (.jpg, .jpeg) | ✅ Yes | ✅ Yes |
| PNG (.png) | ✅ Yes | ✅ Yes |
| TIFF (.tif, .tiff) | ✅ Yes | ✅ Yes |
| BMP (.bmp) | ✅ Yes | ⚠️ Limited |
| GIF (.gif) | ✅ Yes | ⚠️ Limited |
| Other formats | ✅ Basic info | ❌ No |
| Video (MP4, MKV, AVI, MOV, WebM, M4V, MPG...) | ✅ Read (ffprobe) | ✅ Write (ffmpeg, remux) |

## 💡 Examples

### Example 1: Edit Copyright Information

1. Open an image file
2. Go to **Edit View** tab
3. Find the EXIF section: `"0th"` -> `"Copyright"`
4. Modify the value (e.g., `"Copyright 2025"`)
5. Click **Apply Changes**

### Example 2: View GPS Coordinates

1. Open an image with GPS data
2. Go to **Pretty View** tab
3. Expand: **EXIF** -> **GPS** to see latitude/longitude

### Example 3: Generate Test Images

```bash
cd utils
python create_tests_images.py
```

This creates two sample images (green and red) for testing.

## Documentation of the tool used

Built with:
- [Pillow](https://python-pillow.github.io/) - Image processing
- [piexif](https://piexif.readthedocs.io/) - EXIF data manipulation
- [FFmpeg](https://ffmpeg.org/) - Video metadata read/write (ffprobe/ffmpeg)
