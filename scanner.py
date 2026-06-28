"""
File scanner module for recursively scanning directories and computing file hashes.
"""

import os
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import magic
from sqlalchemy.orm import Session

from .database import FileDatabase, FileRecord

# Supported file types for content similarity analysis
TEXT_EXTENSIONS = {'.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml', '.csv',
                   '.log', '.sh', '.bash', '.c', '.cpp', '.h', '.java', '.go', '.rs',
                   '.yaml', '.yml', '.ini', '.cfg', '.conf', '.toml', '.rst'}
DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.odt', '.rtf'}
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.svg'}
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv', '.webm', '.m4v'}
AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'}

# Files/directories to ignore
IGNORE_PATTERNS = {
    '.git', '__pycache__', 'node_modules', '.venv', 'venv', 'env',
    '.DS_Store', 'Thumbs.db', '.idea', '.vscode', '.cache'
}


class FileScanner:
    """Scans directories and collects file metadata."""

    def __init__(self, db: FileDatabase, num_workers: int = 4):
        self.db = db
        self.num_workers = num_workers
        self.mime_detector = magic.Magic(mime=True)

    def scan_directory(self, directory: str, recursive: bool = True,
                      callback: Optional[Callable[[Dict[str, Any]], None]] = None) -> int:
        """
        Scan directory and populate database.
        Returns count of files processed.
        """
        directory = Path(directory).expanduser().resolve()
        if not directory.exists():
            raise FileNotFoundError(f"Directory does not exist: {directory}")

        files_to_process = []
        if recursive:
            for root, dirs, files in os.walk(directory):
                # Skip ignored directories
                dirs[:] = [d for d in dirs if d not in IGNORE_PATTERNS]
                for filename in files:
                    if filename.startswith('.') or filename in IGNORE_PATTERNS:
                        continue
                    filepath = Path(root) / filename
                    if filepath.is_file():
                        files_to_process.append(str(filepath))
        else:
            files_to_process = [
                str(f) for f in directory.iterdir()
                if f.is_file() and not f.name.startswith('.')
            ]

        # Process files with progress bar
        processed = 0
        with tqdm(total=len(files_to_process), desc="Scanning files", unit="file") as pbar:
            with ThreadPoolExecutor(max_workers=self.num_workers) as executor:
                futures = {executor.submit(self._process_file, fp): fp for fp in files_to_process}
                for future in as_completed(futures):
                    filepath = futures[future]
                    try:
                        result = future.result()
                        if result and callback:
                            callback(result)
                        processed += 1
                        pbar.update(1)
                    except Exception as e:
                        tqdm.write(f"Error processing {filepath}: {e}")

        return processed

    def _process_file(self, filepath: str) -> Optional[Dict[str, Any]]:
        """Process a single file: get stats, compute hashes, detect mime."""
        try:
            path = Path(filepath)
            if not path.exists():
                return None

            stat = path.stat()
            mime_type = self._detect_mime_type(path)
            extension = path.suffix.lower()

            # Compute hashes (read in chunks for large files)
            hash_md5 = self._compute_hash(filepath, "md5")
            hash_sha256 = self._compute_hash(filepath, "sha256")

            file_data = {
                "path": str(path),
                "filename": path.name,
                "directory": str(path.parent),
                "size": stat.st_size,
                "mtime": stat.st_mtime,
                "atime": stat.st_atime,
                "ctime": stat.st_ctime,
                "mime_type": mime_type,
                "extension": extension,
                "hash_md5": hash_md5,
                "hash_sha256": hash_sha256,
                "is_symlink": path.is_symlink(),
            }

            # Store in database
            self.db.upsert_file(file_data)
            return file_data

        except (OSError, PermissionError) as e:
            return None

    def _detect_mime_type(self, path: Path) -> Optional[str]:
        """Detect MIME type using python-magic."""
        try:
            return self.mime_detector.from_file(str(path))
        except Exception:
            # Fallback based on extension
            ext_map = {
                '.txt': 'text/plain',
                '.py': 'text/x-python',
                '.js': 'application/javascript',
                '.html': 'text/html',
                '.css': 'text/css',
                '.json': 'application/json',
                '.md': 'text/markdown',
            }
            return ext_map.get(path.suffix.lower())

    def _compute_hash(self, filepath: str, algorithm: str = "sha256", chunk_size: int = 8192) -> Optional[str]:
        """Compute hash of file in chunks to handle large files."""
        try:
            hasher = hashlib.new(algorithm)
            with open(filepath, "rb") as f:
                while chunk := f.read(chunk_size):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except (OSError, PermissionError):
            return None

    def compute_content_similarity(self, file1: str, file2: str) -> float:
        """
        Compute content similarity between two text files.
        Returns similarity score 0.0-1.0.
        """
        try:
            with open(file1, 'r', encoding='utf-8', errors='ignore') as f1, \
                 open(file2, 'r', encoding='utf-8', errors='ignore') as f2:
                content1 = f1.read()
                content2 = f2.read()

            if not content1 or not content2:
                return 0.0

            # Use difflib for sequence matching
            from difflib import SequenceMatcher
            return SequenceMatcher(None, content1, content2).ratio()
        except Exception:
            return 0.0
