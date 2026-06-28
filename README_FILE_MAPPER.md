# File Mapper Agent

An intelligent file system exploration and search agent that creates comprehensive maps of accessible drive files, provides fast search capabilities, and enables interactive file operations.

## Overview

The File Mapper Agent is a powerful command-line tool that:

- **Maps file systems**: Recursively scans directories and builds a complete index of accessible files
- **Fast search**: Provides instant file location using multiple search strategies (exact, name, extension, regex)
- **Interactive shell**: Offers a command-line interface for exploring and accessing files
- **Persistent caching**: Saves index to cache for quick reloads (1-hour validity)
- **Permission-aware**: Respects file system permissions and handles restricted files gracefully

## Features

### 1. Comprehensive File Indexing
- Scans directories recursively with configurable depth limits
- Indexes file metadata: size, permissions, modification date, MIME type
- Excludes common patterns (`.git/`, `node_modules/`, `__pycache__/`, hidden files, etc.)
- Handles permission errors gracefully

### 2. Multiple Search Strategies

- **Exact Match**: Direct path lookup ⚡ O(1)
- **Name Search**: Case-insensitive partial name matching ⚡ O(1)
- **Extension Search**: Find all files by extension ⚡ O(1)
- **Regex Search**: Pattern-based search O(n)

### 3. Interactive Shell Commands

| Command | Description | Example |
|---------|-------------|---------|
| `locate <name>` | Find files by name (partial match) | `locate config` |
| `search <query> [type]` | Search with strategy | `search .py extension` |
| `open <path>` | Read and display file | `open README.md` |
| `info <path>` | Show file details | `info setup.py` |
| `ls <path>` | List directory contents | `ls src/` |
| `stats` | Show index statistics | `stats` |
| `rescan` | Rebuild index | `rescan` |
| `clear` | Clear cache and rescan | `clear` |
| `exit/quit` | Exit the shell | `exit` |

### 4. Smart Caching

- Cache persists between sessions
- Auto-refreshes after 1 hour
- Stores complete index with statistics
- Falls back to full rescan if cache invalid

### 5. Multi-Index Architecture

The agent maintains multiple indices for O(1) lookups:
- `by_name`: Hash map for name-based lookups
- `by_extension`: Hash map for extension search
- `by_type`: Separate file/directory indices
- `by_directory`: Directory contents listing
- `index`: Primary path → FileEntry map

## Installation

No installation required! Just Python 3.7+:

```bash
python3 file_mapper_agent.py
```

## Usage

### Basic Scan (Non-Interactive)

```bash
# Scan current directory
python3 file_mapper_agent.py --no-interactive

# Scan specific directory with depth limit
python3 file_mapper_agent.py --root /path/to/dir --depth 5 --no-interactive

# Custom cache file
python3 file_mapper_agent.py --cache /tmp/my_index.json --no-interactive
```

### Interactive Shell

```bash
# Scan and enter interactive mode
python3 file_mapper_agent.py

# Scan specific directory
python3 file_mapper_agent.py --root ~/projects --depth 10
```

### Command Line Options

```
--root, -r DIR      Root directory to scan (default: current dir)
--depth, -d NUM     Maximum recursion depth (default: 10)
--cache, -c FILE    Cache file path (default: .file_index_cache.json)
--no-interactive, -n  Scan only, no interactive shell
--help, -h          Show help message
```

## Examples

### Example 1: Find All Python Files

```bash
$ python3 file_mapper_agent.py

🔍 mapper> search .py extension

📄 Found 12 result(s):
    1. /home/user/project/setup.py
    2. /home/user/project/filemind/database.py
    3. /home/user/project/filemind/config.py
    ...
```

### Example 2: Locate Configuration Files

```bash
🔍 mapper> locate config

📄 Found 3 result(s):
    1. config.yaml
      📍 /home/user/project/config.yaml
      📐 4.20 KB | 🕐 2024-01-15 10:30 | 📄 rw-r--r--
```

### Example 3: Find Files by Partial Name

