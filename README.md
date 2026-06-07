# Tidy Downloads

Tidy Downloads is a lightweight Python utility that organizes your files automatically.

It can organize your Downloads folder or multiple folders using rules from `config/rules.json`.

## Features

- Organize existing files
- Watch folders in real time
- Support multiple watched folders
- Categorize files by filename keyword and extension
- Prevent duplicate filename overwrite
- Simple Tkinter GUI
- Built-in config editor
- Windows startup scripts
- PyInstaller build script
- Unit tests
- Local-first and no internet required
- No file deletion

## Folder Categories

Example output structure:

```txt
Downloads
├── Kuliah
├── Project
├── Magang Kerja
├── Design
├── Dokumen
├── Gambar
├── Video
├── Audio
├── Installer
├── Archive ZIP RAR
├── Data Backup
└── Lainnya
```

## Requirements

- Python 3.10 or newer

No external package is required for the core CLI and GUI.

PyInstaller is only needed if you want to build `.exe`.

## Installation

```bash
git clone https://github.com/your-username/tidy-downloads.git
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

Install startup shortcut:

```txt
scripts/install_startup_windows.bat
```

Remove startup shortcut:

```txt
scripts/uninstall_startup_windows.bat
```

## Build `.exe`

Install PyInstaller:

```bash
pip install pyinstaller
```

Then run:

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
  "folder": "Magang Kerja/CV Resume",
  "keywords": ["cv", "resume"]
}
```

Keyword rules are checked before extension rules.

## Safety

This app does not delete files. It only moves files into categorized folders.

## Notes

System tray mode is not included yet because it needs an external dependency such as `pystray`. It is a good next roadmap item after GUI and `.exe` packaging.

## License

MIT License.
