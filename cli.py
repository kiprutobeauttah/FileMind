"""
CLI interface for FileMind using Click and Rich.
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeRemainingColumn
from rich import print as rprint
from rich.text import Text

from .database import FileDatabase
from .scanner import FileScanner
from .analyzer import FileAnalyzer, DuplicateGroup, SimilarFilePair, CleanupSuggestion
from .search import IntelligentSearcher, SearchResult

_ART_PATH = Path(__file__).with_name("ascii.txt")
ART = _ART_PATH.read_text(encoding="utf-8") if _ART_PATH.exists() else ""


class FileMindGroup(click.Group):
    def format_help(self, ctx, formatter):
        click.echo(ART)
        super().format_help(ctx, formatter)

# Initialize console
console = Console()

# Global database instance
_db: Optional[FileDatabase] = None
_scanner: Optional[FileScanner] = None
_analyzer: Optional[FileAnalyzer] = None
_searcher: Optional[IntelligentSearcher] = None


def get_db() -> FileDatabase:
    global _db
    if _db is None:
        _db = FileDatabase()
    return _db


def get_scanner() -> FileScanner:
    global _scanner
    if _scanner is None:
        _scanner = FileScanner(get_db())
    return _scanner


def get_analyzer() -> FileAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = FileAnalyzer(get_db())
    return _analyzer


def get_searcher() -> IntelligentSearcher:
    global _searcher
    if _searcher is None:
        _searcher = IntelligentSearcher(get_db())
    return _searcher


@click.group(cls=FileMindGroup, context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version="1.0.0", prog_name="FileMind")
def cli():
    """
    FileMind - Intelligent File Management

    Automatically detect duplicates, suggest cleanup, and find files.
    """
    pass


@cli.command()
@click.argument("directory", type=click.Path(exists=True, file_okay=False))
@click.option("--workers", "-w", default=4, help="Number of worker threads")
@click.option("--force", "-f", is_flag=True, help="Force rescan even if cached")
def scan(directory: str, workers: int, force: bool):
    """Scan a directory to build file index."""
    db = get_db()
    scanner = FileScanner(db, num_workers=workers)

    if force:
        # Clear existing data for this directory
        console.print("[yellow]Force rescan: clearing cached data...[/yellow]")

    console.print(f"[cyan]Scanning: {directory}[/cyan]")
    start = time.time()

    try:
        processed = scanner.scan_directory(directory)
        elapsed = time.time() - start
        console.print(f"[green]✓ Scanned {processed} files in {elapsed:.1f}s[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option("--min-size", default=1, help="Minimum duplicate group size")
@click.option("--sort-by", type=click.Choice(["wasted", "size", "count"]), default="wasted")
def duplicates(min_size: int, sort_by: str):
    """Show duplicate files (exact matches)."""
    analyzer = get_analyzer()
    groups = analyzer.find_duplicates()

    if not groups:
        console.print("[green]No duplicates found![/green]")
        return

    total_wasted = sum(g.wasted_space for g in groups)
    console.print(Panel(
        f"Found [bold]{len(groups)}[/bold] duplicate groups\n"
        f"Total wasted space: [bold]{_format_size(total_wasted)}[/bold]"
    ))

    if sort_by == "wasted":
        groups.sort(key=lambda g: g.wasted_space, reverse=True)
    elif sort_by == "size":
        groups.sort(key=lambda g: g.total_size, reverse=True)
    else:  # count
        groups.sort(key=lambda g: len(g.files), reverse=True)

    table = Table(title="Duplicate Groups")
    table.add_column("#", justify="right")
    table.add_column("Files", justify="center")
    table.add_column("Total Size", justify="right")
    table.add_column("Wasted", justify="right")
    table.add_column("Hash (first 8)", justify="left")

    for i, group in enumerate(groups[:50], 1):
        table.add_row(
            str(i),
            str(len(group.files)),
            _format_size(group.total_size),
            _format_size(group.wasted_space),
            group.hash_sha256[:8]
        )

    console.print(table)

    if len(groups) > 50:
        console.print(f"[dim]... and {len(groups) - 50} more groups[/dim]")


@cli.command()
@click.option("--threshold", "-t", default=0.85,
              help="Similarity threshold (0-1), higher = stricter")
@click.option("--max-size", default=5, help="Max file size in MB to compare")
def similar(threshold: float, max_size: int):
    """Find files with similar content (fuzzy matching)."""
    analyzer = get_analyzer()

    with console.status("[cyan]Analyzing file contents... This may take a while."):
        pairs = analyzer.find_similar_files(similarity_threshold=threshold, max_file_size_mb=max_size)

    if not pairs:
        console.print("[green]No similar files found![/green]")
        return

    console.print(Panel(f"Found [bold]{len(pairs)}[/bold] similar file pairs"))

    table = Table(title="Similar Files (sorted by similarity)")
    table.add_column("File 1", style="cyan", max_width=40)
    table.add_column("File 2", style="magenta", max_width=40)
    table.add_column("Similarity", justify="right")
    table.add_column("Size Diff", justify="right")

    for pair in pairs[:30]:
        f1_name = Path(pair.file1.path).name[:38]
        f2_name = Path(pair.file2.path).name[:38]
        table.add_row(
            f1_name,
            f2_name,
            f"{pair.similarity:.1%}",
            _format_size(pair.size_diff)
        )

    console.print(table)

    if len(pairs) > 30:
        console.print(f"[dim]... and {len(pairs) - 30} more pairs[/dim]")


@cli.command(name="similar-images")
@click.option("--threshold", "-t", default=0.9,
              help="Similarity threshold (0-1), higher = stricter matching")
@click.option("--limit", "-l", default=20, help="Max pairs to show")
def similar_images(threshold: float, limit: int):
    """Find visually similar images (photos, pictures)."""
    analyzer = get_analyzer()

    with console.status("[cyan]Analyzing images with perceptual hashing..."):
        pairs = analyzer.find_similar_images(threshold=threshold)

    if not pairs:
        console.print("[green]No similar images found![/green]")
        return

    console.print(Panel(
        f"Found [bold]{len(pairs)}[/bold] visually similar image pairs\n"
        f"Threshold: [bold]{threshold:.0%}[/bold] similarity"
    ))

    table = Table(title="Similar Images")
    table.add_column("Image 1", style="cyan", max_width=40)
    table.add_column("Image 2", style="magenta", max_width=40)
    table.add_column("Similarity", justify="right")

    for (f1, f2, sim) in pairs[:limit]:
        name1 = Path(f1.path).name[:38]
        name2 = Path(f2.path).name[:38]
        table.add_row(name1, name2, f"{sim:.1%}")

    console.print(table)

    if len(pairs) > limit:
        console.print(f"[dim]... and {len(pairs) - limit} more pairs[/dim]")


@cli.command()
@click.option("--min-age", default=180, help="Minimum age in days to consider old")
@click.option("--large", default=500, help="Minimum size in MB to consider large")
@click.option("--limit", default=20, help="Number of suggestions to show")
def cleanup(min_age: int, large: int, limit: int):
    """Suggest files to delete to free up space."""
    analyzer = get_analyzer()

    with console.status("[cyan]Analyzing filesystem for cleanup candidates..."):
        suggestions = analyzer.suggest_cleanup(min_age_days=min_age, large_file_threshold_mb=large)

    if not suggestions:
        console.print("[green]No cleanup suggestions found![/green]")
        return

    total_freed = sum(s.space_freed for s in suggestions[:limit])
    console.print(Panel(
        f"Top [bold]{limit}[/bold] suggestions\n"
        f"Potential space freed: [bold]{_format_size(total_freed)}[/bold]"
    ))

    table = Table(title="Cleanup Suggestions (sorted by impact)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Reason", style="yellow", max_width=60)
    table.add_column("Confidence", justify="right")
    table.add_column("Size", justify="right")

    for s in suggestions[:limit]:
        name = Path(s.file.path).name[:48]
        table.add_row(
            name,
            s.reason,
            f"{s.confidence:.0%}",
            _format_size(s.space_freed)
        )

    console.print(table)

    console.print("\n[bold yellow]To delete files, use:[/bold yellow]")
    console.print("  filemind delete <path>  # Delete a specific file")


@cli.command()
@click.argument("query")
@click.option("--strategy", "-s", type=click.Choice(["name", "content", "pattern", "semantic", "all"]),
              default="all", help="Search strategy")
@click.option("--limit", "-l", default=20, help="Max results to show")
def find(query: str, strategy: str, limit: int):
    """Intelligently find files by name, content, or pattern."""
    searcher = get_searcher()

    with console.status(f"[cyan]Searching for '{query}'..."):
        results = searcher.search(query, strategy=strategy, limit=limit)

    if not results:
        console.print(f"[yellow]No files found for: {query}[/yellow]")
        return

    table = Table(title=f"Search Results for '{query}' ({len(results)} found)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Type", justify="center")
    table.add_column("Size", justify="right")
    table.add_column("Score", justify="right")

    for r in results:
        f = r.file
        ext = f.extension[1:].upper() if f.extension else "FILE"
        table.add_row(
            Path(f.path).name[:48],
            ext,
            _format_size(f.size),
            f"{r.score:.0%}"
        )

    console.print(table)


@cli.command(name="find-similar")
@click.argument("reference", type=click.Path(exists=True))
@click.option("--method", "-m", type=click.Choice(["name", "size", "type", "date", "name+size"]), default="name+size",
              help="Similarity method")
@click.option("--limit", "-l", default=20, help="Max results to show")
def find_similar(reference: str, method: str, limit: int):
    """Find files similar to a reference file."""
    searcher = get_searcher()

    from datetime import datetime as _dt
    with console.status(f"[cyan]Finding files similar to '{Path(reference).name}'..."):
        results = searcher.search_by_similarity(reference, method=method, limit=limit)

    if not results:
        console.print(f"[yellow]No similar files found.[/yellow]")
        return

    table = Table(title=f"Files Similar to '{Path(reference).name}' ({len(results)} found)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Type", justify="center")
    table.add_column("Size", justify="right")
    table.add_column("Similarity", justify="right")

    for r in results:
        f = r.file
        ext = f.extension[1:].upper() if f.extension else "FILE"
        table.add_row(
            Path(f.path).name[:48],
            ext,
            _format_size(f.size),
            f"{r.score:.0%}"
        )

    console.print(table)


@cli.command(name="find-by-date")
@click.option("--start", help="Start date (YYYY-MM-DD)")
@click.option("--end", help="End date (YYYY-MM-DD)")
@click.option("--field", type=click.Choice(["modified", "accessed"]), default="modified")
@click.option("--limit", "-l", default=20, help="Max results to show")
def find_by_date(start: Optional[str], end: Optional[str], field: str, limit: int):
    """Search files by modification or access date range."""
    searcher = get_searcher()

    start_dt = datetime.strptime(start, "%Y-%m-%d") if start else None
    end_dt = datetime.strptime(end, "%Y-%m-%d") if end else None

    with console.status(f"[cyan]Searching by {field} date..."):
        results = searcher.search_by_date_range(start_date=start_dt, end_date=end_dt, field=field, limit=limit)

    if not results:
        console.print(f"[yellow]No files found in date range.[/yellow]")
        return

    table = Table(title=f"Files by {field.title()} Date ({len(results)} found)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Date", justify="center")
    table.add_column("Size", justify="right")

    for r in results:
        dt = datetime.fromtimestamp(r.file.mtime if field == "modified" else r.file.atime)
        table.add_row(
            Path(r.file.path).name[:48],
            dt.strftime("%Y-%m-%d"),
            _format_size(r.file.size)
        )

    console.print(table)


@cli.command(name="find-by-size")
@click.option("--min", "min_size", type=float, help="Minimum size in MB")
@click.option("--max", "max_size", type=float, help="Maximum size in MB")
@click.option("--exact", type=float, help="Exact size in MB (±5%)")
@click.option("--limit", "-l", default=20, help="Max results to show")
def find_by_size(min_size: Optional[float], max_size: Optional[float], exact: Optional[float], limit: int):
    """Search files by size criteria."""
    searcher = get_searcher()

    with console.status("[cyan]Searching by size..."):
        results = searcher.search_by_size(min_size_mb=min_size, max_size_mb=max_size, exact_mb=exact, limit=limit)

    if not results:
        console.print(f"[yellow]No files found matching size criteria.[/yellow]")
        return

    table = Table(title=f"Files by Size ({len(results)} found)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Size", justify="right")
    table.add_column("Match", justify="right")

    for r in results:
        table.add_row(
            Path(r.file.path).name[:48],
            _format_size(r.file.size),
            f"{r.score:.0%}"
        )

    console.print(table)


@cli.command(name="find-by-type")
@click.option("--ext", help="File extension (e.g. pdf, jpg)")
@click.option("--mime", help="MIME category (e.g. image, video, text)")
@click.option("--limit", "-l", default=20, help="Max results to show")
def find_by_type(ext: Optional[str], mime: Optional[str], limit: int):
    """Search files by type or extension."""
    searcher = get_searcher()

    with console.status("[cyan]Searching by type..."):
        results = searcher.search_by_type(extension=ext, mime_category=mime, limit=limit)

    if not results:
        console.print(f"[yellow]No files found for type criteria.[/yellow]")
        return

    table = Table(title=f"Files by Type ({len(results)} found)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Type", justify="center")
    table.add_column("Size", justify="right")

    for r in results:
        ext = r.file.extension[1:].upper() if r.file.extension else "FILE"
        table.add_row(
            Path(r.file.path).name[:48],
            ext,
            _format_size(r.file.size)
        )

    console.print(table)


@cli.command(name="find-by-tag")
@click.argument("tags", nargs=-1, required=True)
@click.option("--all", "match_all", is_flag=True, help="Require all tags to match")
@click.option("--limit", "-l", default=20, help="Max results to show")
def find_by_tag(tags: List[str], match_all: bool, limit: int):
    """Search files by inferred tags (ext, size, date, path keyword)."""
    searcher = get_searcher()

    with console.status(f"[cyan]Searching by tags: {', '.join(tags)}..."):
        results = searcher.search_by_tags(list(tags), match_all=match_all, limit=limit)

    if not results:
        console.print(f"[yellow]No files found for tags.[/yellow]")
        return

    table = Table(title=f"Files by Tags '{', '.join(tags)}' ({len(results)} found)")
    table.add_column("File", style="cyan", max_width=50)
    table.add_column("Inferred Tags", style="yellow", max_width=40)
    table.add_column("Score", justify="right")

    for r in results:
        inferred = ", ".join(sorted(searcher._infer_tags(r.file))) or "none"
        table.add_row(
            Path(r.file.path).name[:48],
            inferred[:38],
            f"{r.score:.0%}"
        )

    console.print(table)


@cli.command(name="type-scatter")
@click.option("--ext", help="File extension to analyze (e.g. pdf, mp4, md)")
@click.option("--mime", help="MIME category to analyze (e.g. image, video)")
@click.option("--limit", "-l", default=15, help="Max directories to show")
def type_scatter(ext: Optional[str], mime: Optional[str], limit: int):
    """Analyze how scattered a file type is across directories."""
    searcher = get_searcher()

    with console.status(f"[cyan]Analyzing distribution of {ext or mime or 'all files'}..."):
        dist = searcher.analyze_type_distribution(extension=ext, mime_category=mime)

    if dist["total_count"] == 0:
        console.print(f"[yellow]No files found for {ext or mime}.[/yellow]")
        return

    panel = f"""
