# 🧹 Tidy Downloads

![Tidy Downloads Banner](docs/assets/banner.png)

Tidy Downloads is a lightweight, smart Python utility that organizes your files automatically.

It can organize your Downloads folder or multiple folders using customizable rules from `config/rules.json`.

## ✨ Features

- 📁 **Organize existing files** instantly
- 👁️ **Watch folders in real time** (Background Daemon)
- 🗂️ **Support multiple watched folders** at once
- 🏷️ **Categorize files** by filename keyword and extension
- 🛡️ **Prevent duplicate filename overwrite** automatically
- 🖥️ **Simple Tkinter GUI** for easy management
- ⚙️ **Built-in config editor** to tweak your rules
- 🚀 **Windows startup scripts** for run-on-boot
- 📦 **PyInstaller build script** to generate standalone EXEs
- 🧪 **Unit tests** included
- 🔒 **Local-first and completely offline** (No internet required)
- 🗑️ **No file deletion** (100% safe to use)

## Folder Categories

Example output structure:

```txt
Downloads
├── Arsip
├── Audio        (Musik, Rekaman, Efek Suara)
├── Data         (Ekspor, Database, Dataset, JSON dan XML)
├── Desain       (Logo, Ikon, Font, Figma, ...)
├── Dokumen      (PDF, Word, Excel, PowerPoint, ...)
├── Gambar       (Foto, Screenshot, PNG, JPG, ...)
├── Installer    (Windows, Android, Driver, ISO)
├── Kerja        (CV, Lowongan, Magang, QA, ...)
├── Kode         (Web, Python, Skrip, Repo GitHub, ...)
├── Kuliah       (Tugas, Materi, Laporan, ...)
├── Video        (Rekaman Layar, Proyek Edit)
└── Lainnya
```

## Requirements

- Python 3.10 or newer

Install required packages:
```bash
pip install -r requirements.txt
```

## Installation

```bash
git clone https://github.com/arzss-code/tidy-downloads.git
cd tidy-downloads
```

## CLI Usage

### Organize once

```bash
python src/organizer.py
```

### Watch folders automatically

```bash
python src/organizer.py --watch
```

### Preview without moving files

```bash
python src/organizer.py --dry-run
```

### Use custom folder path

```bash
python src/organizer.py --path "D:\Downloads"
```

### Use custom config file

```bash
python src/organizer.py --config "config/rules.json"
```

## GUI Usage

Run:

```bash
python src/gui.py
```

The GUI supports:

- Add folder
- Remove folder
- Organize once
- Start watch mode
- Stop watch mode
- Open config editor
- Open Downloads folder

## Multiple Watched Folders

Edit `config/rules.json`:

```json
"watch_paths": [
  "C:/Users/YourName/Downloads",
  "C:/Users/YourName/Desktop"
]
```

If `watch_paths` is empty or invalid, the app will use your default Downloads folder.

## Windows Scripts

Run app with menu:

```txt
scripts/run_windows.bat
```

Run GUI:

```txt
scripts/run_gui_windows.bat
```

Run watch mode directly:

```txt
scripts/run_watch_windows.bat
```

Install startup shortcut (runs in the background without a window, checks every 10 seconds):

```txt
scripts/install_startup_windows.bat
```

Remove startup shortcut:

```txt
scripts/uninstall_startup_windows.bat
```

## Build `.exe`

You can easily build optimized standalone executables using the provided script. The script automatically creates an isolated virtual environment to keep the `.exe` sizes minimal.

```txt
scripts/build_exe_windows.bat
```

The `.exe` output will be available in:

```txt
dist/
```

## Tests

Run unit tests:

```bash
python -m unittest discover tests
```

## Configuration

Edit:

```txt
config/rules.json
```

Example extension rule:

```json
".pdf": "Dokumen/PDF"
```

Example keyword rule:

```json
{
  "folder": "Kerja/CV",
  "keywords": ["cv", "resume"]
}
```

Keyword rules are checked before extension rules. See [docs/RULES.md](docs/RULES.md) for file type limits, exclusions, patterns, and inbox folders.

## Safety

This app does not delete files. It only moves files into categorized folders.

System tray mode is fully supported. If you close the main GUI window with the 'X' button, the application will continue to run silently in the system tray. Right-click the tray icon to restore the window or quit the app completely.

## License

MIT License.
