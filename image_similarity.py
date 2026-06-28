"""
Image similarity detection using perceptual hashing.
Detects visually similar images even with different formats or minor edits.
"""

import numpy as np
from PIL import Image
from typing import Optional, Tuple
import json

try:
    import imagehash
    HAS_IMAGEHASH = True
except ImportError:
    HAS_IMAGEHASH = False


class ImageSimilarity:
    """Detects similar images using perceptual hashing."""

    @staticmethod
    def compute_hash(image_path: str, hash_size: int = 8) -> Optional[str]:
        """
        Compute perceptual hash (dHash) of an image.
        Returns hash as hex string or None if not an image.
        """
        try:
            img = Image.open(image_path).convert("L")  # grayscale
            img = img.resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)

            # Difference hash: compare adjacent pixels
            pixels = np.array(img)
            diff = pixels[:, 1:] > pixels[:, :-1]
            return sum(2**i for i, v in enumerate(diff.flatten()) if v)
        except Exception:
            return None

    @staticmethod
    def compute_phash(image_path: str, hash_size: int = 8) -> Optional[str]:
        """Compute perceptual hash using pHash (DCT-based)."""
        try:
            img = Image.open(image_path).convert("L")
            img = img.resize((hash_size * 4, hash_size * 4), Image.Resampling.LANCZOS)

            pixels = np.array(img)
            dct = np.fft.dct(np.fft.dct(pixels, axis=0), axis=1)
            dctlowfreq = dct[:hash_size, :hash_size]
            med = np.median(dctlowfreq)
            bits = dctlowfreq > med
            return sum(2**i for i, v in enumerate(bits.flatten()) if v)
        except Exception:
            return None

    @staticmethod
    def hamming_distance(hash1: int, hash2: int, hash_bits: int = 64) -> int:
        """Calculate Hamming distance between two hashes."""
        return bin(hash1 ^ hash2).count('1')

    @staticmethod
    def similarity(hash1: int, hash2: int, hash_bits: int = 64) -> float:
        """
        Calculate similarity score (0-1) between two hashes.
        Lower Hamming distance = higher similarity.
        """
        distance = ImageSimilarity.hamming_distance(hash1, hash2, hash_bits)
        return 1.0 - (distance / hash_bits)

    @staticmethod
    def find_similar_images(file_records: list, threshold: float = 0.9) -> list:
        """
        Given a list of FileRecord objects, find pairs of visually similar images.
        Returns list of (FileRecord, FileRecord, similarity) tuples.
        """
        from collections import defaultdict

        # Filter to image files
        from .scanner import IMAGE_EXTENSIONS
        images = [f for f in file_records if f.extension in IMAGE_EXTENSIONS]

        # Compute hashes
        hashes = {}
        for img in images:
            h = ImageSimilarity.compute_hash(img.path)
            if h is not None:
                hashes[img.path] = h

        # Compare hashes pairwise
        similar_pairs = []
        image_list = list(hashes.items())
        for i in range(len(image_list)):
            for j in range(i + 1, len(image_list)):
                (path1, hash1), (path2, hash2) = image_list[i], image_list[j]
                sim = ImageSimilarity.similarity(hash1, hash2)
                if sim >= threshold:
                    # Find the FileRecord objects
                    f1 = next(f for f in images if f.path == path1)
                    f2 = next(f for f in images if f.path == path2)
                    similar_pairs.append((f1, f2, sim))

        # Sort by similarity descending
        similar_pairs.sort(key=lambda x: x[2], reverse=True)
        return similar_pairs


# Convenience function for quick use
def get_image_similarity(img1_path: str, img2_path: str) -> float:
    """Get similarity score between two images (0-1)."""
    h1 = ImageSimilarity.compute_hash(img1_path)
    h2 = ImageSimilarity.compute_hash(img2_path)
    if h1 is None or h2 is None:
        return 0.0
    return ImageSimilarity.similarity(h1, h2)
