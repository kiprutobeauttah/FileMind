# FileMind

**FileMind** is a lightweight, open-source CLI agent that brings order to your filesystem. It scans directories, detects duplicates, suggests cleanup, and finds files using a set of uniquely available searching techniques — all from your terminal.

Born from the belief that file management should be fast, private, and scriptable, FileMind indexes your files into a local SQLite database and then lets you query, analyze, and act on them without ever touching a cloud service.

---

## Why FileMind

Most file managers force you to browse. FileMind lets you *interrogate* your filesystem. Once a directory is scanned, you can answer questions like:

- “Which PDFs are eating the most space and where are they scattered?”
- “Show me every Markdown file modified in the last week.”
- “Find images visually similar to this photo.”
- “Give me all files bigger than 500 MB.”

A rich ASCII interface, animated progress bars, and color-coded tables make the output readable at a glance.

---

## Features

### Scanning & Indexing
- Recursive directory scanning with configurable worker threads
- Automatic hash calculation (MD5, SHA256) for exact duplicate detection
- MIME-type detection via `python-magic`
- SQLite-backed cache so subsequent scans are instant
- Ignore patterns for `.git`, `node_modules`, `.venv`, and more

### Duplicate Detection
- Exact duplicate groups ranked by wasted space
- Cross-directory duplicate reporting

### Similarity Matching
- Fuzzy content similarity for text documents using `difflib`
- Perceptual hashing for images (detects near-duplicates, crops, and edits)
- Similarity scores sorted by relevance

### Intelligent Search
FileMind offers a breadth of search strategies you won’t find bundled together in typical CLI tools:

| Strategy | What it does |
|----------|--------------|
| **Name** | Exact substring + fuzzy sequence matching |
| **Content** | Reads text files and highlights matching lines |
| **Pattern** | Glob or regex path matching |
| **Semantic** | Jaccard similarity on filename + path + MIME tokens |
| **Date Range** | Filter by modification or access date |
| **Size** | Min/max/exact size queries with tolerance |
| **Type** | Extension or MIME-category filtering |
| **Tags** | Inferred tags (large, old, recent, doc, image, etc.) |
| **Similarity** | Multi-metric similarity against a reference file |

### File-Type Scatter Analysis
- Get a clear view of how a specific file type is distributed across your filesystem
- Directory breakdown with file counts, sizes, and percentage share
- Scatter score to quantify fragmentation

### Cleanup Suggestions
- Surface old files (configurable age threshold)
- Flag large files above a size threshold
- Confidence-ranked recommendations with estimated space freed

### Terminal UI
- ASCII art banner with the FileMind logo
- Rich tables, panels, and progress bars
- Color-coded status messages and error handling
- Single-command startup via `start.sh`

---

## Installation

### From Source

```bash
git clone https://github.com/kiprutobeauttah/filemind.git
cd filemind
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Direct Run

```bash
./start.sh --help
```

### Global Install (pip)

```bash
pip install .
```

After installation, the `filemind` command is available system-wide.

---

## Commands

### `scan <directory>`
Build or refresh the file index.

```bash
./start.sh scan ~/Documents --workers 8 --force
```

### `duplicates`
List exact duplicate groups sorted by wasted space.

```bash
./start.sh duplicates --sort-by wasted
```

### `similar`
Find text documents with similar content.

```bash
./start.sh similar --threshold 0.85
```

### `similar-images`
Find visually similar images using perceptual hashing.

```bash
./start.sh similar-images --threshold 0.9 --limit 20
```

### `find <query>`
Unified intelligent search across multiple strategies.

```bash
./start.sh find "invoice" --strategy all --limit 30
./start.sh find "TODO" --strategy content --limit 10
```

### `find-by-type`
Search by file extension or MIME category.

```bash
./start.sh find-by-type --ext pdf
./start.sh find-by-type --mime image
```

### `type-scatter`
Analyze how scattered a file type is across directories.

```bash
./start.sh type-scatter --ext mp4
./start.sh type-scatter --mime video
```

### `find-similar`
Find files similar to a reference file by name, size, type, or date.

```bash
./start.sh find-similar ~/Pictures/photo.jpg --method name+size
```

### `find-by-date`
Search files by modification or access date range.

```bash
./start.sh find-by-date --start 2024-01-01 --end 2024-06-30
```

### `find-by-size`
Search files by size criteria.

```bash
./start.sh find-by-size --min 100 --max 500
./start.sh find-by-size --exact 1.0
```

### `find-by-tag`
Search by inferred tags (large, old, image, doc, recent, etc.).

```bash
./start.sh find-by-tag large old
./start.sh find-by-tag image recent --all
```

### `cleanup`
Get ranked cleanup suggestions.

```bash
./start.sh cleanup --min-age 180 --large 500 --limit 20
```

### `stats`
Show filesystem statistics.

```bash
./start.sh stats ~/Downloads
```

### `info <path>`
Show detailed information about a specific file.

```bash
./start.sh info ~/Documents/proposal.pdf
```

### `delete <path>`
Delete a file with confirmation.

```bash
./start.sh delete ~/Downloads/old-setup.exe
```

---

## Configuration

FileMind stores its config at `~/.filemind/config.json`. You can edit this file directly or use the Python API to adjust:

- Worker thread count
- Symlink following
- Ignore patterns
- Duplicate and similarity thresholds
- Minimum age/size for cleanup suggestions
- Display settings

```bash
# Example: change worker count
python3 -c "from filemind.config import Config; Config().set('scan.workers', 8)"
```

---

## Packaging

### Debian Package (.deb)

A build script is included at `scripts/build_deb.sh`. It uses `stdeb` to convert the existing Python package into a `.deb`.

```bash
./scripts/build_deb.sh
```

Output: `dist/filemind_1.0.0-1_all.deb`

### Windows Executable (.exe)

A PyInstaller spec file is included at `scripts/filemind.spec`. Build on Windows or with Wine:

```bash
pyinstaller scripts/filemind.spec
```

Output: `dist/filemind.exe`

---

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/

# Lint
ruff check filemind/

# Format
black filemind/
```

---

## License

MIT — see `LICENSE` for details.
