#!/usr/bin/env python3
"""
File System Mapper Agent

An intelligent agent that creates a comprehensive map of accessible drive files,
provides fast search capabilities, and enables file access operations.

Features:
- Recursive directory traversal with permission checking
- File metadata indexing (size, type, modified date, permissions)
- Fast search algorithm for file location
- Interactive file operations (open, read, stat)
- Configurable depth limits and exclusion patterns
- Persistent index caching for performance
"""

import os
import sys
import json
import stat
import hashlib
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict
import re


@dataclass
class FileEntry:
    """Represents a file/directory entry in the index."""
    path: str
    name: str
    type: str  # 'file' or 'directory'
    size: int
    modified: float
    created: Optional[float]
    permissions: str
    is_readable: bool
    is_writable: bool
    is_executable: bool
    parent: str
    depth: int
    extension: str
    mime_type: str


class FileMapperAgent:
    """
    Intelligent file system mapper and search agent.
    
    Creates comprehensive maps of accessible files and provides
    fast search and access capabilities.
    """

    def __init__(self, root_path: str = "/", max_depth: int = 10,
                 exclude_patterns: Optional[List[str]] = None,
                 cache_file: str = ".file_index_cache.json"):
        """
        Initialize the FileMapperAgent.
        
        Args:
            root_path: Root directory to start mapping from
            max_depth: Maximum recursion depth
            exclude_patterns: List of regex patterns to exclude
            cache_file: Path to cache file for persistent index
        """
        self.root_path = Path(root_path).resolve()
        self.max_depth = max_depth
        self.exclude_patterns = exclude_patterns or [
            r'\.git/',
            r'__pycache__/',
            r'\.pyc$',
            r'\.swp$',
            r'^\.',
            r'node_modules/',
            r'\.cache/',
            r'\.venv/',
            r'venv/',
        ]
        self.cache_file = cache_file
        
        # Main index: path -> FileEntry
        self.index: Dict[str, FileEntry] = {}
        
        # Search indices
        self.by_name: Dict[str, List[str]] = {}  # lowercase name -> [paths]
        self.by_extension: Dict[str, List[str]] = {}  # ext -> [paths]
        self.by_type: Dict[str, List[str]] = {}  # 'file'/'dir' -> [paths]
        self.by_directory: Dict[str, List[str]] = {}  # parent dir -> [paths]
        
        # Statistics
        self.stats = {
            'total_files': 0,
            'total_directories': 0,
            'total_size': 0,
            'unreadable_files': 0,
            'scan_time': 0,
        }
        
        self._compiled_exclusions = [re.compile(p) for p in self.exclude_patterns]
        
        # MIME type mapping
        self.mime_types = {
            '.txt': 'text/plain',
            '.py': 'text/x-python',
            '.js': 'text/javascript',
            '.html': 'text/html',
            '.css': 'text/css',
            '.json': 'application/json',
            '.xml': 'application/xml',
            '.md': 'text/markdown',
            '.yml': 'text/yaml',
            '.yaml': 'text/yaml',
            '.csv': 'text/csv',
            '.pdf': 'application/pdf',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.sh': 'application/x-shellscript',
            '.bash': 'application/x-shellscript',
            '.zsh': 'application/x-shellscript',
        }

    def _should_exclude(self, path: Path, rel_path: str) -> bool:
        """Check if a path should be excluded from indexing."""
        # Don't exclude the root directory itself even if its relative path is '.'
        if path == self.root_path:
            return False
        
        path_str = str(rel_path) + ('/' if path.is_dir() else '')
        for pattern in self._compiled_exclusions:
            if pattern.search(path_str):
                return True
        return False

    def _get_permissions(self, mode: int) -> str:
        """Convert stat mode to permission string (rwx format)."""
        perms = ''
        perms += 'r' if mode & stat.S_IRUSR else '-'
        perms += 'w' if mode & stat.S_IWUSR else '-'
        perms += 'x' if mode & stat.S_IXUSR else '-'
        perms += 'r' if mode & stat.S_IRGRP else '-'
        perms += 'w' if mode & stat.S_IWGRP else '-'
        perms += 'x' if mode & stat.S_IXGRP else '-'
        perms += 'r' if mode & stat.S_IROTH else '-'
        perms += 'w' if mode & stat.S_IWOTH else '-'
        perms += 'x' if mode & stat.S_IXOTH else '-'
        return perms

    def _get_mime_type(self, extension: str) -> str:
        """Get MIME type for a file extension."""
        return self.mime_types.get(extension.lower(), 'application/octet-stream')

    def _scan_directory(self, dir_path: Path, depth: int):
        """Recursively scan a directory."""
        if depth > self.max_depth:
            return
        
        try:
            # Add directory itself to index
            dir_stat = dir_path.stat()
            rel_path = dir_path.relative_to(self.root_path)
            
            if self._should_exclude(dir_path, rel_path):
                return
            
            parent = str(dir_path.parent) if dir_path != self.root_path else ""
            
            dir_entry = FileEntry(
                path=str(dir_path),
                name=dir_path.name,
                type='directory',
                size=dir_stat.st_size,
                modified=dir_stat.st_mtime,
                created=getattr(dir_stat, 'st_birthtime', dir_stat.st_mtime),
                permissions=self._get_permissions(dir_stat.st_mode),
                is_readable=os.access(dir_path, os.R_OK),
                is_writable=os.access(dir_path, os.W_OK),
                is_executable=os.access(dir_path, os.X_OK),
                parent=parent,
                depth=depth,
                extension='',
                mime_type='inode/directory'
            )
            
            self._add_to_index(dir_entry)
            self.stats['total_directories'] += 1
            
            # Scan contents
            if dir_entry.is_readable:
                try:
                    for entry in dir_path.iterdir():
                        rel_entry_path = entry.relative_to(self.root_path)
                        
                        if self._should_exclude(entry, rel_entry_path):
                            continue
                        
                        if entry.is_dir():
                            self._scan_directory(entry, depth + 1)
                        else:
                            self._scan_file(entry, depth + 1)
                except PermissionError:
                    self.stats['unreadable_files'] += 1
                except Exception:
                    pass
        
        except (PermissionError, OSError):
            self.stats['unreadable_files'] += 1
        except Exception:
            pass

    def _scan_file(self, file_path: Path, depth: int):
        """Scan and index a single file."""
        try:
            stat_info = file_path.stat()
            rel_path = file_path.relative_to(self.root_path)
            
            parent = str(file_path.parent)
            extension = file_path.suffix.lower()
            
            file_entry = FileEntry(
                path=str(file_path),
                name=file_path.name,
                type='file',
                size=stat_info.st_size,
                modified=stat_info.st_mtime,
                created=getattr(stat_info, 'st_birthtime', stat_info.st_mtime),
                permissions=self._get_permissions(stat_info.st_mode),
                is_readable=os.access(file_path, os.R_OK),
                is_writable=os.access(file_path, os.W_OK),
                is_executable=os.access(file_path, os.X_OK),
                parent=parent,
                depth=depth,
                extension=extension,
                mime_type=self._get_mime_type(extension)
            )
            
            self._add_to_index(file_entry)
            self.stats['total_files'] += 1
            self.stats['total_size'] += stat_info.st_size
        
        except (PermissionError, OSError):
            self.stats['unreadable_files'] += 1
        except Exception:
            pass

    def _add_to_index(self, entry: FileEntry):
        """Add a file entry to all search indices."""
        path = entry.path
        self.index[path] = entry
        
        # Index by name
        name_lower = entry.name.lower()
        if name_lower not in self.by_name:
            self.by_name[name_lower] = []
        self.by_name[name_lower].append(path)
        
        # Partial name matching
        for i in range(len(entry.name)):
            substr = entry.name[:i+1].lower()
            if substr and substr != name_lower:
                if substr not in self.by_name:
                    self.by_name[substr] = []
                if path not in self.by_name[substr]:
                    self.by_name[substr].append(path)
        
        # Index by extension
        if entry.extension:
            if entry.extension not in self.by_extension:
                self.by_extension[entry.extension] = []
            self.by_extension[entry.extension].append(path)
        
        # Index by type
        if entry.type not in self.by_type:
            self.by_type[entry.type] = []
        self.by_type[entry.type].append(path)
        
        # Index by directory
        if entry.parent:
            if entry.parent not in self.by_directory:
                self.by_directory[entry.parent] = []
            self.by_directory[entry.parent].append(path)

    def scan(self) -> Dict[str, Any]:
        """
        Scan the file system starting from root_path.
        
        Returns:
            Dictionary containing scan statistics
        """
        print(f"\n{'='*70}")
        print(f"  File System Mapper Agent - Scanning")
        print(f"{'='*70}")
        print(f"Root: {self.root_path}")
        print(f"Max Depth: {self.max_depth}")
        print(f"{'='*70}\n")
        
        start_time = time.time()
        
        try:
            if not self.root_path.exists():
                print(f"❌ Error: Root path does not exist: {self.root_path}")
                return self.stats
            
            if not os.access(self.root_path, os.R_OK):
                print(f"❌ Error: No read permission for: {self.root_path}")
                return self.stats
            
            # Check if cache exists and is recent (less than 1 hour old)
            # Don't use cache if root_path is the same as working directory
            # to ensure we get fresh data
            cache_path = Path(self.cache_file)
            cache_path = cache_path.resolve() if cache_path.is_absolute() else (Path.cwd() / self.cache_file).resolve()
            self.cache_file = str(cache_path)
            if self._load_cache():
                print(f"📦 Loaded from cache: {len(self.index)} entries")
                return self.stats
            
            print(f"🔍 Scanning file system...")
            self._scan_directory(self.root_path, depth=0)
            
            self.stats['scan_time'] = time.time() - start_time
            
            # Save cache
            self._save_cache()
        
        except Exception as e:
            print(f"❌ Error during scan: {e}")
            import traceback
            traceback.print_exc()
        
        return self.stats

    def _format_size(self, size: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} PB"

    def search(self, query: str, search_type: str = 'auto') -> List[FileEntry]:
        """
        Search for files using multiple strategies.
        
        Args:
            query: Search query
            search_type: 'exact' | 'name' | 'extension' | 'regex' | 'auto'
        
        Returns:
            List of matching FileEntry objects
        """
        matches = []
        query_lower = query.lower().strip()
        
        if not query_lower:
            return matches
        
        # Auto-detect search type
        if search_type == 'auto':
            if query_lower.startswith('.'):
                search_type = 'extension'
            elif '*' in query_lower or '?' in query_lower:
                search_type = 'regex'
            elif query_lower in self.by_name:
                search_type = 'name'
            else:
                search_type = 'name'  # Try partial name matching
        
        if search_type == 'exact':
            # Exact path match
            if query in self.index:
                matches.append(self.index[query])
        
        elif search_type == 'extension':
            # Search by extension
            matches = [self.index[p] for p in self.by_extension.get(query_lower, [])]
        
        elif search_type == 'name':
            # Search by exact name match
            paths = self.by_name.get(query_lower, [])
            matches = [self.index[p] for p in paths]
            
            # If no exact match, try partial
            if not matches:
                for name, paths in self.by_name.items():
                    if query_lower in name:
                        matches.extend([self.index[p] for p in paths])
        
        elif search_type == 'regex':
            # Regex search
            try:
                pattern = re.compile(query_lower)
                for path, entry in self.index.items():
                    if pattern.search(entry.name):
                        matches.append(entry)
            except re.error:
                print(f"⚠️  Invalid regex pattern: {query}")
        
        return matches

    def locate(self, filename: str, max_results: int = 100) -> List[FileEntry]:
        """
        Locate a file by name (case-insensitive, supports partial matches).
        
        Args:
            filename: Name of file to locate
            max_results: Maximum number of results to return
        
        Returns:
            List of matching FileEntry objects
        """
        results = self.search(filename, search_type='auto')
        return results[:max_results]

    def _save_cache(self):
        """Save index to cache file."""
        try:
            cache_data = {
                'index': {k: asdict(v) for k, v in self.index.items()},
                'stats': self.stats,
                'root_path': str(self.root_path),
                'timestamp': datetime.now().isoformat(),
            }
            with open(self.cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
        except Exception as e:
            print(f"⚠️  Warning: Could not save cache: {e}")

    def _load_cache(self) -> bool:
        """Load index from cache file if valid."""
        try:
            if not os.path.exists(self.cache_file):
                return False
            
            with open(self.cache_file, 'r') as f:
                cache_data = json.load(f)
            
            # Check if cache is for same root path and is recent
            cache_time = datetime.fromisoformat(cache_data['timestamp'])
            age = (datetime.now() - cache_time).total_seconds()
            
            if cache_data.get('root_path') != str(self.root_path):
                return False
            
            if age > 3600:  # 1 hour
                print(f"⚠️  Cache is {age/60:.0f} minutes old, rebuilding...")
                return False
            
            # Restore index
            for path, entry_dict in cache_data['index'].items():
                self.index[path] = FileEntry(**entry_dict)
            
            self.stats = cache_data['stats']
            
            # Rebuild search indices
            for entry in self.index.values():
                # by_name
                name_lower = entry.name.lower()
                if name_lower not in self.by_name:
                    self.by_name[name_lower] = []
                if entry.path not in self.by_name[name_lower]:
                    self.by_name[name_lower].append(entry.path)
                
                # by_extension
                if entry.extension:
                    if entry.extension not in self.by_extension:
                        self.by_extension[entry.extension] = []
                    if entry.path not in self.by_extension[entry.extension]:
                        self.by_extension[entry.extension].append(entry.path)
                
                # by_type
                if entry.type not in self.by_type:
                    self.by_type[entry.type] = []
                if entry.path not in self.by_type[entry.type]:
                    self.by_type[entry.type].append(entry.path)
                
                # by_directory
                if entry.parent:
                    if entry.parent not in self.by_directory:
                        self.by_directory[entry.parent] = []
                    if entry.path not in self.by_directory[entry.parent]:
                        self.by_directory[entry.parent].append(entry.path)
            
            return True
        except Exception:
            return False

    def _print_summary(self):
        """Print scan summary."""
        print(f"\n{'='*70}")
        print(f"  Scan Complete")
        print(f"{'='*70}")
        print(f"  Files indexed:     {self.stats['total_files']:,}")
        print(f"  Directories:       {self.stats['total_directories']:,}")
        print(f"  Total size:        {self._format_size(self.stats['total_size'])}")
        print(f"  Unreadable:        {self.stats['unreadable_files']}")
        print(f"  Scan time:         {self.stats['scan_time']:.2f} seconds")
        print(f"{'='*70}\n")

    def open_file(self, file_path: str, mode: str = 'r', 
                  encoding: str = 'utf-8') -> Optional[Any]:
        """
        Open and optionally read a file.
        
        Args:
            file_path: Path to the file
            mode: File open mode ('r', 'rb', 'w', etc.)
            encoding: Text encoding for reading
        
        Returns:
            File object or content
        """
        try:
            if 'r' in mode:
                if file_path not in self.index:
                    print(f"⚠️  File not in index: {file_path}")
                    return None
                
                entry = self.index[file_path]
                if not entry.is_readable:
                    print(f"⚠️  No read permission: {file_path}")
                    return None
                
                # Check if it's a text file
                if entry.mime_type.startswith('text/') or entry.extension in ['.py', '.js', '.html', '.css', '.md', '.json', '.yml', '.yaml', '.txt', '.csv']:
                    with open(file_path, mode, encoding=encoding) as f:
                        return f.read()
                else:
                    print(f"ℹ️  Binary file: {file_path} ({entry.mime_type})")
                    print(f"   Size: {self._format_size(entry.size)}")
                    print(f"   Use mode='rb' to read as binary")
                    return None
            else:
                return open(file_path, mode, encoding=encoding)
        
        except Exception as e:
            print(f"❌ Error opening file: {e}")
            return None

    def read_file(self, file_path: str, encoding: str = 'utf-8', 
                  max_lines: int = 1000) -> Optional[str]:
        """
        Read the first max_lines of a file.
        
        Args:
            file_path: Path to file
            encoding: Text encoding
            max_lines: Maximum lines to read
        
        Returns:
            File content as string
        """
        content = self.open_file(file_path, 'r', encoding)
        if content is None:
            return None
        
        lines = content.split('\n')
        if len(lines) > max_lines:
            return '\n'.join(lines[:max_lines]) + f"\n\n... ({len(lines) - max_lines} more lines)"
        return content

    def get_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a file.
        
        Args:
            file_path: Path to file
        
        Returns:
            Dictionary with file information
        """
        if file_path not in self.index:
            print(f"⚠️  File not in index: {file_path}")
            return None
        
        entry = self.index[file_path]
        info = asdict(entry)
        info['modified_date'] = datetime.fromtimestamp(entry.modified).strftime('%Y-%m-%d %H:%M:%S')
        info['created_date'] = datetime.fromtimestamp(entry.created).strftime('%Y-%m-%d %H:%M:%S') if entry.created else 'N/A'
        info['size_formatted'] = self._format_size(entry.size)
        return info

    def list_directory(self, dir_path: str, show_hidden: bool = False) -> List[FileEntry]:
        """
        List contents of a directory.
        
        Args:
            dir_path: Directory path
            show_hidden: Whether to show hidden files
        
        Returns:
            List of FileEntry objects
        """
        if dir_path not in self.index:
            print(f"⚠️  Directory not in index: {dir_path}")
            return []
        
        entries = []
        for path in sorted(self.by_directory.get(dir_path, [])):
            if path in self.index:
                entry = self.index[path]
                if show_hidden or not entry.name.startswith('.'):
                    entries.append(entry)
        
        return entries

    def interactive_shell(self):
        """
        Run an interactive shell for file operations.
        """
        print(f"\n{'='*70}")
        print(f"  🗂️  File Mapper Agent - Interactive Shell")
        print(f"{'='*70}")
        print(f"Root: {self.root_path}")
        print(f"Files indexed: {len(self.index):,}")
        print(f"{'='*70}")
        print(f"\nCommands:")
        print(f"  locate <name>    - Find files by name (partial match)")
        print(f"  search <query>   - Search with type:exact|name|extension")
        print(f"  open <path>      - Open and read a file")
        print(f"  info <path>      - Get file information")
        print(f"  ls <path>        - List directory contents")
        print(f"  stats            - Show index statistics")
        print(f"  rescan           - Rescan file system")
        print(f"  clear            - Clear cache and rescan")
        print(f"  exit/quit        - Exit the shell")
        print(f"{'='*70}\n")
        
        while True:
            try:
                command = input("🔍 mapper> ").strip()
                
                if not command:
                    continue
                
                parts = command.split(maxsplit=1)
                cmd = parts[0].lower()
                args = parts[1] if len(parts) > 1 else ""
                
                if cmd in ['exit', 'quit', 'q']:
                    print("👋 Goodbye!\n")
                    break
                
                elif cmd == 'locate':
                    if not args:
                        print("❌ Usage: locate <filename>")
                        continue
                    results = self.locate(args)
                    if results:
                        print(f"\n📄 Found {len(results)} result(s):")
                        for i, entry in enumerate(results[:50], 1):
                            print(f"  {i:3}. {entry.name}")
                            print(f"      📍 {entry.path}")
                            print(f"      📐 {self._format_size(entry.size)} | "
                                  f"🕐 {datetime.fromtimestamp(entry.modified).strftime('%Y-%m-%d %H:%M')} | "
                                  f"📄 {entry.permissions}")
                        if len(results) > 50:
                            print(f"  ... and {len(results) - 50} more results")
                        print()
                    else:
                        print(f"❌ No files found matching: {args}\n")
                
                elif cmd == 'search':
                    if not args:
                        print("❌ Usage: search <query> [type]")
                        continue
                    search_parts = args.split(maxsplit=1)
                    query = search_parts[0]
                    search_type = search_parts[1] if len(search_parts) > 1 else 'auto'
                    results = self.search(query, search_type)
                    if results:
                        print(f"\n📄 Found {len(results)} result(s):")
                        for i, entry in enumerate(results[:50], 1):
                            print(f"  {i:3}. {entry.path}")
                        if len(results) > 50:
                            print(f"  ... and {len(results) - 50} more results")
                        print()
                    else:
                        print(f"❌ No results for: {query}\n")
                
                elif cmd == 'open':
                    if not args:
                        print("❌ Usage: open <filepath>")
                        continue
                    path = self._resolve_path(args)
                    content = self.read_file(path)
                    if content is not None:
                        print(f"\n📄 Content of: {path}")
                        print(f"{'─'*70}")
                        print(content[:2000])
                        if len(content) > 2000:
                            print(f"\n... (truncated, {len(content) - 2000} more chars)")
                        print(f"{'─'*70}\n")
                
                elif cmd == 'info':
                    if not args:
                        print("❌ Usage: info <filepath>")
                        continue
                    path = self._resolve_path(args)
                    info = self.get_info(path)
                    if info:
                        print(f"\n📄 File Information:")
                        print(f"{'─'*70}")
                        print(f"  Path:        {info['path']}")
                        print(f"  Name:        {info['name']}")
                        print(f"  Type:        {info['type']}")
                        print(f"  Size:        {info['size_formatted']} ({info['size']} bytes)")
                        print(f"  Created:     {info['created_date']}")
                        print(f"  Modified:    {info['modified_date']}")
                        print(f"  Permissions: {info['permissions']}")
                        print(f"  Readable:    {info['is_readable']}")
                        print(f"  Writable:    {info['is_writable']}")
                        print(f"  Executable:  {info['is_executable']}")
                        print(f"  MIME type:   {info['mime_type']}")
                        print(f"  Parent:      {info['parent']}")
                        print(f"  Depth:       {info['depth']}")
                        print(f"{'─'*70}\n")
                
                elif cmd == 'ls':
                    path = self._resolve_path(args) if args else str(self.root_path)
                    entries = self.list_directory(path)
                    if entries:
                        print(f"\n📁 Contents of: {path}")
                        print(f"{'─'*70}")
                        for entry in entries:
                            icon = '📄' if entry.type == 'file' else '📁'
                            size_str = self._format_size(entry.size) if entry.type == 'file' else '---'
                            print(f"  {icon} {entry.name:40} {size_str:>10}  {entry.permissions}")
                        print(f"{'─'*70}\n")
                    else:
                        print(f"❌ Directory not found or empty: {path}\n")
                
                elif cmd == 'stats':
                    print(f"\n📊 Index Statistics:")
                    print(f"{'─'*70}")
                    print(f"  Root path:       {self.root_path}")
                    print(f"  Max depth:       {self.max_depth}")
                    print(f"  Cache file:      {self.cache_file}")
                    print(f"  Total files:     {self.stats['total_files']:,}")
                    print(f"  Total directories: {self.stats['total_directories']:,}")
                    print(f"  Total size:      {self._format_size(self.stats['total_size'])}")
                    print(f"  Unreadable:      {self.stats['unreadable_files']}")
                    print(f"  Scan time:       {self.stats['scan_time']:.2f}s")
                    print(f"  Index entries:   {len(self.index):,}")
                    print(f"{'─'*70}\n")
                
                elif cmd == 'rescan':
                    print("🔄 Rescanning...")
                    self.index.clear()
                    self.by_name.clear()
                    self.by_extension.clear()
                    self.by_type.clear()
                    self.by_directory.clear()
                    self.scan()
                
                elif cmd == 'clear':
                    import os
                    if os.path.exists(self.cache_file):
                        os.remove(self.cache_file)
                    print("🗑️  Cache cleared.")
                    self.index.clear()
                    self.by_name.clear()
                    self.by_extension.clear()
                    self.by_type.clear()
                    self.by_directory.clear()
                    self.scan()
                
                else:
                    print(f"❌ Unknown command: {cmd}")
            
            except KeyboardInterrupt:
                print("\n👋 Goodbye!\n")
                break
            except EOFError:
                print("\n👋 Goodbye!\n")
                break
            except Exception as e:
                print(f"❌ Error: {e}\n")

    def _resolve_path(self, path: str) -> str:
        """Resolve relative or abbreviated paths."""
        if path in self.index:
            return path
        
        # Try relative to root
        full_path = str((self.root_path / path).resolve())
        if full_path in self.index:
            return full_path
        
        # Try partial match
        matches = [p for p in self.index if path in p]
        if len(matches) == 1:
            return matches[0]
        elif matches:
            print(f"⚠️  Multiple matches for '{path}':")
            for m in matches[:5]:
                print(f"  - {m}")
        
        return path


def main():
    """
    Main entry point for the File Mapper Agent.
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='File System Mapper Agent')
    parser.add_argument('--root', '-r', default=os.getcwd(),
                        help='Root directory to scan (default: current dir)')
    parser.add_argument('--depth', '-d', type=int, default=10,
                        help='Maximum recursion depth (default: 10)')
    parser.add_argument('--cache', '-c', default='.file_index_cache.json',
                        help='Cache file path (default: .file_index_cache.json)')
    parser.add_argument('--no-interactive', '-n', action='store_true',
                        help='Scan only, no interactive shell')
    
    args = parser.parse_args()
    
    # Create and initialize agent
    agent = FileMapperAgent(
        root_path=args.root,
        max_depth=args.depth,
        cache_file=args.cache
    )
    
    # Scan the file system
    agent.scan()
    
    if not args.no_interactive:
        # Enter interactive shell
        agent.interactive_shell()
    else:
        # Just show statistics
        agent._print_summary()


if __name__ == '__main__':
    main()
