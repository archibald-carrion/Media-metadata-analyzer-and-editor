#!/usr/bin/env python3
"""
Local Image & Video Metadata Editor
------------------------------------
Load an image or video file, view its metadata in three different ways,
edit metadata, and save changes.
"""

import os
import sys
import json
import shutil
import subprocess
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

# Optional libraries – we import them later with error handling
try:
    from PIL import Image, ExifTags
    from PIL.PngImagePlugin import PngInfo
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import piexif
    HAS_PIEXIF = True
except ImportError:
    HAS_PIEXIF = False

# ----------------------------------------------------------------------
# Utility: Check for FFmpeg/ffprobe
# ----------------------------------------------------------------------
def check_ffmpeg():
    """Return (ffmpeg_path, ffprobe_path) if both are found in PATH, else (None, None)."""
    ffmpeg_path = shutil.which('ffmpeg')
    ffprobe_path = shutil.which('ffprobe')
    return ffmpeg_path, ffprobe_path

FFMPEG_PATH, FFPROBE_PATH = check_ffmpeg()
HAS_FFMPEG = FFMPEG_PATH is not None and FFPROBE_PATH is not None

# ----------------------------------------------------------------------
# Abstract base class for metadata handlers
# ----------------------------------------------------------------------
class MetadataHandler:
    """Base class for extracting and editing metadata from a file."""
    def __init__(self, filepath):
        self.filepath = filepath
        self.raw_bytes = None   # lazy loaded

    def get_raw_bytes(self):
        """Return the entire file content as bytes."""
        if self.raw_bytes is None:
            with open(self.filepath, 'rb') as f:
                self.raw_bytes = f.read()
        return self.raw_bytes

    def get_metadata(self) -> dict:
        """Return a dictionary containing all metadata (nested)."""
        raise NotImplementedError

    def write_metadata(self, new_metadata: dict) -> bool:
        """Write modified metadata back to the file. Return success."""
        raise NotImplementedError

    @classmethod
    def can_handle(cls, filepath) -> bool:
        """Return True if this handler can process the given file."""
        return False