```bash
🔍 mapper> locate main

📄 Found 2 result(s):
    1. main.py
      📍 /home/user/project/main.py
      📐 12.43 KB | 🕐 2024-01-10 09:15 | 📄 rw-r--r--
    2. __main__.py
      📍 /home/user/project/filemind/__main__.py
      📐 2.15 KB | 🕐 2024-01-12 14:20 | 📄 rw-r--r--
```

### Example 4: Read a File

```bash
🔍 mapper> open README.md

📄 Content of: /home/user/project/README.md
────────────────────────────────────────────────────────────────
# My Project

An AI-powered file management system.

## Features
- Duplicate detection
- Similar content analysis
- Smart cleanup
...
────────────────────────────────────────────────────────────────
```

### Example 5: Get Detailed File Info

```bash
🔍 mapper> info file_mapper_agent.py

📄 File Information:
──────────────────────────────────────────────────────────────────────
  Path:        /home/user/project/file_mapper_agent.py
  Name:        file_mapper_agent.py
  Type:        file
  Size:        31.67 KB (32,429 bytes)
  Created:     2026-05-04 07:40:03
  Modified:    2026-05-04 07:40:03
  Permissions: rwxrwxr-x
  Readable:    True
  Writable:    True
  Executable:  True
  MIME type:   text/x-python
  Parent:      /home/user/project
  Depth:       1
──────────────────────────────────────────────────────────────────────
```

### Example 6: List Directory Contents

```bash
🔍 mapper> ls .

📁 Contents of: /home/user/project
──────────────────────────────────────────────────────────────────────
  📄 ARCHITECTURE.md                    4.70 KB  rw-rw-r--
  📄 CHANGELOG.md                       1.28 KB  rw-rw-r--
  📄 LICENSE                            1.04 KB  rw-rw-r--
  📄 README.md                          792.00 B  rw-rw-r--
  📄 file_mapper_agent.py              31.67 KB  rwxrwxr-x
  📁 filemind                              ---  rwxrwxr-x
  📄 pyproject.toml                     1.59 KB  rw-rw-r--
──────────────────────────────────────────────────────────────────────
```

### Example 7: View Statistics

```bash
🔍 mapper> stats

📊 Index Statistics:
──────────────────────────────────────────────────────────────────────
  Root path:       /home/user/project
  Max depth:       10
  Cache file:      /home/user/project/.file_index_cache.json
  Total files:     20
  Total directories: 2
  Total size:      103.81 KB
  Unreadable:      0
  Scan time:       0.01s
  Index entries:   22
──────────────────────────────────────────────────────────────────────
```

## Architecture

### Core Data Structures

**FileEntry** - Represents a file or directory:
```python
@dataclass
class FileEntry:
    path: str          # Absolute path
    name: str          # Filename
    type: str          # 'file' or 'directory'
    size: int          # Size in bytes
    modified: float    # Modification timestamp
    created: float     # Creation timestamp
    permissions: str   # rwx string (e.g., 'rw-r--r--')
    is_readable: bool  # Read permission
    is_writable: bool  # Write permission
    is_executable: bool # Execute permission
    parent: str        # Parent directory
    depth: int         # Depth from root
    extension: str     # File extension
    mime_type: str     # MIME type
```

**Search Indices** - Multiple hash maps for O(1) lookups:
- `index: Dict[str, FileEntry]` - Primary path → entry
- `by_name: Dict[str, List[str]]` - Lowercase name → [paths]
- `by_extension: Dict[str, List[str]]` - Ext → [paths]
- `by_type: Dict[str, List[str]]` - Type → [paths]
- `by_directory: Dict[str, List[str]]` - Parent → [paths]

### Search Algorithm

1. **Exact match**: Direct hash lookup O(1)
2. **Name search**: Hash lookup → partial match fallback O(1) + O(k)
3. **Extension search**: Direct hash lookup O(1)
4. **Regex search**: Compiled regex scan O(n)

Results are limited to `max_results` (default: 100) for performance.

### Exclusion Patterns

Default regex patterns:
- `\.git/` - Git repositories
- `__pycache__/` - Python cache
- `\.pyc$` - Python bytecode
- `\.swp$` - Vim swap files
- `^\.` - Hidden files/directories
- `node_modules/` - Node.js modules
- `\.cache/` - Cache directories
- `\.venv/` - Virtual environments

