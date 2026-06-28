"""
Intelligent search module for finding files by name, content, and relevance.
"""

import os
import re
import math
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict, Counter
from difflib import SequenceMatcher
from datetime import datetime, timedelta

from .database import FileDatabase, FileRecord


@dataclass
class SearchResult:
    """Represents a file found during search."""
    file: FileRecord
    score: float  # 0-1 relevance score
    match_type: str  # 'name', 'content', 'fuzzy', 'semantic', 'date', 'size', 'type', 'similarity'
    snippet: Optional[str] = None


class IntelligentSearcher:
    """Advanced file search with multiple unique strategies."""

    def __init__(self, db: FileDatabase):
        self.db = db

    def _get_session(self):
        return self.db.get_session()

    def search_by_name(self, query: str,
                       fuzzy_threshold: float = 0.6,
                       limit: int = 50) -> List[SearchResult]:
        """
        Search files by filename using exact and fuzzy matching.
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            results = []

            query_lower = query.lower()
            query_tokens = set(query_lower.split())

            for f in all_files:
                filename = f.filename.lower()
                dirname = Path(f.directory).name.lower()
                name_tokens = set(filename.split())

                # Exact substring match (highest score)
                if query_lower in filename or query_lower == dirname:
                    results.append(SearchResult(f, 1.0, 'name', None))
                # Token overlap match
                elif query_tokens & name_tokens:
                    overlap = len(query_tokens & name_tokens) / max(len(query_tokens), len(name_tokens))
                    results.append(SearchResult(f, 0.9 * overlap, 'name', None))
                # Fuzzy name match
                else:
                    name_sim = SequenceMatcher(None, query_lower, filename).ratio()
                    dir_sim = SequenceMatcher(None, query_lower, dirname).ratio()
                    best_sim = max(name_sim, dir_sim)
                    if best_sim >= fuzzy_threshold:
                        results.append(SearchResult(f, best_sim, 'fuzzy', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def search_by_content(self, query: str,
                          context_lines: int = 2,
                          max_file_size_mb: int = 5,
                          limit: int = 50) -> List[SearchResult]:
        """
        Search file contents for query string.
        """
        session = self._get_session()
        try:
            max_bytes = max_file_size_mb * 1024 * 1024
            candidate_files = session.query(FileRecord).filter(
                FileRecord.size <= max_bytes
            ).all()

            results = []
            query_lower = query.lower()

            for f in candidate_files:
                try:
                    with open(f.path, 'r', encoding='utf-8', errors='ignore') as file:
                        lines = file.readlines()

                    matches = []
                    for line_num, line in enumerate(lines, 1):
                        if query_lower in line.lower():
                            snippet = self._extract_snippet(line, query, context_lines)
                            matches.append((line_num, snippet))

                    if matches:
                        score = min(1.0, len(matches) / 10.0)
                        results.append(SearchResult(f, score, 'content', matches[0][1]))
                except Exception:
                    continue

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def _extract_snippet(self, line: str, query: str, context_lines: int) -> str:
        """Extract a snippet around the match."""
        highlighted = re.sub(f"({re.escape(query)})", r"[bold]\1[/bold]", line, flags=re.IGNORECASE)
        return highlighted.strip()

    def search_by_similarity(self, reference_path: str,
                             method: str = "name",
                             limit: int = 20) -> List[SearchResult]:
        """
        Find files similar to a reference file using multiple similarity metrics.
        Methods: 'name', 'size', 'type', 'date', 'name+size'
        """
        session = self._get_session()
        try:
            ref = session.query(FileRecord).filter_by(path=reference_path).first()
            if not ref:
                return []

            all_files = session.query(FileRecord).filter(
                FileRecord.path != reference_path
            ).all()

            results = []
            ref_name = ref.filename.lower()
            ref_size = ref.size
            ref_ext = ref.extension.lower() if ref.extension else ""
            ref_mtime = ref.mtime

            for f in all_files:
                scores = []

                if method in ('name', 'name+size'):
                    name_sim = SequenceMatcher(None, ref_name, f.filename.lower()).ratio()
                    scores.append(('name', name_sim, 0.5))

                if method in ('size', 'name+size'):
                    size_ratio = min(ref_size, f.size) / max(ref_size, f.size) if max(ref_size, f.size) > 0 else 0
                    scores.append(('size', size_ratio, 0.3))

                if method in ('type',):
                    ext_sim = 1.0 if ref_ext == (f.extension.lower() if f.extension else "") else 0.0
                    scores.append(('type', ext_sim, 0.2))

                if method in ('date',):
                    days_diff = abs(ref_mtime - f.mtime) / 86400
                    date_sim = max(0, 1 - days_diff / 30)
                    scores.append(('date', date_sim, 0.4))

                total = sum(score * weight for _, score, weight in scores) / sum(w for _, _, w in scores)
                if total > 0.4:
                    match_type = '+'.join(s for s, _, _ in scores)
                    results.append(SearchResult(f, total, f'similarity:{match_type}', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def search_by_date_range(self, start_date: Optional[datetime] = None,
                             end_date: Optional[datetime] = None,
                             field: str = "modified",
                             limit: int = 50) -> List[SearchResult]:
        """
        Search files by modification/access date range.
        Fields: 'modified', 'accessed', 'created'
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            results = []

            for f in all_files:
                if field == "modified":
                    ts = f.mtime
                elif field == "accessed":
                    ts = f.atime
                else:
                    continue

                dt = datetime.fromtimestamp(ts)

                if start_date and dt < start_date:
                    continue
                if end_date and dt > end_date:
                    continue

                # Score by recency
                age_days = (datetime.now() - dt).days
                score = max(0.0, 1.0 - age_days / 365.0)
                results.append(SearchResult(f, score, 'date', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def search_by_size(self, min_size_mb: Optional[float] = None,
                       max_size_mb: Optional[float] = None,
                       exact_mb: Optional[float] = None,
                       limit: int = 50) -> List[SearchResult]:
        """
        Search files by size criteria.
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            results = []
            min_bytes = min_size_mb * 1024 * 1024 if min_size_mb else None
            max_bytes = max_size_mb * 1024 * 1024 if max_size_mb else None
            exact_bytes = exact_mb * 1024 * 1024 if exact_mb else None

            for f in all_files:
                size = f.size

                if exact_bytes is not None:
                    if abs(size - exact_bytes) / exact_bytes > 0.05:
                        continue
                    score = 1.0 - abs(size - exact_bytes) / exact_bytes
                else:
                    if min_bytes is not None and size < min_bytes:
                        continue
                    if max_bytes is not None and size > max_bytes:
                        continue

                    if min_bytes and max_bytes:
                        score = 1.0 if min_bytes <= size <= max_bytes else 0.0
                    elif min_bytes:
                        score = min(1.0, size / (min_bytes * 2))
                    else:
                        score = 1.0

                results.append(SearchResult(f, score, 'size', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def search_by_type(self, extension: Optional[str] = None,
                       mime_category: Optional[str] = None,
                       limit: int = 50) -> List[SearchResult]:
        """
        Search files by extension or MIME category.
        """
        session = self._get_session()
        try:
            query = session.query(FileRecord)
            results = []

            all_files = query.all()

            for f in all_files:
                match = False
                score = 1.0

                if extension:
                    ext = f.extension.lower() if f.extension else ""
                    if ext == extension.lower():
                        match = True
                    else:
                        match = False

                if mime_category and match is not False:
                    mime = (f.mime_type or "").lower()
                    if mime_category.lower() in mime:
                        match = True
                    else:
                        match = False

                if match:
                    results.append(SearchResult(f, score, 'type', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def find_by_pattern(self, pattern: str, use_regex: bool = False,
                         limit: int = 50) -> List[SearchResult]:
        """
        Find files matching a pattern (glob or regex).
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            results = []

            for f in all_files:
                filepath = f.path.lower()

                if use_regex:
                    match = re.search(pattern, filepath, re.IGNORECASE)
                    score = 1.0 if match else 0.0
                else:
                    import fnmatch
                    match = fnmatch.fnmatch(filepath, f"*{pattern}*")
                    score = 1.0 if match else 0.0

                if score > 0:
                    results.append(SearchResult(f, score, 'pattern', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def search_by_tags(self, tags: List[str],
                       match_all: bool = False,
                       limit: int = 50) -> List[SearchResult]:
        """
        Search files by inferred tags derived from filename, directory, and metadata.
        Tags are derived from path components and known patterns.
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            results = []

            for f in all_files:
                file_tags = self._infer_tags(f)
                if match_all:
                    matched = set(tags).issubset(file_tags)
                    score = len(set(tags) & file_tags) / len(tags) if tags else 0
                else:
                    matched = bool(set(tags) & file_tags)
                    score = len(set(tags) & file_tags) / len(tags) if tags else 0

                if matched and score > 0:
                    results.append(SearchResult(f, score, 'tags', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def _infer_tags(self, f: FileRecord) -> set:
        """Infer tags from file metadata and path."""
        tags = set()

        # Extension-based tags
        ext = (f.extension or "").lower()
        if ext:
            tags.add(ext.lstrip('.'))
            tags.add(f.mime_type.split('/')[0] if f.mime_type else "")

        # Directory-based tags
        path_str = f.path.lower()
        for keyword in ['doc', 'image', 'video', 'audio', 'data', 'code', 'src', 'bin', 'tmp', 'backup']:
            if keyword in path_str:
                tags.add(keyword)

        # Size-based tags
        if f.size > 100 * 1024 * 1024:
            tags.add('large')
        if f.size < 10 * 1024:
            tags.add('small')

        # Age-based tags
        age_days = (datetime.now().timestamp() - f.mtime) / 86400
        if age_days > 365:
            tags.add('old')
        elif age_days < 7:
            tags.add('recent')

        return tags

    def search(self, query: str, strategy: str = "all",
               limit: int = 50) -> List[SearchResult]:
        """
        Unified search combining multiple strategies.
        Strategies: 'name', 'content', 'pattern', 'semantic', 'all'
        """
        all_results = []

        if strategy in ('name', 'all'):
            all_results.extend(self.search_by_name(query, limit=limit))

        if strategy in ('content', 'all'):
            content_results = self.search_by_content(query, limit=limit)
            for r in content_results:
                r.score = min(1.0, r.score * 1.1)
            all_results.extend(content_results)

        # Add semantic relevance based on query tokens and file metadata
        if strategy in ('semantic', 'all'):
            semantic = self._semantic_search(query, limit=limit)
            all_results.extend(semantic)

        # Deduplicate by file path, keeping highest score
        best_results = {}
        for r in all_results:
            if r.file.path not in best_results or r.score > best_results[r.file.path].score:
                best_results[r.file.path] = r

        final = list(best_results.values())
        final.sort(key=lambda r: r.score, reverse=True)
        return final[:limit]

    def _semantic_search(self, query: str, limit: int = 50) -> List[SearchResult]:
        """
        Semantic-ish search using token frequency and metadata inference.
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            results = []

            query_tokens = set(re.findall(r'\w+', query.lower()))

            for f in all_files:
                file_text = f"{f.filename} {f.path} {(f.mime_type or '')}".lower()
                file_tokens = set(re.findall(r'\w+', file_text))

                # Jaccard similarity
                intersection = query_tokens & file_tokens
                union = query_tokens | file_tokens
                jaccard = len(intersection) / len(union) if union else 0

                # Exact word bonus
                word_bonus = sum(1 for t in query_tokens if t in file_tokens) / max(len(query_tokens), 1)

                score = 0.6 * jaccard + 0.4 * word_bonus

                if score > 0.1:
                    results.append(SearchResult(f, score, 'semantic', None))

            results.sort(key=lambda r: r.score, reverse=True)
            return results[:limit]
        finally:
            session.close()

    def analyze_type_distribution(self, extension: Optional[str] = None,
                                   mime_category: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyze distribution of a file type across directories.
        Returns counts per directory and overall stats.
        """
        session = self._get_session()
        try:
            all_files = session.query(FileRecord).all()
            dir_counts: Dict[str, int] = defaultdict(int)
            dir_sizes: Dict[str, int] = defaultdict(int)
            total_count = 0
            total_size = 0
            matched_files = []

            for f in all_files:
                match = False
                if extension:
                    ext = (f.extension or "").lower().lstrip(".")
                    if ext == extension.lower().lstrip("."):
                        match = True
                elif mime_category:
                    mime = (f.mime_type or "").lower()
                    if mime_category.lower() in mime:
                        match = True
                else:
                    match = True

                if match:
                    total_count += 1
                    total_size += f.size
                    dir_name = Path(f.directory).name or f.directory
                    dir_counts[dir_name] += 1
                    dir_sizes[dir_name] += f.size
                    matched_files.append(f)

            result = {
                "query": f"ext={extension}" if extension else f"mime={mime_category}",
                "total_count": total_count,
                "total_size": total_size,
                "directories": dict(dir_counts),
                "directory_sizes": dir_sizes,
                "files": matched_files
            }
            return result
        finally:
            session.close()