# ----------------------------------------------------------------------
# Image handler using Pillow + piexif
# ----------------------------------------------------------------------
class ImageHandler(MetadataHandler):
    @classmethod
    def can_handle(cls, filepath):
        ext = Path(filepath).suffix.lower()
        return ext in ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.gif')

    def __init__(self, filepath):
        super().__init__(filepath)
        self.pil_image = None
        self.exif_dict = None
        self.png_info = None

    def _load_image(self):
        if self.pil_image is None:
            try:
                self.pil_image = Image.open(self.filepath)
                # Load EXIF if present
                if HAS_PIEXIF and 'exif' in self.pil_image.info:
                    self.exif_dict = piexif.load(self.pil_image.info['exif'])
                # PNG text chunks
                if self.pil_image.format == 'PNG':
                    self.png_info = self.pil_image.info or {}
            except Exception as e:
                raise RuntimeError(f"Failed to load image: {e}")

    def get_metadata(self) -> dict:
        self._load_image()
        meta = {
            'File': {
                'Name': os.path.basename(self.filepath),
                'Size': os.path.getsize(self.filepath),
                'Modified': os.path.getmtime(self.filepath),
            },
            'Image': {
                'Format': self.pil_image.format,
                'Mode': self.pil_image.mode,
                'Width': self.pil_image.width,
                'Height': self.pil_image.height,
            }
        }

        # Add EXIF data
        if self.exif_dict:
            exif_data = {}
            for ifd_name, ifd in self.exif_dict.items():
                if ifd_name == 'thumbnail':
                    continue
                exif_data[ifd_name] = {}
                for tag_id, value in ifd.items():
                    tag_name = ExifTags.TAGS.get(tag_id, f'Unknown_{tag_id}')
                    # Decode bytes if needed
                    if isinstance(value, bytes):
                        try:
                            value = value.decode('utf-8', errors='replace')
                        except:
                            value = str(value)
                    exif_data[ifd_name][tag_name] = value
            meta['EXIF'] = exif_data

        # Add PNG text chunks
        if self.png_info:
            png_meta = {}
            for k, v in self.png_info.items():
                if k not in ('exif', 'icc_profile') and not k.startswith('_'):
                    if isinstance(v, bytes):
                        try:
                            v = v.decode('utf-8', errors='replace')
                        except:
                            v = str(v)
                    png_meta[k] = v
            meta['PNG_Text'] = png_meta

        # Add generic info from PIL (may duplicate)
        for k, v in self.pil_image.info.items():
            if k not in ('exif', 'icc_profile') and not k.startswith('_'):
                if isinstance(v, bytes):
                    try:
                        v = v.decode('utf-8', errors='replace')
                    except:
                        v = str(v)
                meta.setdefault('Other', {})[k] = v

        return meta

    def write_metadata(self, new_metadata: dict) -> bool:
        """
        Write modified metadata back to the image.
        - For JPEG/TIFF: updates only tags in 0th/1st IFD that already exist.
        - For PNG: updates text chunks.
        - Other formats: simple save.
        """
        # Close image to release file handle
        if self.pil_image is not None:
            self.pil_image.close()
            self.pil_image = None

        backup = self.filepath + '.bak'
        try:
            shutil.copy2(self.filepath, backup)
        except Exception as e:
            messagebox.showerror("Backup Error", f"Could not create backup:\n{e}")
            return False

        try:
            self._load_image()

            # PNG handling
            if self.pil_image.format == 'PNG':
                pnginfo = PngInfo()
                png_text = new_metadata.get('PNG_Text', {})
                for k, v in png_text.items():
                    pnginfo.add_text(k, str(v))
                self.pil_image.save(self.filepath, pnginfo=pnginfo)
                return True

            # JPEG/TIFF with EXIF
            elif self.exif_dict is not None and HAS_PIEXIF:
                # Start with original EXIF
                updated_exif = self.exif_dict.copy()
                edited_exif = new_metadata.get('EXIF')

                if edited_exif and isinstance(edited_exif, dict):
                    # Build reverse mapping for 0th/1st IFD using ExifTags.TAGS
                    rev_main = {v: k for k, v in ExifTags.TAGS.items()}

                    # Process only 0th and 1st IFDs (where Copyright lives)
                    for ifd_name in ('0th', '1st'):
                        if ifd_name in edited_exif and isinstance(edited_exif[ifd_name], dict):
                            # Ensure the IFD exists in updated_exif
                            if ifd_name not in updated_exif:
                                updated_exif[ifd_name] = {}

                            for tag_name, new_val in edited_exif[ifd_name].items():
                                tag_id = rev_main.get(tag_name)
                                if tag_id is None:
                                    continue  # unknown tag, skip

                                # Only update if tag already exists in original
                                if tag_id in updated_exif[ifd_name]:
                                    orig_val = updated_exif[ifd_name][tag_id]
                                    # Convert new_val to match original type
                                    try:
                                        if isinstance(orig_val, bytes) and isinstance(new_val, str):
                                            new_val = new_val.encode('utf-8')
                                        elif isinstance(orig_val, tuple) and isinstance(new_val, list):
                                            new_val = tuple(new_val)
                                        elif isinstance(orig_val, int):
                                            new_val = int(new_val)
                                        updated_exif[ifd_name][tag_id] = new_val
                                    except Exception as conv_err:
                                        print(f"Conversion error for {ifd_name}.{tag_name}: {conv_err}")
                                        # Keep original

                    # All other IFDs (Exif, GPS, Interop) remain unchanged

                # Dump updated EXIF and save
                exif_bytes = piexif.dump(updated_exif)
                self.pil_image.save(self.filepath, exif=exif_bytes)
                return True

            # Other formats: just save
            else:
                self.pil_image.save(self.filepath)
                return True

        except Exception as e:
            # Restore from backup on error
            shutil.copy2(backup, self.filepath)
            raise e
        finally:
            if os.path.exists(backup):
                os.remove(backup)