[bold]Type:[/bold] {ext or mime or 'All'}
[bold]Total Files:[/bold] {dist['total_count']}
[bold]Total Size:[/bold] {_format_size(dist['total_size'])}
[bold]Directories:[/bold] {len(dist['directories'])}
"""
    console.print(Panel(panel, title="Distribution Overview"))

    if not dist["directories"]:
        return

    sorted_dirs = sorted(dist["directories"].items(), key=lambda x: x[1], reverse=True)
    table = Table(title=f"Directory Distribution (top {min(limit, len(sorted_dirs))})")
    table.add_column("Directory", style="cyan", max_width=40)
    table.add_column("Files", justify="right")
    table.add_column("Size", justify="right")
    table.add_column("Share", justify="right")

    total = dist["total_count"]
    for dir_name, count in sorted_dirs[:limit]:
        share = f"{count / total * 100:.1f}%" if total else "0%"
        table.add_row(
            dir_name[:38],
            str(count),
            _format_size(dist["directory_sizes"][dir_name]),
            share
        )

    console.print(table)

    if len(dist["directories"]) > limit:
        console.print(f"[dim]... and {len(dist['directories']) - limit} more directories[/dim]")

    scatter_score = len(dist["directories"]) / dist["total_count"] if dist["total_count"] else 0
    console.print(f"\n[bold]Scatter Score:[/bold] {scatter_score:.2f}")
    console.print("[dim]Higher means files are spread across more directories.[/dim]")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
def info(path: str):
    """Show detailed information about a file."""
    db = get_db()
    session = db.get_session()
    try:
        record = session.query(FileRecord).filter_by(path=path).first()
        if not record:
            console.print(f"[red]File not found in database: {path}[/red]")
            console.print("[yellow]Run 'filemind scan' first to build index.[/yellow]")
            return

        panel_content = f"""
