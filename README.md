# Media metadata analyzer and editor

[![Python](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)

A basic desktop application for viewing, analyzing, and editing image metadata with an intuitive graphical interface. Supports multiple image formats and provides three different metadata visualization modes.

## 🌟 Features

- **Multi-format Support**: Work with JPEG, PNG, TIFF, BMP, and GIF files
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

## 📋 Prerequisites

- **Python 3.7** or higher
- **pip** (Python package manager)
- **Tkinter** (usually included with Python; on Linux, install via OS package manager)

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

Those versions are what I use in my machine, so depending on the version you use you may need to change some of the function signatures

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

## 📖 Usage Guide

### Opening an Image

1. Click **File -> Open** or press **Ctrl+O**
2. Select an image file from your computer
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

### Customization

#### Dark Mode
- Go to **View -> Dark Mode** to toggle dark/light theme

#### Font Size
- Go to **View -> Font Size** and select Small (8pt), Medium (10pt), or Large (12pt)

## 📁 Project Structure

```
Media-metadata-analyzer-and-editor/
├── README.md                       # This file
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

## TODO
- [ ] add video support
- [ ] add media preview (?)
- [ ] divide script in multiple files

