# FileMind - Usage Examples

## Quick Start

1. **Install dependencies:**
```bash
pip install -r requirements.txt
# or
pip install -e .
```

2. **Scan a directory:**
```bash
filemind scan ~/Documents
filemind scan ~/Downloads --workers 8  # faster with more threads
filemind scan ~/Pictures --force  # ignore cache and rescan
```

3. **Find duplicates:**
```bash
filemind duplicates
filemind duplicates --sort-by wasted  # sort by space saved
filemind duplicates --min-size 3  # groups with at least 3 files
```

4. **Get cleanup suggestions:**
```bash
filemind cleanup
filemind cleanup --min-age 365 --large 1000  # files >1GB, not accessed in 1 year
filemind cleanup --limit 10  # top 10 suggestions
```

5. **Intelligent search:**
```bash
filemind find "vacation photos"
filemind find "report" --strategy content  # search inside files
filemind find "*.pdf" --strategy pattern  # glob search
```

6. **Find similar files:**
```bash
filemind similar --threshold 0.9  # very similar (90%+)
filemind similar --max-size 2  # only compare files <2MB for speed
```

7. **File info:**
```bash
filemind info ~/Documents/contract.pdf
```

8. **Filesystem stats:**
```bash
filemind stats ~/Downloads
```

9. **Delete a file safely:**
```bash
filemind delete ~/Downloads/temp.zip
```

## Common Workflows

### 1. Clean up Downloads folder
```bash
# First, scan the folder
filemind scan ~/Downloads

# See what's taking space
filemind duplicates
filemind cleanup --limit 30

# See largest files
filemind find "*" --strategy name --limit 50 | sort by size manually

# Delete unneeded files one by one
filemind delete ~/Downloads/old-installer.dmg
```

### 2. Find duplicate photos
```bash
filemind scan ~/Pictures
filemind duplicates
filemind similar --threshold 0.95  # near-identical photos (edited copies)
```

### 3. Merge similar documents
```bash
filemind similar --threshold 0.8
# Review pairs, manually merge the similar ones
```

### 4. Locate a missing file
```bash
# Search by filename (fuzzy)
filemind find "invoice"  # finds Invoice.pdf, invoice_2024.pdf, etc.

# Search inside files (if text/PDF)
filemind find "Acme Corporation" --strategy content

# Find by type
filemind find "*.jpg" --strategy pattern
```

## Tips

- **First scan** can take time. Use `--workers` to speed up (4-8 is good).
- Cache is stored in `~/.filemind/filemind.db`. Delete it to start fresh.
- Image similarity uses perceptual hashing - works even if images are resized or slightly edited.
- Text similarity uses SequenceMatcher - best for documents, code files.
- Cleanup suggestions combine multiple factors: age, size, duplicates.
- Always review suggestions before deleting files.
- Use `--force` to rescan directories that may have changed.
- Excluded directories: `.git`, `node_modules`, `__pycache__`, `.venv`, etc.

## Troubleshooting

**No files found?** The directory may not have been indexed yet. Run `filemind scan` first.

**Scan is slow?** Adjust `--workers`, or exclude large binary directories via config.

**Image similarity not working?** Images need to be reasonably similar (same content, minor edits). Very different images won't match.

**Permission errors?** Some files may be inaccessible. The agent skips them and continues.