## Performance

### Benchmarks
```
Files      Scan Time    Index Size    Memory
───────────────────────────────────────────────
1,000      ~0.1s        ~50 KB        ~1 MB
10,000     ~1s          ~500 KB       ~10 MB
100,000    ~10s         ~5 MB         ~100 MB
```

### Speed
- **Scan**: ~10,000 files/second (SSD)
- **Exact search**: O(1) - instant
- **Name search**: O(1) - instant
- **Extension search**: O(1) - instant
- **Regex search**: O(n) - linear scan

## Error Handling

### Permission Errors
- Silently skips unreadable files
- Increments `unreadable_files` counter
- Reports in scan summary

### Invalid Paths
- Returns empty results for unknown paths
- Provides helpful error messages

### Cache Issues
- Falls back to full rescan if cache invalid
- Reports cache age and validity
- Automatically rebuilds expired cache

## Extending

### Adding Custom Exclusion Patterns

```python
agent = FileMapperAgent(
    root_path="/my/path",
    max_depth=10,
    exclude_patterns=[
        r'\.git/',
        r'__pycache__/',
        r'custom_pattern/',
        r'\.tmp$'
    ]
)
agent.scan()
```

### Adding MIME Types

```python
agent = FileMapperAgent(root_path="/my/path")
agent.mime_types['.myext'] = 'application/x-myformat'
agent.scan()
```

### Programmatic Usage

```python
from file_mapper_agent import FileMapperAgent

# Create and scan
agent = FileMapperAgent(root_path="/my/project")
agent.scan()

# Find all Python files
py_files = agent.search(".py", search_type="extension")
for entry in py_files:
    print(f"{entry.path} ({agent._format_size(entry.size)})")

# Locate specific file
results = agent.locate("config.yaml")
if results:
    # Read file content
    content = agent.read_file(results[0].path)
    print(content)

# List directory
entries = agent.list_directory("/my/project/src")
for entry in entries:
    print(f"{entry.name:30} {agent._format_size(entry.size):>10}")

# Get file info
info = agent.get_info("/my/project/main.py")
print(f"Modified: {info['modified_date']}")
```

### Integration with Other Tools

```python
# Export to CSV
import csv

agent = FileMapperAgent(root_path="/my/project")
agent.scan()

with open('file_index.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['path', 'name', 'size', 'modified', 'type'])
    for entry in agent.index.values():
        writer.writerow([
            entry.path, entry.name, entry.size,
            entry.modified_date, entry.type
        ])
```

## Limitations

- **Symbolic links**: Not followed (prevents infinite loops)
- **Network drives**: May be slow; mount locally for best results
- **Large files**: Full content read into memory (use streams for huge files)
- **Concurrent access**: Single-threaded scan
- **Windows paths**: Uses POSIX-style internally; works on Windows via Python

## Use Cases

1. **Project Exploration**: Quickly find files in large codebases
2. **Backup Planning**: Identify large/old files
3. **Cleanup**: Find temporary/config files
4. **Migration**: Catalog files before moving
5. **Analysis**: Find duplicates, patterns
6. **Documentation**: Generate file inventories

## Troubleshooting

### No files found
- Check root path exists and is readable
- Verify exclusion patterns aren't too broad
- Check permissions on target directory

### Cache not working
- Verify write permissions in cache directory
- Check cache file isn't corrupted
- Try clearing cache with `clear` command

### Permission errors
- Run with appropriate permissions
- Check SELinux/AppArmor policies
- Verify user has read access

## License

MIT License - Free to use and modify

## Contributing

Contributions welcome! Areas for improvement:
- Full-text search within files
- File content hashing (SHA256, MD5)
- Duplicate detection
- Git integration (last commit info)
- SQLite/PostgreSQL export
- Web UI with live search
- Real-time file watching (inotify)
- Compression analysis
- File type distribution charts

## See Also

- [fd](https://github.com/sharkdp/fd) - Fast file finder
- [ripgrep](https://github.com/BurntSushi/ripgrep) - Fast grep
- [fzf](https://github.com/junegunn/fzf) - Fuzzy finder
- [tree](https://github.com/Old-Man-Programmer/tree) - Directory listing

