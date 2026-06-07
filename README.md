# Tidy Downloads

Tidy Downloads is a lightweight Python utility that organizes your Downloads folder automatically.

It moves files into clean folders based on:

- File extension
- Filename keywords
- Custom rules from `config/rules.json`

## Features

- Organize existing files in the Downloads folder
- Watch Downloads in real time
- Move files based on extension and keyword rules
- Customizable folder rules using JSON
- Prevent duplicate filename overwrite
- Local-first, no internet required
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

No external Python packages are required.

## Installation

Clone the repository:

```bash
git clone https://github.com/your-username/tidy-downloads.git
cd tidy-downloads
```

## Usage

### Organize Downloads once

```bash
python src/organizer.py
```

### Watch Downloads automatically

```bash
python src/organizer.py --watch
```

### Preview without moving files

```bash
python src/organizer.py --dry-run
```

### Watch with dry run

```bash
python src/organizer.py --watch --dry-run
```

### Use custom folder path

```bash
python src/organizer.py --path "D:\Downloads"
```

### Use custom config

```bash
python src/organizer.py --config "config/rules.json"
```

## Windows Quick Run

Use the included launcher:

```txt
scripts/run_windows.bat
```

To start automatically when Windows turns on:

```txt
scripts/install_startup_windows.bat
```

To remove from Windows startup:

```txt
scripts/uninstall_startup_windows.bat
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
  "keywords": ["cv", "curriculum vitae", "resume"]
}
```

Keyword rules are checked before extension rules.

## Safety

This app does not delete files. It only moves files into categorized folders.

## License

This project is licensed under the MIT License.
