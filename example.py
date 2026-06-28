#!/usr/bin/env python3
"""
Example: Using FileMind AI as a Python library.
"""

from filemind.database import FileDatabase
from filemind.scanner import FileScanner
from filemind.analyzer import FileAnalyzer
from filemind.search import IntelligentSearcher

def example_workflow(directory: str):
    """Complete workflow: scan, analyze, search."""
    print(f"=== FileMind AI Example ===\n")

    # Initialize components
    db = FileDatabase()
    scanner = FileScanner(db, num_workers=4)
    analyzer = FileAnalyzer(db)
    searcher = IntelligentSearcher(db)

    # Step 1: Scan directory
    print(f"Scanning: {directory}")
    scanner.scan_directory(directory)
    print("✓ Scan complete\n")

    # Step 2: Find duplicates
    print("Checking for duplicates...")
    duplicates = analyzer.find_duplicates()
    if duplicates:
        print(f"  Found {len(duplicates)} duplicate groups")
        for group in duplicates[:3]:  # top 3
            print(f"    - {len(group.files)} identical files, {len(group.files)} copies wasted")
    else:
        print("  No duplicates found")
    print()

    # Step 3: Cleanup suggestions
    print("Generating cleanup suggestions...")
    suggestions = analyzer.suggest_cleanup(min_age_days=180, large_file_threshold_mb=500)
    if suggestions:
        print(f"  Top suggestion: {suggestions[0].file.path}")
        print(f"    Reason: {suggestions[0].reason}")
        print(f"    Space saved: {suggestions[0].space_freed / 1_048_576:.1f} MB")
    print()

    # Step 4: Intelligent search
    print("Searching for 'report'...")
    results = searcher.search("report", strategy="all", limit=5)
    print(f"  Found {len(results)} matches:")
    for r in results[:5]:
        print(f"    - {r.file.path} (score: {r.score:.0%})")
    print()

    print("Done!")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        example_workflow(sys.argv[1])
    else:
        print("Usage: python example.py <directory>")