# ----------------------------------------------------------------------
# Video handler using ffprobe/ffmpeg
# ----------------------------------------------------------------------
class VideoHandler(MetadataHandler):
    @classmethod
    def can_handle(cls, filepath):
        ext = Path(filepath).suffix.lower()
        video_exts = ('.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv',
                      '.webm', '.m4v', '.mpg', '.mpeg', '.ts', '.m2ts')
        return ext in video_exts

    def __init__(self, filepath):
        super().__init__(filepath)
        self.ffprobe_data = None

    def _run_ffprobe(self):
        """Run ffprobe and return parsed JSON."""
        if not HAS_FFMPEG:
            raise RuntimeError("FFmpeg/ffprobe not found. Cannot read video metadata.")
        if self.ffprobe_data is None:
            cmd = [
                FFPROBE_PATH,
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                self.filepath
            ]
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, check=True)
                self.ffprobe_data = json.loads(result.stdout)
            except subprocess.CalledProcessError as e:
                raise RuntimeError(f"ffprobe failed: {e.stderr}")
            except json.JSONDecodeError as e:
                raise RuntimeError(f"Failed to parse ffprobe output: {e}")
        return self.ffprobe_data

    def get_metadata(self) -> dict:
        data = self._run_ffprobe()
        meta = {
            'File': {
                'Name': os.path.basename(self.filepath),
                'Size': os.path.getsize(self.filepath),
                'Modified': os.path.getmtime(self.filepath),
            },
            'Format': data.get('format', {}),
            'Streams': data.get('streams', [])
        }
        return meta

    def write_metadata(self, new_metadata: dict) -> bool:
        """
        Write modified metadata back to the video file using ffmpeg.
        Only format tags (and optionally stream tags) are updated.
        The process remuxes the file with -c copy, which is fast.
        """
        if not HAS_FFMPEG:
            messagebox.showerror("FFmpeg missing", "FFmpeg is required to write video metadata.")
            return False

        # Extract the tags we want to update from new_metadata
        # We only handle format.tags (global metadata) for simplicity.
        new_format = new_metadata.get('Format', {})
        new_tags = new_format.get('tags', {})

        # Build ffmpeg metadata arguments
        metadata_args = []
        for key, value in new_tags.items():
            metadata_args.extend(['-metadata', f'{key}={value}'])

        # If no tags changed, nothing to do
        if not metadata_args:
            return True  # nothing to change

        # Create a temporary output file
        fd, temp_path = tempfile.mkstemp(suffix=Path(self.filepath).suffix)
        os.close(fd)

        # Build ffmpeg command: copy all streams, apply metadata
        cmd = [
            FFMPEG_PATH,
            '-i', self.filepath,
            '-map', '0',          # include all streams
            '-c', 'copy',          # copy without re-encoding
            *metadata_args,
            '-y',                  # overwrite output
            temp_path
        ]

        try:
            # Run ffmpeg
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise RuntimeError(f"ffmpeg error: {result.stderr}")

            # Backup original and replace with new file
            backup = self.filepath + '.bak'
            shutil.copy2(self.filepath, backup)
            shutil.move(temp_path, self.filepath)
            return True

        except Exception as e:
            # Clean up temp file on failure
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            messagebox.showerror("Write Error", f"Failed to write metadata:\n{e}")
            return False

# ----------------------------------------------------------------------
# Fallback handler: only raw bytes and basic file info
# ----------------------------------------------------------------------
class RawHandler(MetadataHandler):
    @classmethod
    def can_handle(cls, filepath):
        return True   # always the last resort

    def get_metadata(self) -> dict:
        return {
            'File': {
                'Name': os.path.basename(self.filepath),
                'Size': os.path.getsize(self.filepath),
                'Modified': os.path.getmtime(self.filepath),
            },
            'Note': 'No specific metadata handler for this file type.'
        }

    def write_metadata(self, new_metadata: dict) -> bool:
        messagebox.showinfo("Unsupported", "Writing metadata is not supported for this file type.")
        return False

# ----------------------------------------------------------------------
# Metadata handler factory
# ----------------------------------------------------------------------
def get_handler(filepath):
    """Return an appropriate MetadataHandler instance for the file."""
    for handler_class in [ImageHandler, VideoHandler, RawHandler]:
        if handler_class.can_handle(filepath):
            return handler_class(filepath)
    return RawHandler(filepath)   # fallback

# ----------------------------------------------------------------------
# Hex dump generator
# ----------------------------------------------------------------------
def hex_dump(data, bytes_per_line=16):
    """Generate lines of hex dump from bytes."""
    result = []
    for i in range(0, len(data), bytes_per_line):
        chunk = data[i:i+bytes_per_line]
        hex_part = ' '.join(f'{b:02x}' for b in chunk)
        hex_part = hex_part.ljust(bytes_per_line * 3 - 1)
        ascii_part = ''.join(chr(b) if 32 <= b <= 126 else '.' for b in chunk)
        result.append(f'{i:08x}  {hex_part}  |{ascii_part}|')
    return '\n'.join(result)

