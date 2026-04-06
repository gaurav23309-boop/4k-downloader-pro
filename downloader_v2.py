#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════╗
║   4K VIDEO DOWNLOADER+ — Custom Build            ║
║   No limits. No ads. No BS.                      ║
║   Smart Mode · In-App Search · Queue · Settings  ║
╚══════════════════════════════════════════════════╝
"""

import customtkinter as ctk
import threading
import subprocess
import os
import sys
import json
import re
import platform
import shutil
import io
import urllib.request
from tkinter import filedialog, messagebox
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional, Callable
from concurrent.futures import ThreadPoolExecutor

try:
    from PIL import Image
except ImportError:
    Image = None


# ═══════════════════════════════════════════════════════════
#  THEME — Edit these to customize the entire app's look
# ═══════════════════════════════════════════════════════════

# Background tones (more visible separation between layers)
BG_DARKEST = "#0a0a0a"       # Window background (deepest black)
BG_DARK = "#1a1a1a"           # Toolbar / main panels
BG_CARD = "#242424"           # Cards, queue items
BG_INPUT = "#303030"           # Input fields, dropdowns
BG_HOVER = "#3a3a3a"          # Hover state on items
BG_ELEVATED = "#404040"       # Elevated surfaces

# Transfile gradient accent colors (sky blue → violet → hot pink)
ACCENT_PRIMARY = "#4EAAEF"    # Sky blue — main buttons (Paste Link), left of gradient
ACCENT_SECONDARY = "#9B6DFF"  # Violet — progress bars, active states, middle of gradient
ACCENT_TERTIARY = "#E8437A"   # Hot pink — highlights, badges, right of gradient
ACCENT_GRADIENT_START = "#4EAAEF"  # For reference: gradient left (sky blue)
ACCENT_GRADIENT_END = "#E8437A"    # For reference: gradient right (hot pink)

# Semantic colors
COLOR_SUCCESS = "#4CAF50"     # Green — completed downloads
COLOR_DANGER = "#E8437A"      # Hot pink — errors, cancel (matches gradient end)
COLOR_WARNING = "#FFA726"     # Orange — warnings

# Text colors
TEXT_PRIMARY = "#EAEAEA"      # Main text
TEXT_SECONDARY = "#999999"    # Metadata, labels
TEXT_DIM = "#5a5a5a"          # Placeholder, disabled
TEXT_ACCENT = "#9B6DFF"       # Accent-colored text (violet)

# Borders & separators
BORDER_COLOR = "#383838"
BORDER_LIGHT = "#4a4a4a"

# Button specific
BTN_PRIMARY_FG = ACCENT_PRIMARY
BTN_PRIMARY_HOVER = "#6ABBF5"
BTN_SECONDARY_FG = BG_INPUT
BTN_SECONDARY_HOVER = BG_HOVER

# Switch / toggle
SWITCH_ON = ACCENT_TERTIARY   # Hot pink when on
SWITCH_OFF = "#555555"
SWITCH_BUTTON = ACCENT_PRIMARY  # Sky blue knob

# Progress bar
PROGRESS_FG = BG_INPUT
PROGRESS_FILL = ACCENT_SECONDARY

# ═══════════════════════════════════════════════════════════
#  FONT CONFIGURATION
# ═══════════════════════════════════════════════════════════

FONT_FAMILY = "Helvetica Neue"
FONT_MONO = "Menlo"

# ═══════════════════════════════════════════════════════════
#  APP CONFIGURATION
# ═══════════════════════════════════════════════════════════

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

APP_TITLE = "4K Video Downloader+"
APP_VERSION = "2.0.0"
WINDOW_WIDTH = 960
WINDOW_HEIGHT = 640
WINDOW_MIN_W = 800
WINDOW_MIN_H = 500
THUMBNAIL_SIZE = (80, 45)
THUMBNAIL_LARGE = (120, 68)
SETTINGS_DIR = os.path.expanduser("~/.config/4k-downloader")
SETTINGS_FILE = os.path.join(SETTINGS_DIR, "settings.json")

# Quality options shown in toolbar dropdown
QUALITY_OPTIONS = [
    "Best Available", "UHD 8K", "HD 4K", "HQ 2K",
    "1080p", "720p", "480p", "360p", "240p"
]

# Format options
FORMAT_OPTIONS = ["Auto", "MKV", "MP4", "WEBM"]

# Download type options
DOWNLOAD_TYPE_OPTIONS = ["Video", "Audio", "Subtitles"]

# Speed limit options
SPEED_LIMIT_OPTIONS = ["Unlimited", "50 Mbps", "25 Mbps", "10 Mbps", "4 Mbps"]

# OS platform options (affects default format/codec preferences)
OS_OPTIONS = ["macOS", "Windows"]

# Save-to preset folders
SAVE_PRESETS = [
    os.path.expanduser("~/Downloads"),
    os.path.expanduser("~/Movies"),
    os.path.expanduser("~/Desktop"),
    os.path.expanduser("~/Documents"),
    os.path.expanduser("~/Pictures"),
]

# Service icons for browser view


# ═══════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════

def get_ytdlp_cmd():
    """Return a portable yt-dlp command list — always use homebrew python's yt-dlp."""
    # Try known homebrew python paths in order
    candidates = [
        "/opt/homebrew/opt/python@3.14/Frameworks/Python.framework/Versions/3.14/bin/python3",
        "/opt/homebrew/opt/python@3/libexec/bin/python3",
        "/opt/homebrew/bin/python3",
    ]
    for path in candidates:
        try:
            if os.path.exists(path) and os.path.realpath(path) != path or os.access(path, os.X_OK):
                # Verify it's not a broken symlink
                result = subprocess.run([path, "--version"], capture_output=True, timeout=5)
                if result.returncode == 0:
                    return [path, "-m", "yt_dlp"]
        except Exception:
            continue
    # Fallback: standalone yt-dlp binary
    yt_dlp_bin = shutil.which("yt-dlp")
    if yt_dlp_bin:
        return [yt_dlp_bin]
    # Last resort
    return [sys.executable, "-m", "yt_dlp"]


def open_folder(path):
    """Open a folder in the system file manager."""
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", path])
    elif system == "Windows":
        subprocess.Popen(["explorer", path])
    else:
        subprocess.Popen(["xdg-open", path])


def format_bytes(num_bytes):
    """Format bytes into human-readable string."""
    if not num_bytes or num_bytes <= 0:
        return ""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(num_bytes) < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} PB"


def format_duration(seconds):
    """Format seconds into MM:SS or HH:MM:SS."""
    if not seconds or seconds <= 0:
        return ""
    seconds = int(seconds)
    if seconds >= 3600:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h}:{m:02d}:{s:02d}"
    m = seconds // 60
    s = seconds % 60
    return f"{m:02d}:{s:02d}"


def shorten_path(path):
    """Shorten a path for display, e.g. ~/Downloads → ...aurav/Downloads."""
    home = os.path.expanduser("~")
    if path.startswith(home):
        user = os.path.basename(home)
        rest = path[len(home):]
        return f"...{user}{rest}"
    return path


# ═══════════════════════════════════════════════════════════
#  SETTINGS MANAGER
# ═══════════════════════════════════════════════════════════

DEFAULT_SETTINGS = {
    "smart_mode": True,
    "download_type": "Video",
    "quality": "Best Available",
    "format": "MP4",
    "save_path": os.path.expanduser("~/Downloads"),
    "simultaneous_downloads": 2,
    "speed_limit": "Unlimited",
    "create_subdirs": True,
    "skip_duplicates": False,
    "embed_subtitles": False,
    "show_notification": True,
    "confirm_exit_on_active": True,
    "confirm_remove": True,
    "os_platform": "macOS" if platform.system() == "Darwin" else "Windows",
}


class SettingsManager:
    """Loads and saves settings to a JSON file."""

    def __init__(self):
        self._data = dict(DEFAULT_SETTINGS)
        self.load()

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def get_all(self):
        return dict(self._data)

    def load(self):
        try:
            if os.path.exists(SETTINGS_FILE):
                with open(SETTINGS_FILE, "r") as f:
                    saved = json.load(f)
                self._data.update(saved)
        except (json.JSONDecodeError, IOError):
            pass

    def save(self):
        try:
            os.makedirs(SETTINGS_DIR, exist_ok=True)
            with open(SETTINGS_FILE, "w") as f:
                json.dump(self._data, f, indent=2)
        except IOError:
            pass


# ═══════════════════════════════════════════════════════════
#  DATA MODEL
# ═══════════════════════════════════════════════════════════

@dataclass
class DownloadItem:
    """Represents a single download in the queue."""
    url: str
    title: str = "Unknown"
    duration: float = 0
    duration_str: str = ""
    thumbnail_url: str = ""
    thumbnail_image: object = None  # CTkImage, set later
    uploader: str = ""
    filesize: int = 0
    filesize_str: str = ""
    format_info: str = ""           # e.g. "MP4 · H264 · AAC"
    resolution: str = ""            # e.g. "1080p"
    fps: int = 0
    codec: str = ""
    status: str = "pending"         # pending | retrieving | downloading | done | failed
    progress: float = 0.0           # 0-100
    speed: str = ""
    eta: str = ""
    downloaded_bytes: int = 0
    total_bytes: int = 0
    error_msg: str = ""
    download_type: str = "Video"    # Video | Audio | Subtitles
    formats: list = field(default_factory=list)
    output_path: str = ""


# ═══════════════════════════════════════════════════════════
#  THUMBNAIL LOADER
# ═══════════════════════════════════════════════════════════

class ThumbnailLoader:
    """Async thumbnail fetcher with in-memory cache."""
    _cache = {}

    @staticmethod
    def load_async(url, app, callback, size=THUMBNAIL_SIZE):
        """
        Fetch thumbnail in background, call callback(ctk_image) on main thread.
        callback receives None on failure.
        """
        if not url or not Image:
            app.after(0, lambda: callback(None))
            return

        if url in ThumbnailLoader._cache:
            app.after(0, lambda: callback(ThumbnailLoader._cache[url]))
            return

        def _fetch():
            try:
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0"
                })
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = resp.read()
                img = Image.open(io.BytesIO(data))
                img = img.resize(size, Image.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=size)
                ThumbnailLoader._cache[url] = ctk_img
                app.after(0, lambda: callback(ctk_img))
            except Exception:
                app.after(0, lambda: callback(None))

        threading.Thread(target=_fetch, daemon=True).start()


