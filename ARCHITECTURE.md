# FileMind Architecture

## Overview
FileMind is a Python CLI agent for intelligent file management. It scans directories, indexes file metadata, and provides intelligent features for cleanup and organization.

## Core Components

### 1. Database (`database.py`)
- **FileDatabase**: SQLAlchemy-based SQLite persistence layer
- **FileRecord ORM model**: Stores file metadata (path, size, hashes, timestamps, MIME type)
- Caching mechanism avoids rescanning unchanged files
- Provides queries for duplicates by hash, large files, old files, etc.

**Schema:**
| Column | Type | Purpose |
|--------|------|---------|
| id | INTEGER PK | Unique ID |
| path | TEXT UNIQUE | Absolute file path |
| filename | TEXT | Filename for search |
| directory | TEXT | Parent directory |
| size | INTEGER | Size in bytes (indexed) |
| mtime, atime, ctime | FLOAT | Timestamps |
| hash_md5, hash_sha256 | TEXT | Content hashes (indexed) |
| mime_type | TEXT | Detected type |
| extension | TEXT | File extension |
| is_symlink | BOOLEAN | Symlink flag |

### 2. Scanner (`scanner.py`)
- **FileScanner**: Recursively walks directories with ThreadPoolExecutor
- Computes MD5 and SHA256 hashes for all files (chunked reads for large files)
- Detects MIME types using `python-magic`
- Ignores common patterns: `.git/`, `node_modules/`, `__pycache__/`, etc.
- Progress tracking via `tqdm`
- Populates database via `FileDatabase.upsert_file()`

### 3. Analyzer (`analyzer.py`)
- **FileAnalyzer**: High-level analysis on indexed data

**Key methods:**
- `find_duplicates()`: Groups files by SHA256 hash, returns `DuplicateGroup` objects
- `find_similar_files()`: Fuzzy text comparison using `difflib.SequenceMatcher` on same-extension files
- `find_similar_images()`: Perceptual hashing (dHash) for visually similar images
- `suggest_cleanup()`: Combines heuristics (old, large, rarely accessed) into `CleanupSuggestion` objects
- `get_file_type_breakdown()`: Categorizes files (images, videos, text, other)

### 4. Search (`search.py`)
- **IntelligentSearcher**: Multiple search strategies

**Strategies:**
- **Name search**: Exact + fuzzy filename/directory matching via `SequenceMatcher`
- **Content search**: Reads text files (size-limited) and finds query matches with context snippets
- **Pattern search**: Glob/regex pattern matching on full paths

**Scoring:** Combines multiple signals, returns `SearchResult` with relevance score (0-1).

### 5. Image Similarity (`image_similarity.py`)
- **ImageSimilarity**: Perceptual hashing (dHash algorithm)
  - Convert to grayscale, resize to 9x8
  - Compute difference between adjacent pixels
  - Hamming distance determines similarity
- Works across formats (JPEG/PNG) and minor edits (resize, slight color changes)

### 6. CLI (`cli.py`)
- **Click-based** command groups
- **Rich** for formatted tables, panels, progress bars
- Commands:
  - `scan` - Index directory
  - `duplicates` - Show duplicate groups
  - `similar` - Find similar text files
  - `similar-images` - Find similar images
  - `cleanup` - Suggest files to delete
  - `find` - Intelligent search
  - `info` - File details
  - `stats` - Filesystem statistics
  - `delete` - Safely remove files

### 7. Config (`config.py`)
- **Config**: JSON-backed configuration in `~/.filemind/config.json`
- Default settings for scanning, analysis thresholds, display
- Dot-notation access: `config.get("scan.workers")`

## Data Flow

```
User runs: filemind scan ~/Documents
    ↓
FileScanner walks directory tree
    ↓
For each file: compute stats, MD5, SHA256, detect MIME
    ↓
FileDatabase.upsert_file() → SQLite INSERT OR UPDATE
    ↓
Progress bar updates, done
```

```
User runs: filemind duplicates
    ↓
FileAnalyzer.find_duplicates()
    ↓
SELECT * FROM files → group by hash_sha256
    ↓
Filter groups with len > 1
    ↓
Compute wasted space per group
    ↓
Display table (sorted by wasted space)
```

## Performance Optimizations

1. **Parallel scanning**: ThreadPoolExecutor (configurable workers)
2. **Chunked hashing**: Reads files in 8KB chunks to avoid memory issues
3. **Database indexing**: SHA256, MD5, size, extension columns indexed
4. **Smart comparison**: `find_similar_files()` only compares files within same extension group
5. **Size limits**: Content search caps at 5MB files, similarity at 10MB
6. **Perceptual hashing**: Images reduced to 64-bit hash, O(1) comparison

## Extension Points

- Add new file type analyzers via `analyzer.py` methods
- Custom similarity algorithms in `image_similarity.py` or new modules
- New CLI commands added to `cli.py` group
- Config keys in `config.py` with defaults

## Installation

```bash
pip install -e .
# or
pip install -r requirements.txt && python setup.py install
```

The agent runs from `~/.filemind/` database by default.
