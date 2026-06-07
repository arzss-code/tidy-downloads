# Contributing

Thanks for your interest in improving Tidy Downloads.

## Development Setup

```bash
git clone https://github.com/your-username/tidy-downloads.git
cd tidy-downloads
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python src/organizer.py --dry-run
```

## Run Tests

```bash
python -m unittest discover tests
```

## Ideas

- Add more file extensions and MIME types
- Improve keyword rules algorithm
- Cross-platform support (Mac/Linux)
- Add scheduled cleanup
- Integrate AI/ML for smart categorization
