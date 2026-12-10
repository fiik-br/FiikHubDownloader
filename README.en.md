# FiikHubDownloader

[![pt-BR](https://img.shields.io/badge/README-Português-009739?logo=googletranslate&logoColor=white)](README.md)

A Linux desktop app to download audio — or full video — from YouTube and
convert it to MP3, M4A, FLAC, OGG, WAV or MP4. Built with GTK4 + libadwaita,
using `yt-dlp` for downloads and `ffmpeg` for conversion.

## Supported systems

| Platform | Status | How to run |
|---|---|---|
| **Linux** (GTK4 ≥ 4.0 + libadwaita) — Arch, Debian/Ubuntu 24.04+, Fedora 39+ | Complete, tested | `./install.sh` |
| **Windows 10/11** — via MSYS2 (UCRT64) | Experimental, working | `install.ps1` + `run.bat` |
| **Android** (Android 7+) — separate native APK | Experimental | `android/` folder, see below |

Linux was developed on **Arch Linux**; any distribution shipping GTK4 ≥ 4.0 and
libadwaita works:

| Distro | Required packages |
|---|---|
| Arch / CachyOS / Manjaro | `python python-gobject gtk4 libadwaita ffmpeg yt-dlp python-mutagen` |
| Debian / Ubuntu (24.04+) | `python3 python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 ffmpeg yt-dlp` |
| Fedora 39+ | `python3 python3-gobject gtk4 libadwaita ffmpeg yt-dlp` |

## Download

```bash
git clone https://github.com/fiik-br/FiikHubDownloader.git
cd FiikHubDownloader
```

## Windows (experimental)

On Windows the app runs inside **MSYS2** (UCRT64 environment), where GTK4,
libadwaita and FFmpeg are available as ready-made packages. Requirements:
Windows 10/11 with `winget` (or MSYS2 installed manually from
<https://www.msys2.org/>).

```powershell
git clone https://github.com/fiik-br/FiikHubDownloader.git
cd FiikHubDownloader
.\install.ps1   # installs MSYS2 if missing, installs dependencies, creates a desktop shortcut
.\run.bat       # runs the app
```

`install.ps1` installs MSYS2 via winget if needed, installs the required
`mingw-w64-ucrt-x86_64-*` packages, verifies the environment and creates a
desktop shortcut. Notifications use the native Windows 10/11 toast.

## Android (native APK, experimental)

`android/` contains a separate **native APK** built with KivyMD + yt-dlp —
the same download engine as the desktop app. It does not share the GTK code,
but downloads the same way.

**Install on your phone:** copy `android/bin/fiikhubdownloader-*-debug.apk`
to your device, enable "install apps from unknown sources" and open it.
Downloaded files land in `Android/data/com.fiikbr.fiikhubdownloader/files/Download`
(visible from your file manager).

**What works:** download queue, progress, whole playlists, audio in M4A or
Opus, MP4 video up to 720p.
**What doesn't (yet):** format conversion (no FFmpeg on the device, so no
MP3/FLAC/WAV), folder picker outside the app's own directory, browser cookies,
per-item playlist selection.

**Build it yourself** (requires JDK 17+, Android SDK/NDK and `pip install buildozer`):

```bash
cd android
buildozer android debug   # generates android/bin/fiikhubdownloader-*-debug.apk
```

## Installation (Arch Linux)

```bash
./install.sh   # checks dependencies, creates a venv if needed, installs the menu entry
./run.sh       # runs the app
```

`install.sh` also installs a desktop shortcut to `~/.local/share/applications`
(icon included) — the app shows up in your app menu as **FiikHubDownloader**.

On other distributions, install the packages from the table above with your
package manager and run `python3 app.py` from the project folder (`run.sh` also
works anywhere as long as `yt-dlp` is available).

### Manual (Arch)

```bash
sudo pacman -S --needed python python-gobject gtk4 libadwaita ffmpeg yt-dlp python-mutagen
python app.py
```

## Usage

1. Paste the URL of a video or playlist (`youtube.com`, `m.youtube.com`, `music.youtube.com`, `youtu.be` and `youtube-nocookie.com` are all accepted).
2. Pick **quality** and **format**; if a video needs login/age-verification, open the **⚙** button at the top and choose between a browser or a `cookies.txt` file.
3. For playlists, enable **Baixar playlist inteira** ("Download whole playlist") — a dialog lets you tick which videos to download.
4. Click **Adicionar à fila** ("Add to queue") — you can add as many URLs as you like; they download one at a time.
5. Click **Escolher pasta** ("Choose folder") to set the destination (default: `~/Downloads`).
6. Watch the progress bar and the final file path at the bottom.

> With playlist mode off, a playlist URL downloads only the first video.

## Features

- **Audio quality**: 128, 192, 256 or 320 kbps.
- **MP4 video**: grab the full video from the same selector as audio quality — it switches to **Resolution** (360p, 480p, 720p, 1080p). The app picks the best available stream up to the chosen height and remuxes it to `.mp4` with artwork embedded.
- **Output format**: MP3, M4A, FLAC, OGG, WAV or MP4. Album art is embedded in every format except WAV (FLAC/OGG use `python-mutagen`). WAV is lossless PCM — the quality option does not apply to it.
- **Playlists**: enable *"Baixar playlist inteira"*; a dialog lists the videos so you can **pick which ones** to download. Unavailable videos are skipped automatically, with a note at the end.
- **Download queue**: add as many URLs as you want — the list shows pending items (with a remove button) and downloads run sequentially. Each item captures its settings when it enters the queue. *Cancel* stops the current download and clears the queue.
- **Cookies**: for age-restricted/sign-in videos, open the **⚙ Settings** button and choose between automatic cookie extraction from your browser (Firefox, Chrome, etc.) or a `cookies.txt` file exported by hand — only the active option is used.
- **Languages**: the UI ships in English by default; switch to Brazilian Portuguese or Spanish in **⚙ Settings → Language**. The choice is saved to `~/.config/FiikHubDownloader/config.json`.
- **Desktop notification** when each download finishes (via `notify-send`).
- Choose the destination folder with the native directory chooser.
- Progress bar, title and live status (fetching info → downloading → converting → done).
- The UI never freezes during downloads (worker thread).
- Metadata (title, artist) and the video thumbnail are embedded into the file when available.
- Existing files in the destination folder are never overwritten.
- Multiple app instances can run at the same time.

## Project layout

```
FiikHubDownloader/
├── app.py                        # GTK4/libadwaita interface
├── downloader.py                 # Download logic (yt-dlp + ffmpeg)
├── i18n.py                       # Translations (en, pt-BR, es)
├── run.sh                        # Runs the app on Linux (venv or system python)
├── run.bat                       # Runs the app on Windows (MSYS2)
├── install.sh                    # Installer (Arch Linux) + menu shortcut
├── install.ps1                   # Installer for Windows (MSYS2)
├── fiikhubdownloader.desktop.in  # Desktop shortcut template (Linux)
├── android/                      # Native Android app (KivyMD + Buildozer)
├── assets/                       # Icon (SVG + ICO)
├── requirements.txt              # pip dependencies (yt-dlp, mutagen)
└── LICENSE                       # MIT
```

## Troubleshooting

- **403 errors** — YouTube blocks yt-dlp's default client (`android_vr`) for some IPs. The app works around this by using the `web_embedded` client (with `tv`, `android`, `web`, `mweb` as fallbacks). If it still fails:
  1. Update yt-dlp: `sudo pacman -Syu` (or `pip install -U yt-dlp`).
  2. Use browser cookies in the UI (fixes login/bot-check blocks).
  3. Use a VPN/residential IP (datacenter IPs get blocked the most).
- **The folder picker doesn't open** — it uses the GTK4 XDG portal. Install and enable `xdg-desktop-portal-gtk`:
  ```bash
  sudo pacman -S --needed xdg-desktop-portal-gtk
  ```
- **FFmpeg conversion errors** — make sure `ffmpeg` is installed.
- **"This video is unavailable"** — the video is private, removed or region-locked; nothing the app can do.
- **The URL is validated** before downloading; anything that doesn't look like a YouTube URL is rejected with a friendly message.

## License

[MIT](LICENSE)
