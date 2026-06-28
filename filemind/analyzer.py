"""
Analysis module for finding duplicates, similar files, and cleanup suggestions.
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from collections import defaultdict
from difflib import SequenceMatcher

from .database import FileDatabase, FileRecord
from .scanner import TEXT_EXTENSIONS, IMAGE_EXTENSIONS, VIDEO_EXTENSIONS, AUDIO_EXTENSIONS


@dataclass
class DuplicateGroup:
    """Represents a group of duplicate files."""
    hash_sha256: str
    files: List[FileRecord]
    total_size: int
    wasted_space: int  # (n-1) * file_size

    def __post_init__(self):
        if self.files:
            self.total_size = sum(f.size for f in self.files)
            self.wasted_space = self.total_size - self.files[0].size


@dataclass
class SimilarFilePair:
    """Represents two files with similar content."""
    file1: FileRecord
    file2: FileRecord
    similarity: float
    size_diff: int

    def __lt__(self, other):
        return self.similarity > other.similarity  # Higher similarity first


@dataclass
class CleanupSuggestion:
    """Suggests files to delete to free space."""
    file: FileRecord
    reason: str
    confidence: float  # 0-1
    space_freed: int

    def __lt__(self, other):
        return (self.space_freed * self.confidence) > (other.space_freed * other.confidence)


class FileAnalyzer:
    """Analyzes file metadata to provide intelligent management suggestions."""

    def __init__(self, db: FileDatabase):
        self.db = db

    def find_duplicates(self) -> List[DuplicateGroup]:
        """Find all duplicate file groups."""
        duplicates_dict = self.db.find_duplicates()
        groups = []
        for hash_val, files in duplicates_dict.items():
            if len(files) > 1:
                group = DuplicateGroup(
                    hash_sha256=hash_val,
                    files=files,
                    total_size=0,
                    wasted_space=0
                )
                groups.append(group)
        # Sort by wasted space (highest first)
        groups.sort(key=lambda g: g.wasted_space, reverse=True)
        return groups

    def find_similar_files(self, similarity_threshold: float = 0.8,
                          max_file_size_mb: int = 10) -> List[SimilarFilePair]:
        """
        Find pairs of text files with similar content.
        Only compares files within same extension group for efficiency.
        """
        session = self.db.get_session()
        try:
            # Get text-like files within size limit
            max_bytes = max_file_size_mb * 1024 * 1024
            text_files = session.query(FileRecord).filter(
                FileRecord.extension.in_(list(TEXT_EXTENSIONS)) | FileRecord.mime_type.like('text/%')
            ).filter(FileRecord.size <= max_bytes).all()

            # Group by extension for faster comparison
            by_ext = defaultdict(list)
            for f in text_files:
                by_ext[f.extension].append(f)

            similar_pairs = []
            for ext, files in by_ext.items():
                if len(files) < 2:
                    continue
                self._compare_files_in_group(files, similarity_threshold, similar_pairs)

            similar_pairs.sort()
            return similar_pairs
        finally:
            session.close()

    def _compare_files_in_group(self, files: List[FileRecord],
                               threshold: float,
                               results: List[SimilarFilePair]):
        """Compare files pairwise within a group, add similar pairs to results."""
        for i in range(len(files)):
            for j in range(i + 1, len(files)):
                f1, f2 = files[i], files[j]
                try:
                    sim = self._compute_content_similarity(f1.path, f2.path)
                    if sim >= threshold:
                        size_diff = abs(f1.size - f2.size)
                        results.append(SimilarFilePair(f1, f2, sim, size_diff))
                except Exception:
                    continue

    def _compute_content_similarity(self, path1: str, path2: str) -> float:
        """Compute fuzzy similarity between two text files."""
        try:
            with open(path1, 'r', encoding='utf-8', errors='ignore') as f1, \
                 open(path2, 'r', encoding='utf-8', errors='ignore') as f2:
                content1 = f1.read()
                content2 = f2.read()

            if not content1 or not content2:
                return 0.0

            return SequenceMatcher(None, content1, content2).ratio()
        except Exception:
            return 0.0

    def suggest_cleanup(self, min_age_days: int = 180,
                       large_file_threshold_mb: int = 500,
                       low_confidence_threshold: float = 0.3) -> List[CleanupSuggestion]:
        """
        Generate smart cleanup suggestions combining multiple heuristics.
        """
        suggestions = []
        session = self.db.get_session()
        try:
            all_files = session.query(FileRecord).all()
            cutoff_time = __import__('time').time() - (min_age_days * 86400)
            large_bytes = large_file_threshold_mb * 1024 * 1024

            for f in all_files:
                reasons = []
                confidence = 0.0

                # Old and unused
                if f.atime < cutoff_time:
                    days_unused = (__import__('time').time() - f.atime) / 86400
                    reasons.append(f"Not accessed for {int(days_unused)} days")
                    confidence += 0.4

                # Large files
                if f.size > large_bytes:
                    size_mb = f.size / (1024*1024)
                    reasons.append(f"Large file ({size_mb:.1f} MB)")
                    confidence += 0.4

                # Duplicate detection (would be caught separately)
                # This is just for orphaned files that could be removed

                # Low confidence if only one reason
                if len(reasons) == 1:
                    confidence *= 0.7

                if confidence >= low_confidence_threshold:
                    suggestions.append(CleanupSuggestion(
                        file=f,
                        reason="; ".join(reasons),
                        confidence=min(confidence, 1.0),
                        space_freed=f.size
                    ))

            suggestions.sort()
            return suggestions
        finally:
            session.close()

    def get_file_type_breakdown(self) -> Dict[str, int]:
        """Get breakdown of files by type/extension."""
        session = self.db.get_session()
        try:
            all_files = session.query(FileRecord).all()
            by_type = defaultdict(int)
            for f in all_files:
                if f.extension in IMAGE_EXTENSIONS:
                    by_type['images'] += 1
                elif f.extension in VIDEO_EXTENSIONS:
                    by_type['videos'] += 1
                elif f.extension in AUDIO_EXTENSIONS:
                    by_type['audio'] += 1
                elif f.extension in TEXT_EXTENSIONS or f.mime_type and f.mime_type.startswith('text/'):
                    by_type['text'] += 1
                else:
                    by_type['other'] += 1
            return dict(by_type)
        finally:
            session.close()

    def get_largest_files(self, limit: int = 20) -> List[FileRecord]:
        """Get top N largest files."""
        session = self.db.get_session()
        try:
            return session.query(FileRecord).order_by(FileRecord.size.desc()).limit(limit).all()
        finally:
            session.close()

    def get_oldest_accessed(self, limit: int = 20) -> List[FileRecord]:
        """Get top N least recently accessed files."""
        session = self.db.get_session()
        try:
            return session.query(FileRecord).order_by(FileRecord.atime.asc()).limit(limit).all()
        finally:
            session.close()

    def find_similar_images(self, threshold: float = 0.9) -> list:
        """
        Find visually similar images using perceptual hashing.
        Returns list of (FileRecord, FileRecord, similarity) tuples.
        """
        session = self.db.get_session()
        try:
            image_files = session.query(FileRecord).filter(
                FileRecord.extension.in_(list(IMAGE_EXTENSIONS))
            ).all()
            from .image_similarity import ImageSimilarity
            return ImageSimilarity.find_similar_images(image_files, threshold)
        finally:
            session.close()