[bold]Path:[/bold] {record.path}
[bold]Size:[/bold] {_format_size(record.size)}
[bold]Type:[/bold] {record.mime_type or 'Unknown'}
[bold]Modified:[/bold] {datetime.fromtimestamp(record.mtime).strftime('%Y-%m-%d %H:%M:%S')}
[bold]Accessed:[/bold] {datetime.fromtimestamp(record.atime).strftime('%Y-%m-%d %H:%M:%S')}
[bold]MD5:[/bold] {record.hash_md5[:16] if record.hash_md5 else 'N/A'}...
[bold]SHA256:[/bold] {record.hash_sha256[:16] if record.hash_sha256 else 'N/A'}...
"""
        console.print(Panel(panel_content, title="File Information"))
    finally:
        session.close()


@cli.command()
@click.argument("directory", type=click.Path(exists=True, file_okay=False))
def stats(directory: str):
    """Show filesystem statistics."""
    analyzer = get_analyzer()

    session = get_db().get_session()
    try:
        total_files = session.query(FileRecord).count()
        total_size = sum(f.size for f in session.query(FileRecord).all())
    finally:
        session.close()

    by_type = analyzer.get_file_type_breakdown()

    panel = Panel.fit(
        f"[bold]Total Files:[/bold] {total_files:,}\n"
        f"[bold]Total Size:[/bold] {_format_size(total_size)}\n\n"
        f"[bold]By Type:[/bold]\n" +
        "\n".join(f"  {k.title()}: {v}" for k, v in by_type.items()),
        title="Filesystem Statistics"
    )
    console.print(panel)


@cli.command()
@click.argument("filepath", type=click.Path(exists=True))
def delete(filepath: str):
    """Delete a file (after confirmation)."""
    path = Path(filepath)

    # Show file info
    if path.is_file():
        size = path.stat().st_size
        console.print(f"[yellow]Delete: {filepath}[/yellow]")
        console.print(f"Size: {_format_size(size)}")

        if click.confirm("Proceed with deletion?"):
            try:
                path.unlink()
                console.print("[green]✓ File deleted[/green]")
                # Also remove from database
                db = get_db()
                db.delete_record(filepath)
            except Exception as e:
                console.print(f"[red]Error deleting file: {e}[/red]")
        else:
            console.print("[dim]Cancelled[/dim]")
    else:
        console.print(f"[red]Not a file: {filepath}[/red]")


# Helper function
def _format_size(size_bytes: int) -> str:
    """Format bytes as human-readable string."""
    if size_bytes == 0:
        return "0 B"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


if __name__ == "__main__":
    cli()


main = cli
