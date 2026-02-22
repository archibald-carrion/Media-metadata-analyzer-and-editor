#!/usr/bin/env python3
"""
Generate two 100x100 images:
- no_metadata.jpg  : green, no extra metadata
- with_metadata.jpg: red, includes EXIF tags (Artist, Copyright, Description, GPS)
"""

import sys

# Attempt to load required libraries
try:
    from PIL import Image
except ImportError:
    print("Error: Pillow not installed. Run: pip install Pillow")
    sys.exit(1)

try:
    import piexif
except ImportError:
    print("Error: piexif not installed. Run: pip install piexif")
    sys.exit(1)

# -----------------------------------------------------------------
# 1. Green image WITHOUT any metadata
# -----------------------------------------------------------------
green_img = Image.new('RGB', (100, 100), color='green')
green_img.save('no_metadata.jpg')
print("Saved: no_metadata.jpg (green, no metadata)")

# -----------------------------------------------------------------
# 2. Red image WITH important metadata
# -----------------------------------------------------------------
red_img = Image.new('RGB', (100, 100), color='red')

# Build EXIF metadata
exif_dict = {
    "0th": {
        piexif.ImageIFD.Artist: "John Doe",
        piexif.ImageIFD.Copyright: "Copyright 2026",
        piexif.ImageIFD.ImageDescription: "A simple red test image with metadata",
    },
    "Exif": {
        piexif.ExifIFD.DateTimeOriginal: "2026:02:22 12:00:00",
        piexif.ExifIFD.LensMake: "Fake Lens",
    },
    "GPS": {
        piexif.GPSIFD.GPSLatitude: [(0, 1), (0, 1), (0, 1)],   # 0° 0' 0" N
        piexif.GPSIFD.GPSLatitudeRef: "N",
        piexif.GPSIFD.GPSLongitude: [(0, 1), (0, 1), (0, 1)],  # 0° 0' 0" W
        piexif.GPSIFD.GPSLongitudeRef: "W",
    }
}

# Convert to binary EXIF
exif_bytes = piexif.dump(exif_dict)

# Save red image with metadata
red_img.save('with_metadata.jpg', exif=exif_bytes)
print("Saved: with_metadata.jpg (red, with metadata)")