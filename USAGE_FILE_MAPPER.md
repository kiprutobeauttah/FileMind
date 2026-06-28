# File Mapper Agent - Quick Start Guide

Three interfaces to explore, search, and access your file system.

## 📋 Overview

| Interface | Type | Best For |
|-----------|------|----------|
| **CLI** | Terminal | Scripting, remote servers, quick searches |
| **GUI Desktop** | Tkinter | Local use, visual exploration |
| **Web GUI** | HTTP Server | Browser access, team sharing |

## 🚀 Quick Start

### 1. CLI (Command Line)

```bash
# Interactive exploration
python3 file_mapper_agent.py

# Scan specific directory
python3 file_mapper_agent.py --root /path/to/dir --depth 5

# Non-interactive scan
python3 file_mapper_agent.py --no-interactive

# In-shell commands
> locate config          # Find config files
> search .py extension   # List all Python files
> open README.md         # Read a file
> info main.py           # File details
> stats                  # Index statistics
```

### 2. Desktop GUI

```bash
python3 file_mapper_gui.py
```

**Features:**
- Modern dark theme with cards
- Search-as-you-type
- Click to open files
- File info modal
- Auto-scan on startup

### 3. Web GUI

```bash
python3 file_mapper_web.py
```

Then open: `http://localhost:8888`

**Features:**
- Responsive design
- Works on any device
- Shareable URLs
- JSON API endpoints

## 🔍 Search Examples

### CLI
```bash
# Partial name match
> locate main          # Finds: main.py, __main__.py

# By extension
> search .py extension  # All Python files

# Regex
> search '^test_.*\.py$' regex  # Test files
```

### Web API
```bash
curl "http://localhost:8888/api/search?q=.py&type=extension"
curl "http://localhost:8888/api/info?path=/path/to/file"
curl "http://localhost:8888/api/stats"
```

## 💡 Key Features

### Intelligent Indexing
- Recursive directory scanning
- Configurable depth limits
- Excludes: `.git/`, `node_modules/`, `__pycache__/`, hidden files
- Persistent cache (1-hour validity)

### Fast Search
- O(1) exact match (hash lookup)
- O(1) name search (hash map)
- O(1) extension search (hash map)
- O(n) regex (compiled patterns)

### File Operations
- Read text files (auto-detected)
- Binary file warnings
- Detailed metadata
- Permission checking

## 🎨 Modern Design

All interfaces use clean, dark-mode design:

```
Color Scheme:
  Background: #0d1117 (dark gray)
  Cards:      #161b22 (darker gray)
  Accent:     #58a6ff (blue)
  Text:       #c9d1d9 (light gray)
  Muted:      #8b949e (gray)
```

## 📦 Files

- `file_mapper_agent.py`  - Core CLI agent (324 lines)
- `file_mapper_gui.py`    - Desktop GUI (837 lines)
- `file_mapper_web.py`    - Web GUI (329 lines)
- `README_FILE_MAPPER.md` - Full documentation

## 🔄 Architecture

### Core: FileMapperAgent
```
FileEntry (dataclass)
  ├─ path, name, type
  ├─ size, permissions
  ├─ timestamps
  └─ MIME type

Search Indices (O(1) lookups)
  ├─ index: path → FileEntry
  ├─ by_name: lowercase → [paths]
  ├─ by_extension: .ext → [paths]
  ├─ by_type: file/dir → [paths]
  └─ by_directory: parent → [paths]
```

## ⚡ Performance

```
Files    Scan Time    Memory
───────────────────────────────
1,000    ~0.1s        ~1 MB
10,000   ~1s          ~10 MB
100,000  ~10s         ~100 MB
```

## 🎯 Use Cases

1. **Code exploration** - Find files fast in large repos
2. **Backup planning** - Identify large/old files
3. **Cleanup** - Find temp/config files
4. **Documentation** - Generate file inventories
5. **Migration** - Catalog before moving

## 🔧 Configuration

```python
from file_mapper_agent import FileMapperAgent

agent = FileMapperAgent(
    root_path="/my/project",
    max_depth=10,
    exclude_patterns=[
        r'\.git/',
        r'__pycache__/',
        r'custom_pattern/'
    ],
    cache_file=".my_index.json"
)

agent.scan()
results = agent.locate("config.yaml")
```

## 🚦 Troubleshooting

**No files found:**
- Check root path exists
- Verify read permissions
- Check exclusion patterns

**Cache issues:**
- Delete `.file_index_cache.json`
- Agent will rebuild automatically

**Permission errors:**
- Run with appropriate access
- Check directory permissions

## 📚 Next Steps

- Read `README_FILE_MAPPER.md` for full docs
- Try all three interfaces
- Customize exclusion patterns
- Integrate with your workflows

---

**Built with:** Python 3.7+ | Zero dependencies (except GUI)
**License:** MIT