# ═══════════════════════════════════════════════════════════
#  TOAST NOTIFICATION
# ═══════════════════════════════════════════════════════════

class ToastNotification(ctk.CTkToplevel):
    """Auto-dismissing toast popup in bottom-right corner."""

    def __init__(self, parent, title="Download Complete", message="", duration_ms=4000):
        super().__init__(parent)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG_CARD)

        # Size and position — bottom right of parent
        w, h = 340, 80
        px = parent.winfo_x() + parent.winfo_width() - w - 20
        py = parent.winfo_y() + parent.winfo_height() - h - 40
        self.geometry(f"{w}x{h}+{px}+{py}")

        # Border effect
        border_frame = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=12,
                                    border_width=1, border_color=BORDER_LIGHT)
        border_frame.pack(fill="both", expand=True, padx=2, pady=2)

        inner = ctk.CTkFrame(border_frame, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=10)

        # Header row
        header = ctk.CTkFrame(inner, fg_color="transparent")
        header.pack(fill="x")

        ctk.CTkLabel(
            header, text=f"✓  {title}",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            text_color=COLOR_SUCCESS
        ).pack(side="left")

        close_btn = ctk.CTkButton(
            header, text="✕", width=24, height=24,
            font=ctk.CTkFont(size=11),
            fg_color="transparent", hover_color=BG_HOVER,
            text_color=TEXT_DIM, command=self.destroy
        )
        close_btn.pack(side="right")

        # Message
        if message:
            ctk.CTkLabel(
                inner, text=message[:80],
                font=ctk.CTkFont(family=FONT_FAMILY, size=11),
                text_color=TEXT_SECONDARY, anchor="w", wraplength=300
            ).pack(fill="x", pady=(4, 0))

        self.after(duration_ms, self.destroy)


# ═══════════════════════════════════════════════════════════
#  DOWNLOAD DIALOG (Smart Mode OFF)
# ═══════════════════════════════════════════════════════════

class DownloadDialog(ctk.CTkToplevel):
    """Modal dialog showing video info and format selection."""

    def __init__(self, parent, item: DownloadItem, on_download: Callable):
        super().__init__(parent)
        self.title("Download Video")
        self.geometry("580x560")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)
        self.transient(parent)
        self.grab_set()

        self.item = item
        self.on_download = on_download
        self.selected_format_id = None

        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        # ── Top: Thumbnail + Title ──
        top = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=0)
        top.pack(fill="x", padx=0, pady=0)

        top_inner = ctk.CTkFrame(top, fg_color="transparent")
        top_inner.pack(fill="x", padx=16, pady=14)

        # Thumbnail
        thumb_label = ctk.CTkLabel(
            top_inner, text="", width=120, height=68,
            fg_color=BG_INPUT, corner_radius=6
        )
        thumb_label.pack(side="left", padx=(0, 12))

        if self.item.thumbnail_image:
            thumb_label.configure(image=self.item.thumbnail_image)

        # Title + duration
        info_frame = ctk.CTkFrame(top_inner, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            info_frame, text=self.item.title[:70],
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            text_color=TEXT_PRIMARY, anchor="w", wraplength=380
        ).pack(fill="x")

        ctk.CTkLabel(
            info_frame, text=self.item.duration_str or "Unknown duration",
            font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY, anchor="w"
        ).pack(fill="x", pady=(4, 0))

        # Close button
        ctk.CTkButton(
            top_inner, text="✕", width=30, height=30,
            font=ctk.CTkFont(size=14),
            fg_color="transparent", hover_color=BG_HOVER,
            text_color=TEXT_DIM, command=self._cancel
        ).pack(side="right", anchor="ne")

        # ── Download type + Container ──
        opts_frame = ctk.CTkFrame(self, fg_color="transparent")
        opts_frame.pack(fill="x", padx=20, pady=(16, 8))

        dl_frame = ctk.CTkFrame(opts_frame, fg_color="transparent")
        dl_frame.pack(side="left", expand=True, fill="x", padx=(0, 8))

        ctk.CTkLabel(dl_frame, text="Download",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_PRIMARY).pack(anchor="w")

        self.dl_type_var = ctk.StringVar(value="Video")
        ctk.CTkOptionMenu(
            dl_frame, variable=self.dl_type_var,
            values=["Video", "Audio"],
            height=34, font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, button_color=ACCENT_PRIMARY,
            button_hover_color=BTN_PRIMARY_HOVER,
            dropdown_fg_color=BG_INPUT
        ).pack(fill="x", pady=(4, 0))

        ct_frame = ctk.CTkFrame(opts_frame, fg_color="transparent")
        ct_frame.pack(side="left", expand=True, fill="x", padx=(8, 0))

        ctk.CTkLabel(ct_frame, text="Container",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_PRIMARY).pack(anchor="w")

        self.container_var = ctk.StringVar(value="MP4")
        ctk.CTkOptionMenu(
            ct_frame, variable=self.container_var,
            values=["MP4", "MKV", "WEBM"],
            height=34, font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, button_color=ACCENT_PRIMARY,
            button_hover_color=BTN_PRIMARY_HOVER,
            dropdown_fg_color=BG_INPUT
        ).pack(fill="x", pady=(4, 0))

        # ── Quality header row ──
        quality_header = ctk.CTkFrame(self, fg_color="transparent")
        quality_header.pack(fill="x", padx=20, pady=(12, 4))

        ctk.CTkLabel(quality_header, text="Quality",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_PRIMARY).pack(side="left")

        # ── Quality list (scrollable) ──
        self.quality_scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG_DARKEST, corner_radius=8,
            height=250, border_width=1, border_color=BORDER_COLOR
        )
        self.quality_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 12))

        self.quality_var = ctk.StringVar(value="")
        self._populate_qualities()

        # ── Bottom bar: filename + buttons ──
        bottom = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=0)
        bottom.pack(fill="x", side="bottom")

        bottom_inner = ctk.CTkFrame(bottom, fg_color="transparent")
        bottom_inner.pack(fill="x", padx=16, pady=12)

        # Filename
        safe_title = re.sub(r'[<>:"/\\|?*]', '', self.item.title)[:60]
        self.filename_entry = ctk.CTkEntry(
            bottom_inner, placeholder_text="filename",
            font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, text_color=TEXT_PRIMARY,
            border_width=1, border_color=BORDER_COLOR,
            height=34
        )
        self.filename_entry.pack(side="left", fill="x", expand=True, padx=(0, 12))
        self.filename_entry.insert(0, f"{safe_title}.mp4")

        ctk.CTkButton(
            bottom_inner, text="Cancel", width=80, height=36,
            font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, hover_color=BG_HOVER,
            text_color=TEXT_PRIMARY, command=self._cancel
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            bottom_inner, text="Download", width=110, height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER,
            text_color="#FFFFFF", command=self._download
        ).pack(side="right")

    def _populate_qualities(self):
        """Build radio buttons from available formats."""
        grouped = self._group_formats(self.item.formats)

        if not grouped:
            ctk.CTkLabel(
                self.quality_scroll,
                text="No format details available. Will download best quality.",
                font=ctk.CTkFont(size=12), text_color=TEXT_DIM
            ).pack(pady=20)
            return

        first = True
        for height, fmt in sorted(grouped.items(), reverse=True):
            label_text = f"{height}p"
            codec = fmt.get("vcodec", "").split(".")[0] or "?"
            acodec = fmt.get("acodec", "").split(".")[0] or "?"
            ext = fmt.get("ext", "mp4").upper()
            fps_val = fmt.get("fps", 0) or 0
            size = fmt.get("filesize", 0) or fmt.get("filesize_approx", 0) or 0

            detail_parts = [f"{ext} · {codec} · {acodec}"]
            if fps_val:
                detail_parts.append(f"{int(fps_val)}fps")
            detail = "    ".join(detail_parts)
            size_str = format_bytes(size) if size else ""

            row = ctk.CTkFrame(self.quality_scroll, fg_color="transparent")
            row.pack(fill="x", padx=8, pady=3)

            fmt_id = fmt.get("format_id", str(height))
            rb = ctk.CTkRadioButton(
                row, text=label_text, variable=self.quality_var,
                value=fmt_id,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=TEXT_PRIMARY,
                fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER,
                border_color=BORDER_LIGHT
            )
            rb.pack(side="left")

            ctk.CTkLabel(
                row, text=detail,
                font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY
            ).pack(side="left", padx=(20, 0))

            if size_str:
                ctk.CTkLabel(
                    row, text=size_str,
                    font=ctk.CTkFont(size=11), text_color=TEXT_DIM
                ).pack(side="right", padx=(0, 4))

            if first:
                self.quality_var.set(fmt_id)
                first = False

    @staticmethod
    def _group_formats(formats_list):
        """Group yt-dlp formats by resolution height, picking best per height."""
        if not formats_list:
            return {}
        video_fmts = [
            f for f in formats_list
            if f.get("vcodec", "none") != "none" and f.get("height")
        ]
        video_fmts.sort(
            key=lambda f: (f.get("height", 0), f.get("filesize", 0) or 0),
            reverse=True
        )
        seen = {}
        for f in video_fmts:
            h = f["height"]
            if h not in seen:
                seen[h] = f
        return seen

    def _cancel(self):
        self.grab_release()
        self.destroy()

    def _download(self):
        fmt_id = self.quality_var.get() or None
        filename = self.filename_entry.get().strip()
        dl_type = self.dl_type_var.get()
        container = self.container_var.get()
        self.grab_release()
        self.destroy()
        self.on_download(self.item, fmt_id, dl_type, container, filename)


# ═══════════════════════════════════════════════════════════
#  SETTINGS DIALOG
# ═══════════════════════════════════════════════════════════

