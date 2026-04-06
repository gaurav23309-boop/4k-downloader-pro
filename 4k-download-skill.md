---
name: 4k-video-downloader-mac
description: Install and set up a custom 4K Video Downloader app on macOS (Apple Silicon). Use this skill when you need to reinstall yt-dlp, ffmpeg, deno, or the downloader GUI app. Covers Homebrew, Python, ffmpeg, deno, yt-dlp, yt-dlp-ejs, customtkinter, and creating a clickable .app on Desktop.
---

# 4K Video Downloader — macOS Install Guide

## Prerequisites
- macOS with Apple Silicon (M1/M2/M3/M4)
- Chrome browser installed and logged into YouTube
- The `downloader.py` file (the Python GUI app)

## Full Install (run in order)

### 1. Install Homebrew
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

After install, add to PATH:
```bash
echo >> ~/.zprofile
echo 'eval "$(/opt/homebrew/bin/brew shellenv zsh)"' >> ~/.zprofile
eval "$(/opt/homebrew/bin/brew shellenv zsh)"
```

### 2. Install system dependencies
```bash
brew install ffmpeg python deno python-tk@3.14
```

### 3. Install Python libraries
**IMPORTANT:** Must use `/opt/homebrew/bin/python3`, NOT system python.
```bash
/opt/homebrew/bin/python3 -m pip install yt-dlp yt-dlp-ejs customtkinter --break-system-packages
```

### 4. Place downloader.py
Save `downloader.py` to `~/Downloads/downloader.py`

### 5. Create clickable .app
```bash
mkdir -p ~/Desktop/4KDownloader.app/Contents/MacOS

cat > ~/Desktop/4KDownloader.app/Contents/MacOS/4KDownloader << 'EOF'
#!/bin/bash
export PATH="/opt/homebrew/bin:$PATH"
/opt/homebrew/bin/python3 ~/Downloads/downloader.py
EOF

chmod +x ~/Desktop/4KDownloader.app/Contents/MacOS/4KDownloader
xattr -cr ~/Desktop/4KDownloader.app
```

### 6. Add custom icon (optional)
```bash
mkdir -p ~/Desktop/4KDownloader.app/Contents/Resources
mkdir -p ~/MyIcon.iconset

sips -z 512 512 ~/Downloads/logo.png --out ~/MyIcon.iconset/icon_512x512.png
sips -z 256 256 ~/Downloads/logo.png --out ~/MyIcon.iconset/icon_256x256.png
sips -z 128 128 ~/Downloads/logo.png --out ~/MyIcon.iconset/icon_128x128.png
iconutil -c icns ~/MyIcon.iconset -o ~/Desktop/4KDownloader.app/Contents/Resources/AppIcon.icns

cat > ~/Desktop/4KDownloader.app/Contents/Info.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleName</key>
    <string>4K Downloader</string>
    <key>CFBundleExecutable</key>
    <string>4KDownloader</string>
</dict>
</plist>
EOF

touch ~/Desktop/4KDownloader.app
killall Dock
```

## Critical Details

### Why `/opt/homebrew/bin/python3`?
macOS ships with Python 3.9 which is too old. Homebrew installs Python 3.14 at `/opt/homebrew/bin/python3`. All pip installs and yt-dlp calls MUST use this path. Using bare `python3` or `yt-dlp` will use the wrong version and HD downloads will fail.

### Why Deno + yt-dlp-ejs?
YouTube forces SABR streaming which blocks all HD formats. Deno is a JavaScript runtime that yt-dlp-ejs uses to solve YouTube's challenges. Without these, you only get 360p.

### Why Chrome cookies?
The downloader uses `--cookies-from-browser chrome` to authenticate with YouTube. Chrome must be installed and the user must be logged into YouTube for HD formats to appear.

### Download command structure
```bash
/opt/homebrew/bin/python3 -m yt_dlp \
  --cookies-from-browser chrome \
  -f "bestvideo[height<=2160]+bestaudio/bestvideo+bestaudio/best" \
  --merge-output-format mp4 \
  -o "~/Downloads/%(title)s.%(ext)s" \
  "VIDEO_URL"
```

## Updating
When YouTube breaks things (happens periodically):
```bash
/opt/homebrew/bin/python3 -m pip install --upgrade yt-dlp yt-dlp-ejs --break-system-packages
brew upgrade deno
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Only 360p available | Ensure deno + yt-dlp-ejs are installed via homebrew python |
| `command not found: brew` | Run the PATH commands from Step 1 |
| `No module named 'customtkinter'` | Install with `/opt/homebrew/bin/python3 -m pip install customtkinter --break-system-packages` |
| `No module named '_tkinter'` | `brew install python-tk@3.14` |
| App says "damaged or incomplete" | `xattr -cr ~/Desktop/4KDownloader.app` |
| App won't open on double-click | `chmod -R 755 ~/Desktop/4KDownloader.app && xattr -cr ~/Desktop/4KDownloader.app` |
| 403 Forbidden errors | Update yt-dlp + yt-dlp-ejs + deno (see Updating section) |
