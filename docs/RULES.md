# Rule Design

Tidy Downloads uses two types of rules.

## 1. Keyword Rules

Keyword rules are checked first.

Example:

```json
{
  "folder": "Magang Kerja/CV Resume",
  "keywords": ["cv", "resume"]
}
```

A file named `Arya_CV_Frontend.pdf` will go to:

```txt
Magang Kerja/CV Resume
```

## 2. Extension Rules

Extension rules are checked after keyword rules.

Example:

```json
".pdf": "Dokumen/PDF"
```

A file named `book.pdf` will go to:

```txt
Dokumen/PDF
```

## 3. Fallback Folder

If nothing matches, the file goes to:

```txt
Lainnya/Belum Terkategori
```

## 4. Multiple Watched Folders

Set this in `config/rules.json`:

```json
"watch_paths": [
  "C:/Users/YourName/Downloads",
  "C:/Users/YourName/Desktop"
]
```