class SettingsPanel(ctk.CTkFrame):
    """Inline settings panel shown inside the main window."""

    def __init__(self, parent, settings: SettingsManager, on_close: Callable):
        super().__init__(parent, fg_color=BG_DARKEST)
        self.settings = settings
        self.on_close = on_close
        self._build_ui()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            header, text="Settings",
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left")

        ctk.CTkButton(
            header, text="✕", width=30, height=30,
            font=ctk.CTkFont(size=14),
            fg_color="transparent", hover_color=BG_HOVER,
            text_color=TEXT_DIM, command=self.on_close
        ).pack(side="right")

        # Tabview
        self.tabs = ctk.CTkTabview(
            self, fg_color=BG_CARD, corner_radius=10,
            segmented_button_fg_color=BG_INPUT,
            segmented_button_selected_color=ACCENT_PRIMARY,
            segmented_button_selected_hover_color=BTN_PRIMARY_HOVER,
            segmented_button_unselected_color=BG_INPUT,
            segmented_button_unselected_hover_color=BG_HOVER
        )
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(12, 20))

        self._build_general_tab()
        self._build_advanced_tab()
        self._build_connection_tab()
        self._build_authorization_tab()

    def _build_general_tab(self):
        tab = self.tabs.add("General")

        ctk.CTkLabel(tab, text="Language",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=TEXT_PRIMARY).pack(anchor="w", pady=(12, 4))

        ctk.CTkOptionMenu(
            tab, values=["English"], height=34,
            font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, button_color=ACCENT_PRIMARY,
            button_hover_color=BTN_PRIMARY_HOVER,
            dropdown_fg_color=BG_INPUT
        ).pack(anchor="w", padx=(0, 0))

        # Separator
        ctk.CTkFrame(tab, fg_color=BORDER_COLOR, height=1).pack(fill="x", pady=16)

        # Open downloads folder
        ctk.CTkButton(
            tab, text="📂  Open Downloads Folder",
            height=36, font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, hover_color=BG_HOVER,
            text_color=TEXT_PRIMARY,
            command=lambda: open_folder(self.settings.get("save_path"))
        ).pack(anchor="w")

    def _build_advanced_tab(self):
        tab = self.tabs.add("Advanced")

        # Simultaneous downloads
        ctk.CTkLabel(tab, text="Simultaneous Downloads",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=TEXT_PRIMARY).pack(anchor="w", pady=(12, 4))

        slider_frame = ctk.CTkFrame(tab, fg_color="transparent")
        slider_frame.pack(fill="x", pady=(0, 4))

        self.sim_val_label = ctk.CTkLabel(
            slider_frame, text=str(self.settings.get("simultaneous_downloads", 2)),
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=ACCENT_PRIMARY, width=30
        )
        self.sim_val_label.pack(side="right")

        self.sim_slider = ctk.CTkSlider(
            slider_frame, from_=1, to=8, number_of_steps=7,
            fg_color=BG_INPUT, progress_color=ACCENT_PRIMARY,
            button_color=ACCENT_TERTIARY, button_hover_color=BTN_PRIMARY_HOVER,
            command=self._on_sim_change
        )
        self.sim_slider.set(self.settings.get("simultaneous_downloads", 2))
        self.sim_slider.pack(side="left", fill="x", expand=True, padx=(0, 12))

        # Labels under slider
        labels_frame = ctk.CTkFrame(tab, fg_color="transparent")
        labels_frame.pack(fill="x")
        for text in ["1\nSafe", "2\nSafe", "4\nStable", "6\nOptimal", "8\nRisky"]:
            ctk.CTkLabel(labels_frame, text=text,
                         font=ctk.CTkFont(size=9), text_color=TEXT_DIM
                         ).pack(side="left", expand=True)

        ctk.CTkFrame(tab, fg_color=BORDER_COLOR, height=1).pack(fill="x", pady=12)

        # Toggle options
        self._add_toggle(tab, "Create subdirectories for playlists", "create_subdirs")
        self._add_toggle(tab, "Skip duplicates in playlists", "skip_duplicates")
        self._add_toggle(tab, "Embed subtitles in video file", "embed_subtitles")

    def _build_connection_tab(self):
        tab = self.tabs.add("Connection")

        ctk.CTkLabel(tab, text="Speed",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=TEXT_PRIMARY).pack(anchor="w", pady=(12, 4))

        self.speed_var = ctk.StringVar(value=self.settings.get("speed_limit", "Unlimited"))
        ctk.CTkOptionMenu(
            tab, variable=self.speed_var, values=SPEED_LIMIT_OPTIONS,
            height=34, font=ctk.CTkFont(size=12),
            fg_color=BG_INPUT, button_color=ACCENT_PRIMARY,
            button_hover_color=BTN_PRIMARY_HOVER,
            dropdown_fg_color=BG_INPUT,
            command=lambda v: self.settings.set("speed_limit", v)
        ).pack(anchor="w")

        ctk.CTkLabel(
            tab, text="You can limit the download speed if you have a slow\nInternet connection.",
            font=ctk.CTkFont(size=11), text_color=TEXT_DIM,
            justify="left"
        ).pack(anchor="w", pady=(8, 0))

    def _build_authorization_tab(self):
        tab = self.tabs.add("Authorization")

        ctk.CTkLabel(tab, text="YouTube",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=ACCENT_PRIMARY).pack(anchor="w", pady=(16, 8))

        ctk.CTkLabel(
            tab,
            text="Authentication uses your Chrome browser cookies.\n"
                 "Make sure Chrome is installed and you are logged\n"
                 "into YouTube for HD formats to work.",
            font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY,
            justify="left"
        ).pack(anchor="w")

        # Status indicator
        status_frame = ctk.CTkFrame(tab, fg_color="transparent")
        status_frame.pack(fill="x", pady=(16, 0))

        self.auth_status = ctk.CTkLabel(
            status_frame, text="●  Using Chrome cookies",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_SUCCESS
        )
        self.auth_status.pack(side="left")

        ctk.CTkButton(
            tab, text="Test Connection", height=34,
            font=ctk.CTkFont(size=12),
            fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER,
            text_color="#FFFFFF",
            command=self._test_auth
        ).pack(anchor="w", pady=(16, 0))

    def _add_toggle(self, parent, label, setting_key):
        """Add a toggle switch row."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)

        ctk.CTkLabel(row, text=label,
                     font=ctk.CTkFont(size=12),
                     text_color=TEXT_PRIMARY).pack(side="left")

        var = ctk.BooleanVar(value=self.settings.get(setting_key, False))
        switch = ctk.CTkSwitch(
            row, text="", variable=var, width=44,
            fg_color=SWITCH_OFF, progress_color=SWITCH_ON,
            button_color=SWITCH_BUTTON,
            command=lambda: self.settings.set(setting_key, var.get())
        )
        switch.pack(side="right")

    def _on_sim_change(self, value):
        val = int(round(value))
        self.sim_val_label.configure(text=str(val))
        self.settings.set("simultaneous_downloads", val)

    def _test_auth(self):
        self.auth_status.configure(text="●  Testing...", text_color=ACCENT_TERTIARY)

        def _test():
            try:
                cmd = get_ytdlp_cmd() + [
                    "--cookies-from-browser", "chrome",
                    "--dump-json", "--no-download",
                    "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    self.after(0, lambda: self.auth_status.configure(
                        text="●  Connected — Chrome cookies working",
                        text_color=COLOR_SUCCESS
                    ))
                else:
                    self.after(0, lambda: self.auth_status.configure(
                        text="●  Failed — check Chrome is logged into YouTube",
                        text_color=COLOR_DANGER
                    ))
            except Exception:
                self.after(0, lambda: self.auth_status.configure(
                    text="●  Error — could not reach YouTube",
                    text_color=COLOR_DANGER
                ))

        threading.Thread(target=_test, daemon=True).start()

    def _close(self):
        self.on_close()


# ═══════════════════════════════════════════════════════════
#  YOUTUBE OAUTH2 (Device Flow)
# ═══════════════════════════════════════════════════════════

# YouTube TV client credentials (public, used by yt-dlp and many open-source tools)
YT_CLIENT_ID = "861556708454-d6dlm3lh05idd8npek18k6be8ba3oc68.apps.googleusercontent.com"
YT_CLIENT_SECRET = "SboVhoG9s0rNafixCSGGKXAT"
YT_TOKEN_FILE = os.path.join(SETTINGS_DIR, "youtube_token.json")


class YouTubeAuth:
    """YouTube OAuth2 device flow auth + Data API helper."""

    def __init__(self):
        self.access_token = None
        self.refresh_token = None
        self.expires_at = 0
        self._load_token()

    def is_linked(self):
        return self.refresh_token is not None

    def _load_token(self):
        try:
            if os.path.exists(YT_TOKEN_FILE):
                with open(YT_TOKEN_FILE, "r") as f:
                    data = json.load(f)
                self.access_token = data.get("access_token")
                self.refresh_token = data.get("refresh_token")
                self.expires_at = data.get("expires_at", 0)
        except Exception:
            pass

    def _save_token(self):
        try:
            os.makedirs(SETTINGS_DIR, exist_ok=True)
            with open(YT_TOKEN_FILE, "w") as f:
                json.dump({
                    "access_token": self.access_token,
                    "refresh_token": self.refresh_token,
                    "expires_at": self.expires_at
                }, f, indent=2)
        except Exception:
            pass

    def unlink(self):
        """Remove stored credentials."""
        self.access_token = None
        self.refresh_token = None
        self.expires_at = 0
        try:
            if os.path.exists(YT_TOKEN_FILE):
                os.remove(YT_TOKEN_FILE)
        except Exception:
            pass

    def start_device_flow(self):
        """Start OAuth2 device flow. Returns (user_code, verification_url, device_code, interval)."""
        import urllib.parse
        data = urllib.parse.urlencode({
            "client_id": YT_CLIENT_ID,
            "scope": "https://www.googleapis.com/auth/youtube.readonly"
        }).encode()
        req = urllib.request.Request(
            "https://oauth2.googleapis.com/device/code",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
        return (
            result["user_code"],
            result["verification_url"],
            result["device_code"],
            result.get("interval", 5)
        )

    def poll_for_token(self, device_code, interval=5, timeout=300):
        """Poll until user authorizes. Returns True on success, False on timeout/error."""
        import urllib.parse
        import time as _time
        deadline = _time.time() + timeout
        while _time.time() < deadline:
            _time.sleep(interval)
            data = urllib.parse.urlencode({
                "client_id": YT_CLIENT_ID,
                "client_secret": YT_CLIENT_SECRET,
                "device_code": device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code"
            }).encode()
            req = urllib.request.Request(
                "https://oauth2.googleapis.com/token",
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    result = json.loads(resp.read())
                self.access_token = result["access_token"]
                self.refresh_token = result.get("refresh_token")
                self.expires_at = _time.time() + result.get("expires_in", 3600)
                self._save_token()
                return True
            except urllib.error.HTTPError as e:
                body = json.loads(e.read())
                error = body.get("error", "")
                if error == "authorization_pending":
                    continue
                elif error == "slow_down":
                    interval += 2
                    continue
                else:
                    return False
            except Exception:
                continue
        return False

    def _ensure_token(self):
        """Refresh access token if expired."""
        import time as _time
        import urllib.parse
        if not self.refresh_token:
            return False
        if _time.time() < self.expires_at - 60:
            return True  # Still valid
        # Refresh
        data = urllib.parse.urlencode({
            "client_id": YT_CLIENT_ID,
            "client_secret": YT_CLIENT_SECRET,
            "refresh_token": self.refresh_token,
            "grant_type": "refresh_token"
        }).encode()
        req = urllib.request.Request(
            "https://oauth2.googleapis.com/token",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
            self.access_token = result["access_token"]
            self.expires_at = _time.time() + result.get("expires_in", 3600)
            self._save_token()
            return True
        except Exception:
            return False

    def get_playlist_video_urls(self, playlist_id="LL", max_results=200):
        """Fetch video URLs from a playlist using YouTube Data API v3."""
        if not self._ensure_token():
            return None
        urls = []
        page_token = ""
        while len(urls) < max_results:
            api_url = (
                f"https://www.googleapis.com/youtube/v3/playlistItems"
                f"?part=contentDetails&playlistId={playlist_id}"
                f"&maxResults=50"
            )
            if page_token:
                api_url += f"&pageToken={page_token}"
            req = urllib.request.Request(api_url, headers={
                "Authorization": f"Bearer {self.access_token}"
            })
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read())
                for item in data.get("items", []):
                    vid_id = item.get("contentDetails", {}).get("videoId")
                    if vid_id:
                        urls.append(f"https://www.youtube.com/watch?v={vid_id}")
                page_token = data.get("nextPageToken", "")
                if not page_token:
                    break
            except Exception:
                break
        return urls


# ═══════════════════════════════════════════════════════════
#  CONTROL PANEL
# ═══════════════════════════════════════════════════════════

class ControlPanel(ctk.CTkFrame):
    """Inline control panel — YouTube account linking, Download Liked/Watch Later."""

    def __init__(self, parent, app, on_close: Callable):
        super().__init__(parent, fg_color=BG_DARKEST)
        self.app = app
        self.on_close = on_close
        self.yt_auth = app.yt_auth
        self._linking = False
        self._build_ui()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            header, text="Control Panel",
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(side="left")

        ctk.CTkButton(
            header, text="✕", width=30, height=30,
            font=ctk.CTkFont(size=14),
            fg_color="transparent", hover_color=BG_HOVER,
            text_color=TEXT_DIM, command=self.on_close
        ).pack(side="right")

        # Content area
        content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=16)

        # ── YouTube Section ──
        yt_frame = ctk.CTkFrame(content, fg_color=BG_CARD, corner_radius=12)
        yt_frame.pack(fill="x", pady=(0, 12))

        yt_inner = ctk.CTkFrame(yt_frame, fg_color="transparent")
        yt_inner.pack(fill="x", padx=20, pady=20)

        # YouTube icon
        ctk.CTkButton(
            yt_inner, text="▶", width=50, height=50, corner_radius=12,
            font=ctk.CTkFont(size=20, weight="bold"),
            fg_color="#FF0000", hover_color="#FF0000",
            text_color="#FFFFFF", state="disabled"
        ).pack(pady=(0, 8))

        # Connection status
        self.yt_status = ctk.CTkLabel(
            yt_inner, text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_SECONDARY
        )
        self.yt_status.pack(pady=(4, 8))

        self.yt_desc = ctk.CTkLabel(
            yt_inner, text="",
            font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY,
            justify="center"
        )
        self.yt_desc.pack(pady=(0, 12))

        # Link / Unlink button
        self.link_btn = ctk.CTkButton(
            yt_inner, text="", height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER,
            text_color="#FFFFFF", corner_radius=6,
            command=self._toggle_link
        )
        self.link_btn.pack(pady=(0, 4))

        # OAuth device code display (hidden by default)
        self.oauth_frame = ctk.CTkFrame(yt_inner, fg_color=BG_INPUT, corner_radius=8)
        # Not packed initially

        self.oauth_url_label = ctk.CTkLabel(
            self.oauth_frame, text="",
            font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY,
            justify="center"
        )
        self.oauth_url_label.pack(padx=16, pady=(12, 4))

        self.oauth_code_label = ctk.CTkLabel(
            self.oauth_frame, text="",
            font=ctk.CTkFont(family=FONT_MONO, size=22, weight="bold"),
            text_color=ACCENT_TERTIARY
        )
        self.oauth_code_label.pack(padx=16, pady=(0, 4))

        self.oauth_hint = ctk.CTkLabel(
            self.oauth_frame, text="Waiting for authorization...",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM
        )
        self.oauth_hint.pack(padx=16, pady=(0, 12))

        # Update status based on current auth state
        self._update_auth_display()

        # ── Quick Actions Section ──
        actions_label = ctk.CTkLabel(
            content, text="Quick Actions",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=TEXT_PRIMARY, anchor="w"
        )
        actions_label.pack(fill="x", pady=(8, 8))

        ctk.CTkLabel(
            content,
            text="Requires YouTube account to be linked",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM, anchor="w"
        ).pack(fill="x", pady=(0, 4))

        # Download Liked Videos
        self._make_action_button(
            content,
            icon="♡",
            title='Download "Liked" Videos',
            subtitle="Downloads your YouTube Liked videos playlist",
            command=self._download_liked
        )

        # Download Watch Later
        self._make_action_button(
            content,
            icon="◷",
            title='Download "Watch Later"',
            subtitle="Downloads your YouTube Watch Later playlist",
            command=self._download_watch_later
        )

        # ── Preferences shortcut ──
        ctk.CTkFrame(content, fg_color=BORDER_COLOR, height=1,
                     corner_radius=0).pack(fill="x", padx=8, pady=8)

        self._make_action_button(
            content,
            icon="⚙",
            title="Preferences",
            subtitle="Open app settings",
            command=lambda: (self.on_close(), self.app._open_settings())
        )

    def _make_action_button(self, parent, icon, title, subtitle, command):
        """Create a styled action row."""
        btn_frame = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                                  cursor="hand2")
        btn_frame.pack(fill="x", pady=3)

        inner = ctk.CTkFrame(btn_frame, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)

        # Icon
        ctk.CTkLabel(
            inner, text=icon, width=36,
            font=ctk.CTkFont(size=18),
            text_color=ACCENT_PRIMARY
        ).pack(side="left", padx=(0, 12))

        # Text
        text_frame = ctk.CTkFrame(inner, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            text_frame, text=title,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            text_color=TEXT_PRIMARY, anchor="w"
        ).pack(fill="x")

        ctk.CTkLabel(
            text_frame, text=subtitle,
            font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY, anchor="w"
        ).pack(fill="x")

        # Make entire row clickable
        for widget in [btn_frame, inner, text_frame] + list(inner.winfo_children()) + list(text_frame.winfo_children()):
            widget.bind("<Button-1>", lambda e, c=command: c())

    def _update_auth_display(self):
        """Update the YouTube section based on auth state."""
        if self.yt_auth.is_linked():
            self.yt_status.configure(
                text="●  YouTube Account Linked",
                text_color=COLOR_SUCCESS
            )
            self.yt_desc.configure(
                text="Your YouTube account is linked.\n"
                     "Liked Videos and Watch Later are available."
            )
            self.link_btn.configure(
                text="Unlink Account",
                fg_color=COLOR_DANGER, hover_color="#FF7777"
            )
        else:
            self.yt_status.configure(
                text="●  Not Linked",
                text_color=TEXT_DIM
            )
            self.yt_desc.configure(
                text="Link your YouTube account to download\n"
                     "Liked Videos and Watch Later playlists."
            )
            self.link_btn.configure(
                text="Link YouTube Account",
                fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER
            )

    def _toggle_link(self):
        """Link or unlink YouTube account."""
        if self.yt_auth.is_linked():
            self.yt_auth.unlink()
            self.oauth_frame.pack_forget()
            self._update_auth_display()
        elif not self._linking:
            self._start_oauth_flow()

    def _start_oauth_flow(self):
        """Start OAuth2 device code flow."""
        self._linking = True
        self.link_btn.configure(text="Linking...", state="disabled")

        def _flow():
            try:
                user_code, verify_url, device_code, interval = self.yt_auth.start_device_flow()

                # Show the code to the user
                def _show_code():
                    self.oauth_frame.pack(fill="x", pady=(8, 0))
                    self.oauth_url_label.configure(
                        text=f"Go to: {verify_url}"
                    )
                    self.oauth_code_label.configure(text=user_code)
                    self.oauth_hint.configure(text="Enter the code above, then authorize.")
                    # Also open the URL in browser
                    import webbrowser
                    webbrowser.open(verify_url)
                self.app.after(0, _show_code)

                # Poll for authorization
                success = self.yt_auth.poll_for_token(device_code, interval)

                def _done():
                    self._linking = False
                    self.oauth_frame.pack_forget()
                    self.link_btn.configure(state="normal")
                    if success:
                        self._update_auth_display()
                    else:
                        self.yt_status.configure(
                            text="●  Authorization failed or timed out",
                            text_color=COLOR_DANGER
                        )
                        self.link_btn.configure(
                            text="Link YouTube Account",
                            fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER
                        )
                self.app.after(0, _done)

            except Exception as e:
                def _err():
                    self._linking = False
                    self.oauth_frame.pack_forget()
                    self.link_btn.configure(state="normal")
                    self.yt_status.configure(
                        text=f"●  Error: {str(e)[:50]}",
                        text_color=COLOR_DANGER
                    )
                    self.link_btn.configure(
                        text="Link YouTube Account",
                        fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER
                    )
                self.app.after(0, _err)

        threading.Thread(target=_flow, daemon=True).start()

    def _download_liked(self):
        """Queue all Liked videos for download via YouTube API."""
        if not self.yt_auth.is_linked():
            self.yt_status.configure(
                text="●  Link your account first",
                text_color=COLOR_WARNING
            )
            return
        self.on_close()
        self.app._download_playlist_oauth("LL", "Liked Videos")

    def _download_watch_later(self):
        """Queue all Watch Later videos for download via YouTube API."""
        if not self.yt_auth.is_linked():
            self.yt_status.configure(
                text="●  Link your account first",
                text_color=COLOR_WARNING
            )
            return
        self.on_close()
        self.app._download_playlist_oauth("WL", "Watch Later")


# ═══════════════════════════════════════════════════════════
#  QUEUE ITEM WIDGET
# ═══════════════════════════════════════════════════════════

class QueueItemWidget(ctk.CTkFrame):
    """Single download item row in the queue."""

    def __init__(self, parent, item: DownloadItem, app):
        super().__init__(parent, fg_color=BG_CARD, corner_radius=8, height=70,
                         border_width=1, border_color=BORDER_COLOR)
        self.item = item
        self.app = app
        self.pack_propagate(False)

        self._build_ui()

        # Right-click menu
        self.bind("<Button-2>", self._show_context_menu)
        self.bind("<Control-Button-1>", self._show_context_menu)

    def _build_ui(self):
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=10, pady=8)

        # Thumbnail container (for progress overlay)
        import tkinter as tk
        self.thumb_container = ctk.CTkFrame(inner, fg_color=BG_INPUT,
                                             width=80, height=45, corner_radius=4)
        self.thumb_container.pack(side="left", padx=(0, 10))
        self.thumb_container.pack_propagate(False)

        self.thumb_label = ctk.CTkLabel(
            self.thumb_container, text="", width=80, height=45,
            fg_color="transparent", corner_radius=4
        )
        self.thumb_label.pack(fill="both", expand=True)

        # Canvas overlay for circular progress (hidden by default)
        self.progress_canvas = tk.Canvas(
            self.thumb_container, width=80, height=45,
            bg="black", highlightthickness=0
        )
        self._progress_arc = None
        self._progress_text = None

        # Action buttons on the right (hidden until done)
        self.action_frame = ctk.CTkFrame(inner, fg_color="transparent", width=60)
        # Not packed yet — shown only when download is done

        self.folder_btn = ctk.CTkButton(
            self.action_frame, text="📂", width=32, height=32,
            font=ctk.CTkFont(size=14),
            fg_color=BG_INPUT, hover_color=BG_HOVER,
            corner_radius=6, border_width=1, border_color=BORDER_COLOR,
            command=self._open_folder
        )
        self.folder_btn.pack(side="left", padx=(0, 4))

        self.menu_btn = ctk.CTkButton(
            self.action_frame, text="⋮", width=32, height=32,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=BG_INPUT, hover_color=BG_HOVER,
            corner_radius=6, border_width=1, border_color=BORDER_COLOR,
            command=self._show_three_dot_menu
        )
        self.menu_btn.pack(side="left")

        # Paused state tracking
        self._paused = False

        # Text content
        text_frame = ctk.CTkFrame(inner, fg_color="transparent")
        text_frame.pack(side="left", fill="both", expand=True)

        self.title_label = ctk.CTkLabel(
            text_frame, text=self.item.url[:70],
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            text_color=TEXT_PRIMARY, anchor="w"
        )
        self.title_label.pack(fill="x")

        self.status_label = ctk.CTkLabel(
            text_frame, text="Retrieving information...",
            font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY, anchor="w"
        )
        self.status_label.pack(fill="x", pady=(2, 0))

        # Progress bar (hidden by default)
        self.progress_bar = ctk.CTkProgressBar(
            text_frame, height=4,
            fg_color=PROGRESS_FG, progress_color=PROGRESS_FILL,
            corner_radius=2
        )
        self.progress_bar.set(0)
        # Don't pack yet — shown only during download

    def set_info(self, title, thumbnail_image=None):
        """Update with fetched video info."""
        self.title_label.configure(text=title[:80])
        if thumbnail_image:
            self.thumb_label.configure(image=thumbnail_image, text="")

    def set_status(self, status, detail=""):
        """Update the visual status."""
        self.item.status = status

        if status == "retrieving":
            self.status_label.configure(
                text="Retrieving information...", text_color=TEXT_SECONDARY
            )
            self.progress_bar.pack_forget()

        elif status == "downloading":
            self.status_label.configure(text=detail or "Starting download...",
                                        text_color=ACCENT_SECONDARY)
            self.progress_bar.pack(fill="x", pady=(4, 0))
            self.progress_bar.set(0)
            # Show only ⋮ button during download (no folder btn)
            self.folder_btn.pack_forget()
            self.action_frame.pack(side="right", padx=(8, 0))
            self.menu_btn.pack(side="left")

        elif status == "done":
            self.status_label.configure(text=detail, text_color=TEXT_SECONDARY)
            self.progress_bar.pack_forget()
            self.configure(border_color=COLOR_SUCCESS)
            self._hide_progress_ring()
            # Show folder + menu buttons
            self.folder_btn.pack(side="left", padx=(0, 4))
            self.action_frame.pack(side="right", padx=(8, 0))

        elif status == "failed":
            self.status_label.configure(
                text=detail or "Download failed", text_color=COLOR_DANGER
            )
            self.progress_bar.pack_forget()
            self.configure(border_color=COLOR_DANGER)
            self._hide_progress_ring()
            # Show ⋮ for remove options
            self.folder_btn.pack_forget()
            self.action_frame.pack(side="right", padx=(8, 0))

    def update_progress(self, percent, speed="", eta="", downloaded=0, total=0):
        """Update progress display during download."""
        self.item.progress = percent
        self.progress_bar.set(percent / 100)

        # Draw circular progress overlay on thumbnail
        self._draw_progress_ring(percent)

        parts = [f"{percent:.0f}% downloaded"]
        if downloaded and total:
            parts.append(f"{format_bytes(downloaded)} of {format_bytes(total)}")
        if eta:
            parts.append(f"{eta} left")
        if speed:
            parts.append(speed)

        self.status_label.configure(text=" · ".join(parts), text_color=ACCENT_SECONDARY)

    def _draw_progress_ring(self, percent):
        """Draw a circular progress ring overlay on the thumbnail."""
        c = self.progress_canvas
        # Show canvas overlay
        c.place(relx=0, rely=0, relwidth=1, relheight=1)

        c.delete("all")

        w, h = 80, 45
        # Semi-transparent dark overlay effect
        c.configure(bg="#1a1a1a")

        # Draw ring in center
        cx, cy = w // 2, h // 2
        r = 16  # Ring radius
        thickness = 3

        # Background ring (dark)
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                       outline="#444444", width=thickness)

        # Progress arc
        extent = -(percent / 100) * 360
        c.create_arc(cx - r, cy - r, cx + r, cy + r,
                      start=90, extent=extent,
                      outline=ACCENT_SECONDARY, width=thickness, style="arc")

        # Percentage text in center
        c.create_text(cx, cy, text=f"{percent:.0f}%",
                       fill=ACCENT_TERTIARY,
                       font=(FONT_FAMILY, 9, "bold"))

    def _hide_progress_ring(self):
        """Hide the circular progress overlay."""
        self.progress_canvas.place_forget()

    def _show_context_menu(self, event):
        """Right-click context menu (same as three-dot, but positioned at cursor)."""
        self._open_menu_at(event.x_root, event.y_root)

    def _show_three_dot_menu(self):
        """Three-dot button menu — positioned near the button."""
        x = self.menu_btn.winfo_rootx()
        y = self.menu_btn.winfo_rooty() + self.menu_btn.winfo_height()
        self._open_menu_at(x, y)

    def _open_menu_at(self, x, y):
        """Open the action menu at a specific screen position."""
        menu = ctk.CTkToplevel(self)
        menu.overrideredirect(True)
        menu.configure(fg_color=BG_CARD)
        menu.attributes("-topmost", True)

        def _close_menu():
            try:
                menu.destroy()
            except Exception:
                pass

        menu.bind("<FocusOut>", lambda e: _close_menu())

        # Different menu items depending on status
        if self.item.status == "downloading":
            pause_text = "Resume" if self._paused else "Pause"
            items = [
                (pause_text, self._toggle_pause),
                ("Copy Link Address", self._copy_url),
                ("Open Link in Browser", self._open_in_browser),
                (None, None),
                ("Pause All", lambda: self.app._pause_all()),
                ("Resume All", lambda: self.app._resume_all()),
                (None, None),
                ("Paste Link", lambda: self.app._on_paste_link()),
                ("Remove from List", lambda: self.app._remove_item(self)),
                ("Remove All from List", lambda: self.app._remove_all_items()),
            ]
        else:
            # Done / failed / other states
            items = [
                ("Show in Finder", self._show_in_finder),
                ("Copy Link Address", self._copy_url),
                ("Open Link in Browser", self._open_in_browser),
                ("Paste Link", lambda: self.app._on_paste_link()),
                (None, None),
                ("Remove from List", lambda: self.app._remove_item(self)),
                ("Delete File", self._delete_file),
                ("Remove All from List", lambda: self.app._remove_all_items()),
            ]

        for text, cmd in items:
            if text is None:
                ctk.CTkFrame(menu, fg_color=BORDER_COLOR, height=1,
                             corner_radius=0).pack(fill="x", padx=8, pady=4)
                continue
            ctk.CTkButton(
                menu, text=text, height=30,
                font=ctk.CTkFont(size=12),
                fg_color="transparent", hover_color=BG_HOVER,
                text_color=TEXT_PRIMARY, anchor="w",
                command=lambda c=cmd, m=menu: (c(), m.destroy())
            ).pack(fill="x", padx=4, pady=1)

        menu.update_idletasks()
        w = 220
        h = menu.winfo_reqheight()
        menu.geometry(f"{w}x{h}+{x}+{y}")
        menu.focus_force()

    def _open_folder(self):
        """Open folder containing the downloaded file."""
        if self.item.output_path and os.path.exists(self.item.output_path):
            folder = os.path.dirname(self.item.output_path)
            open_folder(folder)
        else:
            open_folder(self.app.settings.get("save_path"))

    def _show_in_finder(self):
        """Reveal file in Finder (macOS) or file manager."""
        if self.item.output_path and os.path.exists(self.item.output_path):
            if platform.system() == "Darwin":
                subprocess.Popen(["open", "-R", self.item.output_path])
            else:
                open_folder(os.path.dirname(self.item.output_path))
        else:
            open_folder(self.app.settings.get("save_path"))

    def _copy_url(self):
        self.app.clipboard_clear()
        self.app.clipboard_append(self.item.url)

    def _open_in_browser(self):
        """Open the video URL in the default browser."""
        import webbrowser
        webbrowser.open(self.item.url)

    def _toggle_pause(self):
        """Pause or resume the download process using SIGSTOP/SIGCONT."""
        import signal
        proc = self.app.active_processes.get(id(self.item))
        if not proc:
            return
        if self._paused:
            proc.send_signal(signal.SIGCONT)
            self._paused = False
            self.status_label.configure(text_color=ACCENT_SECONDARY)
        else:
            proc.send_signal(signal.SIGSTOP)
            self._paused = True
            self.status_label.configure(
                text=f"Paused · {self.item.progress:.0f}%",
                text_color=ACCENT_TERTIARY
            )

    def _delete_file(self):
        """Delete the downloaded file from disk and remove from list."""
        if self.item.output_path and os.path.exists(self.item.output_path):
            try:
                os.remove(self.item.output_path)
            except Exception:
                pass
        self.app._remove_item(self)


# ═══════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════

class VideoDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_MIN_W, WINDOW_MIN_H)
        self.configure(fg_color=BG_DARKEST)

        self.settings = SettingsManager()
        self.yt_auth = YouTubeAuth()
        self.queue_items: list[DownloadItem] = []
        self.queue_widgets: list[QueueItemWidget] = []
        self.active_processes: dict[int, subprocess.Popen] = {}
        self.executor = ThreadPoolExecutor(
            max_workers=self.settings.get("simultaneous_downloads", 2)
        )
        self.current_filter = "All"

        self._build_toolbar()
        self._build_filter_bar()
        self._build_queue_area()
        self._build_status_bar()

        # Keyboard shortcut: Cmd+V to paste link
        self.bind("<Command-v>", lambda e: self._on_paste_link())

        # Cleanup on close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─── Toolbar ───

    def _build_toolbar(self):
        toolbar = ctk.CTkFrame(self, fg_color=BG_DARK, height=50, corner_radius=0,
                               border_width=0)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)
        # Separator line under toolbar
        ctk.CTkFrame(self, fg_color=BORDER_COLOR, height=1, corner_radius=0).pack(fill="x")

        inner = ctk.CTkFrame(toolbar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=6)

        # Paste Link button
        self.paste_btn = ctk.CTkButton(
            inner, text="📋  Paste Link",
            width=140, height=36,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color=ACCENT_PRIMARY, hover_color=BTN_PRIMARY_HOVER,
            text_color="#FFFFFF", corner_radius=6,
            command=self._on_paste_link
        )
        self.paste_btn.pack(side="left")

        # Smart Mode toggle
        self.smart_mode_var = ctk.BooleanVar(
            value=self.settings.get("smart_mode", True)
        )
        self.smart_switch = ctk.CTkSwitch(
            inner, text="", variable=self.smart_mode_var,
            width=44, fg_color=SWITCH_OFF,
            progress_color=SWITCH_ON,
            button_color=SWITCH_BUTTON,
            command=self._toggle_smart_mode
        )
        self.smart_switch.pack(side="left", padx=(16, 8))

        # Smart Mode ON: dropdown options
        self.smart_options = ctk.CTkFrame(inner, fg_color="transparent")

        # Download type
        ctk.CTkLabel(self.smart_options, text="Download",
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_DIM).pack(side="left", padx=(0, 2))

        self.dl_type_var = ctk.StringVar(
            value=self.settings.get("download_type", "Video")
        )
        ctk.CTkOptionMenu(
            self.smart_options, variable=self.dl_type_var,
            values=DOWNLOAD_TYPE_OPTIONS,
            width=90, height=30, font=ctk.CTkFont(size=11),
            fg_color=BG_INPUT, button_color=BG_ELEVATED,
            button_hover_color=BG_HOVER,
            dropdown_fg_color=BG_INPUT,
            command=lambda v: self.settings.set("download_type", v)
        ).pack(side="left", padx=(0, 12))

        # Quality
        ctk.CTkLabel(self.smart_options, text="Quality",
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_DIM).pack(side="left", padx=(0, 2))

        self.quality_var = ctk.StringVar(
            value=self.settings.get("quality", "Best Available")
        )
        ctk.CTkOptionMenu(
            self.smart_options, variable=self.quality_var,
            values=QUALITY_OPTIONS,
            width=110, height=30, font=ctk.CTkFont(size=11),
            fg_color=BG_INPUT, button_color=BG_ELEVATED,
            button_hover_color=BG_HOVER,
            dropdown_fg_color=BG_INPUT,
            command=lambda v: self.settings.set("quality", v)
        ).pack(side="left", padx=(0, 12))

        # Format
        ctk.CTkLabel(self.smart_options, text="For",
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_DIM).pack(side="left", padx=(0, 2))

        self.format_var = ctk.StringVar(
            value=self.settings.get("format", "MP4")
        )
        ctk.CTkOptionMenu(
            self.smart_options, variable=self.format_var,
            values=FORMAT_OPTIONS,
            width=70, height=30, font=ctk.CTkFont(size=11),
            fg_color=BG_INPUT, button_color=BG_ELEVATED,
            button_hover_color=BG_HOVER,
            dropdown_fg_color=BG_INPUT,
            command=lambda v: self.settings.set("format", v)
        ).pack(side="left", padx=(0, 12))

        # Save to
        ctk.CTkLabel(self.smart_options, text="Save to",
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_DIM).pack(side="left", padx=(0, 2))

        save_display = shorten_path(self.settings.get("save_path", "~/Downloads"))
        self.save_var = ctk.StringVar(value=save_display)
        save_options = [shorten_path(p) for p in SAVE_PRESETS] + ["Browse..."]
        self.save_menu = ctk.CTkOptionMenu(
            self.smart_options, variable=self.save_var,
            values=save_options,
            width=140, height=30, font=ctk.CTkFont(size=11),
            fg_color=BG_INPUT, button_color=BG_ELEVATED,
            button_hover_color=BG_HOVER,
            dropdown_fg_color=BG_INPUT,
            command=self._on_save_path_change
        )
        self.save_menu.pack(side="left", padx=(0, 12))

        # OS Platform selector
        self.os_var = ctk.StringVar(
            value=self.settings.get("os_platform", "macOS")
        )
        self.os_menu = ctk.CTkOptionMenu(
            self.smart_options, variable=self.os_var,
            values=OS_OPTIONS,
            width=85, height=30, font=ctk.CTkFont(size=11),
            fg_color=BG_INPUT, button_color=BG_ELEVATED,
            button_hover_color=BG_HOVER,
            dropdown_fg_color=BG_INPUT,
            command=self._on_os_change
        )
        self.os_menu.pack(side="left")

        # Smart Mode OFF: message
        self.smart_off_label = ctk.CTkLabel(
            inner,
            text="Enable Smart Mode to download links in one click",
            font=ctk.CTkFont(size=12), text_color=TEXT_DIM
        )

        # Right side icons
        right_frame = ctk.CTkFrame(inner, fg_color="transparent")
        right_frame.pack(side="right")

        # Settings gear
        ctk.CTkButton(
            right_frame, text="⚙", width=34, height=34,
            font=ctk.CTkFont(size=16),
            fg_color="transparent", hover_color=BG_HOVER,
            text_color=TEXT_SECONDARY,
            command=self._open_settings
        ).pack(side="left", padx=2)

        # Control Panel
        ctk.CTkButton(
            right_frame, text="☰", width=34, height=34,
            font=ctk.CTkFont(size=16),
            fg_color="transparent", hover_color=BG_HOVER,
            text_color=TEXT_SECONDARY,
            command=self._open_control_panel
        ).pack(side="left", padx=2)

        # Apply initial smart mode state
        self._toggle_smart_mode()

    # ─── Filter Bar ───

    def _build_filter_bar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_CARD, height=36, corner_radius=0,
                           border_width=0)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        # Separator line under filter bar
        ctk.CTkFrame(self, fg_color=BORDER_COLOR, height=1, corner_radius=0).pack(fill="x")

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12)

        # Segmented button for filters
        self.filter_seg = ctk.CTkSegmentedButton(
            inner, values=["All", "Video", "Audio", "Playlists"],
            font=ctk.CTkFont(size=11),
            fg_color=BG_INPUT,
            selected_color=ACCENT_PRIMARY,
            selected_hover_color=BTN_PRIMARY_HOVER,
            unselected_color=BG_INPUT,
            unselected_hover_color=BG_HOVER,
            text_color=TEXT_PRIMARY,
            command=self._on_filter_change
        )
        self.filter_seg.set("All")
        self.filter_seg.pack(side="left", pady=4)

        # Item count
        self.item_count_label = ctk.CTkLabel(
            inner, text="0 items",
            font=ctk.CTkFont(size=11), text_color=TEXT_DIM
        )
        self.item_count_label.pack(side="right")

    # ─── Queue Area ───

    def _build_queue_area(self):
        self.queue_container = ctk.CTkFrame(self, fg_color=BG_DARKEST, corner_radius=0)
        self.queue_container.pack(fill="both", expand=True)

        # Scrollable queue list
        self.queue_scroll = ctk.CTkScrollableFrame(
            self.queue_container, fg_color=BG_DARKEST
        )

        # Empty state (shown when no downloads)
        self.empty_state = ctk.CTkFrame(self.queue_container, fg_color="transparent")
        ctk.CTkLabel(
            self.empty_state,
            text="No downloads yet",
            font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold"),
            text_color=TEXT_DIM
        ).pack(pady=(100, 8))
        ctk.CTkLabel(
            self.empty_state,
            text="Copy a video link and click Paste Link to start downloading",
            font=ctk.CTkFont(size=12), text_color=TEXT_DIM
        ).pack()

        # Settings panel (hidden by default)
        self.settings_panel = SettingsPanel(
            self.queue_container, self.settings, on_close=self._close_settings
        )
        self.showing_settings = False

        # Control panel (hidden by default)
        self.control_panel = ControlPanel(
            self.queue_container, app=self, on_close=self._close_control_panel
        )
        self.showing_control_panel = False

        # Show empty state by default
        self._show_browser_or_queue()

    def _hide_all_views(self):
        """Hide all views in the queue container."""
        self.queue_scroll.pack_forget()
        self.empty_state.pack_forget()
        self.settings_panel.pack_forget()
        self.control_panel.pack_forget()

    def _show_browser_or_queue(self):
        self._hide_all_views()
        if self.showing_settings:
            self.settings_panel.pack(fill="both", expand=True)
        elif self.showing_control_panel:
            self.control_panel.pack(fill="both", expand=True)
        elif self.queue_widgets:
            self.queue_scroll.pack(fill="both", expand=True, padx=8, pady=4)
        else:
            self.empty_state.pack(fill="both", expand=True)

    # ─── Status Bar ───

    def _build_status_bar(self):
        # Separator line above status bar
        ctk.CTkFrame(self, fg_color=BORDER_COLOR, height=1, corner_radius=0).pack(fill="x", side="bottom")
        bar = ctk.CTkFrame(self, fg_color=BG_DARK, height=28, corner_radius=0)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12)

        self.status_label = ctk.CTkLabel(
            inner, text=f"Powered by yt-dlp + ffmpeg  ·  v{APP_VERSION}",
            font=ctk.CTkFont(size=10), text_color=TEXT_DIM
        )
        self.status_label.pack(side="left")

        self.active_count_label = ctk.CTkLabel(
            inner, text="",
            font=ctk.CTkFont(size=10), text_color=ACCENT_SECONDARY
        )
        self.active_count_label.pack(side="right", padx=(0, 8))

        # Home button — returns to queue view from settings/control panel
        self.home_btn = ctk.CTkButton(
            inner, text="🏠", width=28, height=22,
            font=ctk.CTkFont(size=13),
            fg_color=BG_INPUT, hover_color=BG_HOVER,
            text_color=TEXT_PRIMARY, corner_radius=4,
            command=self._go_home
        )
        self.home_btn.pack(side="right", padx=(0, 4))

    # ═══════════════════════════════════════
    #  CORE LOGIC
    # ═══════════════════════════════════════

    def _on_paste_link(self):
        """Main entry point: paste a URL and start processing."""
        try:
            url = self.clipboard_get().strip()
        except Exception:
            return
        if not url.startswith("http"):
            return
        self._download_url(url)

    def _download_url(self, url):
        """Add a URL to the queue and start downloading."""
        dl_type = self.dl_type_var.get() if self.smart_mode_var.get() else "Video"
        item = DownloadItem(url=url, status="retrieving", download_type=dl_type)
        self.queue_items.append(item)

        widget = QueueItemWidget(self.queue_scroll, item, app=self)
        widget.pack(fill="x", pady=3, padx=4)
        self.queue_widgets.append(widget)

        # Switch to queue view
        self._show_browser_or_queue()
        self._update_item_count()

        if self.smart_mode_var.get():
            self.executor.submit(self._smart_download, item, widget)
        else:
            self.executor.submit(self._fetch_and_show_dialog, item, widget)

    def _smart_download(self, item, widget):
        """Fetch info and immediately download with toolbar settings."""
        # Step 1: Get video info
        info = self._fetch_video_info(item, widget)
        if not info:
            return

        # Step 2: Build command and download
        cmd = self._build_command(item)
        self._run_download(item, widget, cmd)

    def _fetch_and_show_dialog(self, item, widget):
        """Fetch full info including formats, then show download dialog."""
        info = self._fetch_video_info(item, widget, get_formats=True)
        if not info:
            return

        # Show dialog on main thread
        self.after(0, lambda: self._open_download_dialog(item, widget))

    def _fetch_video_info(self, item, widget, get_formats=False):
        """Fetch video metadata via yt-dlp. Returns info dict or None."""
        try:
            cmd = get_ytdlp_cmd() + [
                "--dump-json", "--no-download",
                "--cookies-from-browser", "chrome",
                "--no-playlist",
                item.url
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            if result.returncode != 0:
                self.after(0, lambda: widget.set_status(
                    "failed", f"Could not fetch: {result.stderr[:80]}"
                ))
                return None

            info = json.loads(result.stdout.strip().split("\n")[0])

            # Update item
            item.title = info.get("title", "Unknown")
            item.duration = info.get("duration", 0) or 0
            item.duration_str = format_duration(item.duration)
            item.thumbnail_url = info.get("thumbnail", "")
            item.uploader = info.get("uploader", "") or info.get("channel", "")
            item.filesize = info.get("filesize_approx", 0) or 0
            item.filesize_str = format_bytes(item.filesize)

            if get_formats:
                item.formats = info.get("formats", [])

            # Extract resolution/codec from best format
            fmts = info.get("formats", [])
            if fmts:
                best_video = None
                for f in reversed(fmts):
                    if f.get("vcodec", "none") != "none" and f.get("height"):
                        best_video = f
                        break
                if best_video:
                    item.resolution = f"{best_video.get('height', '?')}p"
                    item.fps = best_video.get("fps", 0) or 0
                    vcodec = best_video.get("vcodec", "").split(".")[0]
                    item.codec = vcodec

                best_audio = None
                for f in reversed(fmts):
                    if f.get("acodec", "none") != "none":
                        best_audio = f
                        break
                acodec = best_audio.get("acodec", "").split(".")[0] if best_audio else ""
                ext = info.get("ext", "mp4").upper()
                item.format_info = f"{ext} · {item.codec} · {acodec}".strip(" · ")

            # Update widget on main thread
            self.after(0, lambda: widget.set_info(item.title))

            # Load thumbnail
            if item.thumbnail_url:
                ThumbnailLoader.load_async(
                    item.thumbnail_url, self,
                    lambda img: widget.set_info(item.title, img)
                )

            return info

        except subprocess.TimeoutExpired:
            self.after(0, lambda: widget.set_status("failed", "Timed out fetching info"))
            return None
        except Exception as e:
            self.after(0, lambda: widget.set_status("failed", f"Error: {str(e)[:60]}"))
            return None

    def _build_command(self, item, format_id=None, dl_type=None, container=None):
        """Build yt-dlp download command."""
        dl_type = dl_type or self.dl_type_var.get()
        container = container or self.format_var.get()
        quality = self.quality_var.get()

        cmd = get_ytdlp_cmd() + [
            "--newline", "--progress", "--no-playlist",
            "--cookies-from-browser", "chrome"
        ]

        # OS-specific codec preference
        os_platform = self.settings.get("os_platform", "macOS")

        if format_id:
            # Specific format from dialog — merge with best audio
            cmd += ["-f", f"{format_id}+bestaudio/best"]
        elif dl_type == "Audio":
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
        elif dl_type == "Subtitles":
            cmd += ["--write-subs", "--sub-langs", "all", "--skip-download"]
        else:
            # Video: use quality setting with OS-aware codec preference
            height_map = {
                "Best Available": "4320", "UHD 8K": "4320", "HD 4K": "2160",
                "HQ 2K": "1440", "1080p": "1080", "720p": "720",
                "480p": "480", "360p": "360", "240p": "240"
            }
            height = height_map.get(quality, "4320")
            if os_platform == "Windows":
                # Prefer H.264 for maximum Windows compatibility
                format_str = (
                    f"bestvideo[height<={height}][vcodec^=avc]+bestaudio[acodec^=mp4a]/"
                    f"bestvideo[height<={height}]+bestaudio/"
                    f"bestvideo+bestaudio/best"
                )
            else:
                # macOS: can handle any codec well
                format_str = (
                    f"bestvideo[height<={height}]+bestaudio/"
                    f"bestvideo+bestaudio/best"
                )
            cmd += ["-f", format_str]

        # Container format
        if dl_type == "Video" or (dl_type != "Audio" and dl_type != "Subtitles"):
            fmt = container.lower() if container != "Auto" else "mp4"
            cmd += ["--merge-output-format", fmt]

        # Speed limit
        speed = self.settings.get("speed_limit", "Unlimited")
        if speed != "Unlimited":
            limit_map = {
                "50 Mbps": "50M", "25 Mbps": "25M",
                "10 Mbps": "10M", "4 Mbps": "4M"
            }
            if speed in limit_map:
                cmd += ["--limit-rate", limit_map[speed]]

        # Embed subtitles
        if self.settings.get("embed_subtitles"):
            cmd += ["--embed-subs", "--sub-langs", "all"]

        # Output path
        save_path = self.settings.get("save_path", os.path.expanduser("~/Downloads"))
        cmd += ["-o", os.path.join(save_path, "%(title)s.%(ext)s")]
        cmd.append(item.url)

        return cmd

    def _run_download(self, item, widget, cmd):
        """Execute download and update widget with progress."""
        self.after(0, lambda: widget.set_status("downloading"))
        self._update_active_count(1)

        try:
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1
            )
            self.active_processes[id(item)] = process

            last_lines = []  # Keep last few lines for error reporting

            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue

                # Keep last 5 lines for error context
                last_lines.append(line)
                if len(last_lines) > 5:
                    last_lines.pop(0)

                progress_match = re.search(r'(\d+\.?\d*)%', line)
                speed_match = re.search(r'at\s+(\S+/s)', line)
                eta_match = re.search(r'ETA\s+(\S+)', line)

                if progress_match:
                    pct = float(progress_match.group(1))
                    speed = speed_match.group(1) if speed_match else ""
                    eta = eta_match.group(1) if eta_match else ""

                    self.after(0, lambda p=pct, s=speed, e=eta: (
                        widget.update_progress(p, s, e)
                    ))

                # Detect output filename
                if "[Merger]" in line or "Destination:" in line:
                    path_match = re.search(r'(?:Merging formats into|Destination:)\s+"?(.+?)"?\s*$', line)
                    if path_match:
                        item.output_path = path_match.group(1)

            process.wait()

            if process.returncode == 0:
                # Build done metadata string
                meta_parts = []
                if item.duration_str:
                    meta_parts.append(item.duration_str)
                if item.filesize_str:
                    meta_parts.append(item.filesize_str)
                if item.format_info:
                    meta_parts.append(item.format_info)
                if item.resolution:
                    meta_parts.append(item.resolution)
                if item.fps:
                    meta_parts.append(f"{item.fps}fps")
                if item.uploader:
                    meta_parts.append(item.uploader)
                done_text = " · ".join(meta_parts) if meta_parts else "Download complete"

                self.after(0, lambda: widget.set_status("done", done_text))
                self.after(0, lambda: self._on_download_complete(item))
            else:
                # Extract meaningful error from last lines
                error_lines = [l for l in last_lines if "ERROR" in l or "error" in l.lower()]
                error_msg = error_lines[-1][:100] if error_lines else (last_lines[-1][:100] if last_lines else "Unknown error")
                self.after(0, lambda m=error_msg: widget.set_status("failed", f"Failed: {m}"))

        except Exception as e:
            self.after(0, lambda: widget.set_status("failed", f"Error: {str(e)[:60]}"))
        finally:
            self.active_processes.pop(id(item), None)
            self._update_active_count(-1)

    def _on_download_complete(self, item):
        """Called when a download finishes successfully."""
        if self.settings.get("show_notification", True):
            ToastNotification(self, title="Download Complete", message=item.title)

    def _open_download_dialog(self, item, widget):
        """Open the download dialog for Smart Mode OFF."""
        # Load large thumbnail for dialog
        if item.thumbnail_url and Image:
            try:
                req = urllib.request.Request(item.thumbnail_url,
                                            headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = resp.read()
                img = Image.open(io.BytesIO(data))
                img = img.resize(THUMBNAIL_LARGE, Image.LANCZOS)
                item.thumbnail_image = ctk.CTkImage(
                    light_image=img, dark_image=img, size=THUMBNAIL_LARGE
                )
            except Exception:
                pass

        def _on_dialog_download(item, fmt_id, dl_type, container, filename):
            cmd = self._build_command(item, format_id=fmt_id,
                                      dl_type=dl_type, container=container)
            self.executor.submit(self._run_download, item, widget, cmd)

        DownloadDialog(self, item, _on_dialog_download)

    # ═══════════════════════════════════════
    #  UI HELPERS
    # ═══════════════════════════════════════

    def _toggle_smart_mode(self):
        """Show/hide smart mode options based on toggle state."""
        is_on = self.smart_mode_var.get()
        self.settings.set("smart_mode", is_on)

        if is_on:
            self.smart_off_label.pack_forget()
            self.smart_options.pack(side="left", padx=(8, 0))
        else:
            self.smart_options.pack_forget()
            self.smart_off_label.pack(side="left", padx=(8, 0))

    def _on_os_change(self, value):
        """Handle OS platform selection change."""
        self.settings.set("os_platform", value)
        # Update default format based on OS
        if value == "macOS":
            self.format_var.set("MP4")
            self.settings.set("format", "MP4")
        elif value == "Windows":
            self.format_var.set("MP4")
            self.settings.set("format", "MP4")


    def _on_filter_change(self, value):
        """Filter queue items by type."""
        self.current_filter = value
        visible_count = 0
        for widget in self.queue_widgets:
            item = widget.item
            if value == "All":
                show = True
            elif value == "Video":
                show = item.download_type == "Video"
            elif value == "Audio":
                show = item.download_type == "Audio"
            elif value == "Playlists":
                show = item.download_type == "Playlist"
            else:
                show = True

            if show:
                widget.pack(fill="x", pady=3, padx=4)
                visible_count += 1
            else:
                widget.pack_forget()

        self.item_count_label.configure(text=f"{visible_count} items")

    def _on_save_path_change(self, value):
        """Handle save path dropdown selection."""
        if value == "Browse...":
            folder = filedialog.askdirectory(
                initialdir=self.settings.get("save_path")
            )
            if folder:
                self.settings.set("save_path", folder)
                self.save_var.set(shorten_path(folder))
            else:
                self.save_var.set(
                    shorten_path(self.settings.get("save_path"))
                )
        else:
            # Map display back to full path
            for p in SAVE_PRESETS:
                if shorten_path(p) == value:
                    self.settings.set("save_path", p)
                    break

    def _open_settings(self):
        self.showing_settings = True
        self.showing_control_panel = False
        self._show_browser_or_queue()

    def _close_settings(self):
        self.showing_settings = False
        self._show_browser_or_queue()

    def _open_control_panel(self):
        self.showing_control_panel = True
        self.showing_settings = False
        self._show_browser_or_queue()

    def _close_control_panel(self):
        self.showing_control_panel = False
        self._show_browser_or_queue()

    def _go_home(self):
        """Return to queue/empty state view from any panel."""
        self.showing_settings = False
        self.showing_control_panel = False
        self._show_browser_or_queue()

    def _download_playlist(self, url, name="Playlist"):
        """Fetch playlist items and queue each one for download."""
        # Create a placeholder item
        item = DownloadItem(url=url, title=f"Loading {name}...",
                           status="retrieving", download_type="Playlist")
        self.queue_items.append(item)
        widget = QueueItemWidget(self.queue_scroll, item, app=self)
        widget.pack(fill="x", pady=3, padx=4)
        self.queue_widgets.append(widget)
        self._show_browser_or_queue()
        self._update_item_count()

        def _fetch_playlist():
            try:
                cmd = get_ytdlp_cmd() + [
                    "--flat-playlist", "--dump-json",
                    "--cookies-from-browser", "chrome",
                    url
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

                if result.returncode != 0:
                    self.after(0, lambda: widget.set_status(
                        "failed", f"Could not load {name}: {result.stderr[:80]}"
                    ))
                    return

                urls = []
                for line in result.stdout.strip().split("\n"):
                    if line.strip():
                        try:
                            info = json.loads(line)
                            vid_url = info.get("url") or info.get("webpage_url", "")
                            if vid_url and not vid_url.startswith("http"):
                                vid_url = f"https://www.youtube.com/watch?v={vid_url}"
                            if vid_url:
                                urls.append(vid_url)
                        except json.JSONDecodeError:
                            continue

                if not urls:
                    self.after(0, lambda: widget.set_status(
                        "failed", f"No videos found in {name}"
                    ))
                    return

                # Remove placeholder and queue each video
                def _queue_all():
                    self._remove_item(widget)
                    for vid_url in urls:
                        self._download_url(vid_url)

                self.after(0, _queue_all)

            except subprocess.TimeoutExpired:
                self.after(0, lambda: widget.set_status("failed", "Timed out loading playlist"))
            except Exception as e:
                self.after(0, lambda: widget.set_status("failed", f"Error: {str(e)[:60]}"))

        threading.Thread(target=_fetch_playlist, daemon=True).start()

    def _download_playlist_oauth(self, playlist_id, name="Playlist"):
        """Fetch playlist items via YouTube Data API (OAuth) and queue each for download."""
        item = DownloadItem(
            url=f"youtube:playlist:{playlist_id}",
            title=f"Loading {name}...",
            status="retrieving", download_type="Playlist"
        )
        self.queue_items.append(item)
        widget = QueueItemWidget(self.queue_scroll, item, app=self)
        widget.pack(fill="x", pady=3, padx=4)
        self.queue_widgets.append(widget)
        self._show_browser_or_queue()
        self._update_item_count()

        def _fetch():
            try:
                urls = self.yt_auth.get_playlist_video_urls(playlist_id)
                if urls is None:
                    self.after(0, lambda: widget.set_status(
                        "failed", "OAuth token expired — re-link your account"
                    ))
                    return
                if not urls:
                    self.after(0, lambda: widget.set_status(
                        "failed", f"No videos found in {name}"
                    ))
                    return

                def _queue_all():
                    self._remove_item(widget)
                    for vid_url in urls:
                        self._download_url(vid_url)

                self.after(0, _queue_all)

            except Exception as e:
                self.after(0, lambda: widget.set_status(
                    "failed", f"Error: {str(e)[:60]}"
                ))

        threading.Thread(target=_fetch, daemon=True).start()

    def _pause_all(self):
        """Pause all active downloads."""
        import signal
        for widget in self.queue_widgets:
            if widget.item.status == "downloading" and not widget._paused:
                proc = self.active_processes.get(id(widget.item))
                if proc:
                    proc.send_signal(signal.SIGSTOP)
                    widget._paused = True
                    widget.status_label.configure(
                        text=f"Paused · {widget.item.progress:.0f}%",
                        text_color=ACCENT_TERTIARY
                    )

    def _resume_all(self):
        """Resume all paused downloads."""
        import signal
        for widget in self.queue_widgets:
            if widget.item.status == "downloading" and widget._paused:
                proc = self.active_processes.get(id(widget.item))
                if proc:
                    proc.send_signal(signal.SIGCONT)
                    widget._paused = False
                    widget.status_label.configure(text_color=ACCENT_SECONDARY)

    def _remove_item(self, widget):
        """Remove a download item from the queue."""
        item = widget.item
        # Cancel if active
        proc = self.active_processes.get(id(item))
        if proc:
            proc.terminate()
            self.active_processes.pop(id(item), None)

        if widget in self.queue_widgets:
            self.queue_widgets.remove(widget)
        if item in self.queue_items:
            self.queue_items.remove(item)

        widget.destroy()
        self._update_item_count()

        if not self.queue_widgets:
                self._show_browser_or_queue()

    def _remove_all_items(self):
        """Remove all items from the queue."""
        for widget in list(self.queue_widgets):
            proc = self.active_processes.get(id(widget.item))
            if proc:
                proc.terminate()
                self.active_processes.pop(id(widget.item), None)
            widget.destroy()
        self.queue_widgets.clear()
        self.queue_items.clear()
        self._update_item_count()
        self._show_browser_or_queue()

    def _update_item_count(self):
        count = len(self.queue_widgets)
        text = f"{count} item{'s' if count != 1 else ''}"
        self.item_count_label.configure(text=text)

    def _update_active_count(self, delta):
        """Thread-safe update of active download count in status bar."""
        def _update():
            active = len(self.active_processes)
            if active > 0:
                self.active_count_label.configure(
                    text=f"⬇ {active} active download{'s' if active != 1 else ''}"
                )
                self.title(f"({active}) {APP_TITLE}")
            else:
                self.active_count_label.configure(text="")
                self.title(APP_TITLE)
        self.after(0, _update)

    def _on_close(self):
        """Clean up on window close."""
        if self.active_processes:
            if self.settings.get("confirm_exit_on_active", True):
                if not messagebox.askyesno(
                    "Downloads Active",
                    f"There are {len(self.active_processes)} active downloads.\n"
                    "Are you sure you want to quit?"
                ):
                    return

            for proc in self.active_processes.values():
                try:
                    proc.terminate()
                except Exception:
                    pass

        self.executor.shutdown(wait=False)
        self.destroy()


# ═══════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = VideoDownloaderApp()
    app.mainloop()
