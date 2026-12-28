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

Keywords match whole words, not parts of words: `intern` matches `Intern_Handbook.pdf`
but not `Internal System.pdf`. Spaces, `_`, `-`, digits, and camelCase all separate words,
and a plural `s` is accepted for keywords of four letters or more. The first matching rule wins.

Optional fields:

| Field | Meaning |
| --- | --- |
| `types` | Only apply to these groups from `type_groups`, e.g. `["documents", "images"]` |
| `exclude` | Skip the rule when one of these keywords is also in the name |
| `patterns` | Regular expressions tested on the name without extension and ` (1)` copy suffix |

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

The longest extension wins, so `.tar.gz` is checked before `.gz`. Files without a usable
extension are recognised by their first bytes (PDF, images, Office, archives, and others).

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

## 5. Inbox Folders

Loose files directly inside these folders are sorted into their subfolders too. Point your
download manager's categories at them, e.g. Programs to `Installer`:

```json
"inbox_folders": ["Archive ZIP RAR", "Audio", "Dokumen", "Installer", "Video"]
```

A file in an inbox folder stays where it is when no rule matches.

## 6. Files That Are Never Moved

- Unfinished downloads (`.crdownload`, `.part`, `.mdmpart`, `.aria2`, and others) and their state files
- Hidden and system files such as `desktop.ini`
