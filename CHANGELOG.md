# Changelog

All notable changes to FileMind will be documented in this file.

## [1.0.0] - 2026-05-04 - Initial Release

### Added
- **Duplicate Detection**: Exact file matching via SHA256 hashing
- **Similar File Detection**: Fuzzy text comparison using difflib
- **Image Similarity**: Perceptual hashing (dHash) for visually similar photos
- **Cleanup Suggestions**: Multi-factor scoring (age, size, access patterns)
- **Intelligent Search**: Name, content, and pattern-based file finding
- **CLI Interface**: Rich-structured commands with tables and progress bars
- **Configuration System**: JSON-based settings with sensible defaults
- **Database Caching**: SQLite backend for fast repeated scans
- **Parallel Scanning**: Multi-threaded file processing

### Features
- Recursive directory scanning with ignore patterns (.git, node_modules, etc.)
- MIME type detection via python-magic
- Hash-based deduplication (MD5 + SHA256)
- File type breakdown statistics
- Safe delete with confirmation prompts
- Exportable results (database can be queried directly)

### Technical
- Python 3.8+ support
- SQLAlchemy ORM
- Pillow for image processing
- NumPy for hash operations
- Click for CLI
- Rich for terminal formatting
- tqdm for progress bars

[1.0.0]: https://github.com/filemind/filemind/releases/tag/v1.0.0