# ----------------------------------------------------------------------
# Main GUI Application
# ----------------------------------------------------------------------
class MetadataEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Image & Video Metadata Editor")
        self.root.geometry("900x700")

        # Current file and handler
        self.current_file = None
        self.handler = None
        self.metadata_cache = None

        # Variables for personalization
        self.font_size = tk.IntVar(value=10)
        self.dark_mode = tk.BooleanVar(value=False)

        # Build UI
        self.create_menu()
        self.create_toolbar()
        self.create_notebook()
        self.create_statusbar()

        # Apply initial theme
        self.apply_theme()

        # Show FFmpeg warning if missing
        if not HAS_FFMPEG:
            messagebox.showwarning(
                "FFmpeg not found",
                "FFmpeg/ffprobe is not installed or not in PATH.\n"
                "Video metadata reading and writing will be disabled."
            )

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def create_menu(self):
        menubar = tk.Menu(self.root)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open...", accelerator="Ctrl+O", command=self.open_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Save Changes (from Edit tab)", command=self.save_changes)
        menubar.add_cascade(label="Edit", menu=edit_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_checkbutton(label="Dark Mode", variable=self.dark_mode, command=self.apply_theme)
        view_menu.add_separator()
        font_menu = tk.Menu(view_menu, tearoff=0)
        font_menu.add_radiobutton(label="Small", variable=self.font_size, value=8, command=self.apply_font)
        font_menu.add_radiobutton(label="Medium", variable=self.font_size, value=10, command=self.apply_font)
        font_menu.add_radiobutton(label="Large", variable=self.font_size, value=12, command=self.apply_font)
        view_menu.add_cascade(label="Font Size", menu=font_menu)
        menubar.add_cascade(label="View", menu=view_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

        # Bind shortcuts
        self.root.bind('<Control-o>', lambda e: self.open_file())

    def create_toolbar(self):
        toolbar = ttk.Frame(self.root, padding=2)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        ttk.Button(toolbar, text="Open", command=self.open_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Save", command=self.save_changes).pack(side=tk.LEFT, padx=2)

    def create_notebook(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Hex View tab
        self.hex_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.hex_frame, text="Hex View")
        self.create_hex_view()

        # Pretty View tab (tree)
        self.pretty_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.pretty_frame, text="Pretty View")
        self.create_pretty_view()

        # Edit View tab (JSON)
        self.edit_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.edit_frame, text="Edit View")
        self.create_edit_view()

    def create_hex_view(self):
        self.hex_text = tk.Text(self.hex_frame, wrap=tk.NONE, font=('Courier', self.font_size.get()))
        h_scroll = ttk.Scrollbar(self.hex_frame, orient=tk.HORIZONTAL, command=self.hex_text.xview)
        v_scroll = ttk.Scrollbar(self.hex_frame, orient=tk.VERTICAL, command=self.hex_text.yview)
        self.hex_text.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

        self.hex_text.grid(row=0, column=0, sticky='nsew')
        h_scroll.grid(row=1, column=0, sticky='ew')
        v_scroll.grid(row=0, column=1, sticky='ns')

        self.hex_frame.grid_rowconfigure(0, weight=1)
        self.hex_frame.grid_columnconfigure(0, weight=1)

    def create_pretty_view(self):
        self.pretty_tree = ttk.Treeview(self.pretty_frame, columns=('value',), show='tree')
        self.pretty_tree.heading('#0', text='Key')
        self.pretty_tree.heading('value', text='Value')
        self.pretty_tree.column('value', width=400)

        v_scroll = ttk.Scrollbar(self.pretty_frame, orient=tk.VERTICAL, command=self.pretty_tree.yview)
        self.pretty_tree.configure(yscrollcommand=v_scroll.set)

        self.pretty_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def create_edit_view(self):
        btn_frame = ttk.Frame(self.edit_frame)
        btn_frame.pack(side=tk.TOP, fill=tk.X, pady=2)

        ttk.Button(btn_frame, text="Apply Changes", command=self.save_changes).pack(side=tk.LEFT, padx=2)

        self.edit_text = tk.Text(self.edit_frame, wrap=tk.WORD, font=('Courier', self.font_size.get()))
        v_scroll = ttk.Scrollbar(self.edit_frame, orient=tk.VERTICAL, command=self.edit_text.yview)
        self.edit_text.configure(yscrollcommand=v_scroll.set)

        self.edit_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def create_statusbar(self):
        self.status = ttk.Label(self.root, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    # ------------------------------------------------------------------
    # Theme & Font
    # ------------------------------------------------------------------
    def apply_theme(self):
        bg = '#2e2e2e' if self.dark_mode.get() else 'white'
        fg = 'white' if self.dark_mode.get() else 'black'
        self.hex_text.config(bg=bg, fg=fg)
        self.edit_text.config(bg=bg, fg=fg)
        style = ttk.Style()
        if self.dark_mode.get():
            style.theme_use('clam')
            style.configure('Treeview', background='#3c3c3c', foreground='white', fieldbackground='#3c3c3c')
            style.map('Treeview', background=[('selected', '#347083')])
        else:
            style.theme_use('default')
        self.apply_font()

    def apply_font(self):
        size = self.font_size.get()
        self.hex_text.config(font=('Courier', size))
        self.edit_text.config(font=('Courier', size))
        style = ttk.Style()
        style.configure('Treeview', font=('TkDefaultFont', size))

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------
    def open_file(self):
        filepath = filedialog.askopenfilename(
            title="Select an image or video file",
            filetypes=[
                ("All supported", "*.jpg *.jpeg *.png *.tif *.tiff *.bmp *.gif "
                                  "*.mp4 *.mkv *.avi *.mov *.wmv *.flv *.webm *.m4v *.mpg *.mpeg *.ts *.m2ts"),
                ("Images", "*.jpg *.jpeg *.png *.tif *.tiff *.bmp *.gif"),
                ("Videos", "*.mp4 *.mkv *.avi *.mov *.wmv *.flv *.webm *.m4v *.mpg *.mpeg *.ts *.m2ts"),
                ("All files", "*.*")
            ]
        )
        if not filepath:
            return

        self.current_file = filepath
        try:
            self.handler = get_handler(filepath)
            self.metadata_cache = self.handler.get_metadata()
            self.refresh_views()
            self.status.config(text=f"Loaded: {os.path.basename(filepath)}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not load file:\n{e}")
            self.status.config(text="Error loading file")

    def refresh_views(self):
        if not self.handler:
            return

        raw = self.handler.get_raw_bytes()
        dump = hex_dump(raw)
        self.hex_text.delete(1.0, tk.END)
        self.hex_text.insert(1.0, dump)

        self.pretty_tree.delete(*self.pretty_tree.get_children())
        self.populate_tree(self.pretty_tree, '', self.metadata_cache)

        json_str = json.dumps(self.metadata_cache, indent=2, default=str)
        self.edit_text.delete(1.0, tk.END)
        self.edit_text.insert(1.0, json_str)

    def populate_tree(self, tree, parent, data):
        if isinstance(data, dict):
            for key, value in data.items():
                node = tree.insert(parent, 'end', text=str(key), values=('',))
                self.populate_tree(tree, node, value)
        elif isinstance(data, list):
            for i, value in enumerate(data):
                node = tree.insert(parent, 'end', text=f'[{i}]', values=('',))
                self.populate_tree(tree, node, value)
        else:
            tree.item(parent, values=(str(data),))

    # ------------------------------------------------------------------
    # Metadata editing
    # ------------------------------------------------------------------
    def save_changes(self):
        if not self.handler:
            messagebox.showwarning("No file", "Open a file first.")
            return

        json_str = self.edit_text.get(1.0, tk.END).strip()
        try:
            new_meta = json.loads(json_str)
        except json.JSONDecodeError as e:
            messagebox.showerror("Invalid JSON", f"Could not parse JSON:\n{e}")
            return

        if not messagebox.askyesno("Confirm", "Write changes to file? A backup will be created."):
            return

        try:
            success = self.handler.write_metadata(new_meta)
            if success:
                self.metadata_cache = new_meta
                self.refresh_views()
                self.status.config(text="Changes saved.")
            else:
                messagebox.showerror("Error", "Failed to write metadata (handler returned False).")
        except Exception as e:
            messagebox.showerror("Error", f"Exception while saving:\n{e}")

    # ------------------------------------------------------------------
    # About dialog
    # ------------------------------------------------------------------
    def show_about(self):
        msg = (
            "Image & Video Metadata Editor\n\n"
            "View and edit metadata in images and videos.\n"
            "Built with Python, Tkinter, Pillow, piexif, and FFmpeg.\n"
            "© 2025"
        )
        messagebox.showinfo("About", msg)

# ----------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------
def main():
    missing = []
    if not HAS_PIL:
        missing.append("Pillow")
    if not HAS_PIEXIF:
        missing.append("piexif")

    if missing:
        print("WARNING: The following libraries are missing; some features may not work:")
        for lib in missing:
            print(f"  - {lib}")
        print("Install with: pip install " + " ".join(missing))

    root = tk.Tk()
    app = MetadataEditorApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()