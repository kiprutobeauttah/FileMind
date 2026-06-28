#!/usr/bin/env python3
"""
File Mapper Agent - Modern GUI Interface

A clean, modern, responsive GUI for file system exploration and search.
Built with tkinter and ttkbootstrap for a professional look.
"""

import os
import sys
import json
import threading
import time
from pathlib import Path
from datetime import datetime

# Check if we have ttkbootstrap, fall back to tkinter
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, scrolledtext
    from tkinter.font import Font
    TTB_AVAILABLE = False
except ImportError:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, scrolledtext
    from tkinter.font import Font
    TTB_AVAILABLE = False

# Import the FileMapperAgent (adjust path if needed)
sys.path.insert(0, str(Path(__file__).parent))
try:
    from file_mapper_agent import FileMapperAgent, FileEntry
except ImportError:
    # If agent not available, create a minimal stub
    FileMapperAgent = None


class ModernTheme:
    """Modern color theme for the GUI."""
    
    def __init__(self, dark_mode=True):
        if dark_mode:
            self.BG = "#0d1117"      # Dark background
            self.FG = "#c9d1d9"      # Light text
            self.ACCENT = "#58a6ff"  # Blue accent
            self.ACCENT_HOVER = "#79b8ff"
            self.CARD_BG = "#161b22"  # Card background
            self.BORDER = "#30363d"   # Border color
            self.SUCCESS = "#3fb950"
            self.WARNING = "#d29922"
            self.DANGER = "#f85149"
            self.MUTE = "#8b949e"     # Muted text
            self.INPUT_BG = "#0d1117"
            self.SELECTED = "#1f6feb"
        else:
            self.BG = "#f6f8fa"      # Light background
            self.FG = "#24292f"      # Dark text
            self.ACCENT = "#0969da"  # Blue accent
            self.ACCENT_HOVER = "#0550ae"
            self.CARD_BG = "#ffffff"  # Card background
            self.BORDER = "#d0d7de"   # Border color
            self.SUCCESS = "#1a7f37"
            self.WARNING = "#9a6700"
            self.DANGER = "#cf222e"
            self.MUTE = "#57606a"     # Muted text
            self.INPUT_BG = "#ffffff"
            self.SELECTED = "#ddf4ff"


class SearchResultCard(tk.Frame):
    """Modern card for displaying search results."""
    
    def __init__(self, parent, entry, theme, on_open, on_info, **kwargs):
        super().__init__(parent, bg=theme.CARD_BG, **kwargs)
        self.entry = entry
        self.theme = theme
        self.on_open = on_open
        self.on_info = on_info
        
        self._create_widgets()
        self._setup_bindings()
    
    def _create_widgets(self):
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        
        # Icon and name row
        top_frame = tk.Frame(self, bg=self.theme.CARD_BG)
        top_frame.pack(fill="x", padx=12, pady=(8, 4))
        
        # File type icon
        icon = self._get_icon()
        icon_label = tk.Label(top_frame, text=icon, font=("Segoe UI Emoji", 16), 
                             bg=self.theme.CARD_BG, fg=self.theme.FG)
        icon_label.pack(side="left")
        
        # Name
        name_font = Font(family="Segoe UI", size=11, weight="bold")
        name_label = tk.Label(top_frame, text=self.entry.name, font=name_font,
                             bg=self.theme.CARD_BG, fg=self.theme.FG,
                             anchor="w")
        name_label.pack(side="left", padx=(8, 0), fill="x", expand=True)
        
        # Path (truncated)
        path_font = Font(family="Segoe UI", size=9)
        display_path = str(self.entry.path)
        if len(display_path) > 80:
            display_path = "..." + display_path[-77:]
        
        path_label = tk.Label(self, text=display_path, font=path_font,
                             bg=self.theme.CARD_BG, fg=self.theme.MUTE,
                             anchor="w")
        path_label.pack(fill="x", padx=12, pady=(0, 4))
        
        # Metadata row
        meta_frame = tk.Frame(self, bg=self.theme.CARD_BG)
        meta_frame.pack(fill="x", padx=12, pady=(0, 8))
        
        size_str = self._format_size(self.entry.size)
        date_str = datetime.fromtimestamp(self.entry.modified).strftime("%Y-%m-%d %H:%M")
        perms = self.entry.permissions
        
        meta_text = f"{size_str}  •  {date_str}  •  {perms}"
        meta_label = tk.Label(meta_frame, text=meta_text, font=path_font,
                             bg=self.theme.CARD_BG, fg=self.theme.MUTE)
        meta_label.pack(side="left")
        
        # Action buttons
        btn_frame = tk.Frame(self, bg=self.theme.CARD_BG)
        btn_frame.pack(fill="x", padx=12, pady=(4, 8))
        
        btn_style = {"font": ("Segoe UI", 9), "bd": 0, "cursor": "hand2",
                     "fg": self.theme.ACCENT, "bg": self.theme.CARD_BG,
                     "activebackground": self.theme.CARD_BG,
                     "activeforeground": self.theme.ACCENT_HOVER,
                     "relief": "flat"}
        
        open_btn = tk.Button(btn_frame, text="📄 Open", command=self.on_open,
                            **btn_style)
        open_btn.pack(side="left", padx=(0, 8))
        
        info_btn = tk.Button(btn_frame, text="ℹ️ Info", command=self.on_info,
                            **btn_style)
        info_btn.pack(side="left")
        
        # Separator
        sep = tk.Frame(self, height=1, bg=self.theme.BORDER)
        sep.pack(fill="x", padx=12, pady=0)
    
    def _get_icon(self):
        if self.entry.type == "directory":
            return "📁"
        ext = self.entry.extension.lower()
        if ext in [".py"]:
            return "🐍"
        elif ext in [".js", ".ts", ".jsx", ".tsx"]:
            return "📜"
        elif ext in [".md", ".txt", ".rst"]:
            return "📄"
        elif ext in [".json", ".yaml", ".yml", ".toml", ".cfg", ".ini"]:
            return "⚙️"
        elif ext in [".png", ".jpg", ".jpeg", ".gif", ".svg"]:
            return "🖼️"
        elif ext in [".mp4", ".avi", ".mov"]:
            return "🎬"
        elif ext in [".mp3", ".wav", ".flac"]:
            return "🎵"
        elif ext in [".zip", ".tar", ".gz", ".7z"]:
            return "📦"
        elif ext in [".pdf"]:
            return "📑"
        else:
            return "📄"
    
    def _format_size(self, size):
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    
    def _setup_bindings(self):
        self.bind("<Enter>", lambda e: self.configure(bg="#1f6feb20" if self.theme.BG == "#0d1117" else "#ddf4ff"))
        self.bind("<Leave>", lambda e: self.configure(bg=self.theme.CARD_BG))
        for child in self.winfo_children():
            child.bind("<Enter>", lambda e: self.configure(bg="#1f6feb20" if self.theme.BG == "#0d1117" else "#ddf4ff"))
            child.bind("<Leave>", lambda e: self.configure(bg=self.theme.CARD_BG))


class FileMapperGUI:
    """Main GUI application for File Mapper Agent."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("File Mapper Agent")
        self.root.geometry("1000x700")
        self.root.minsize(800, 500)
        
        # Theme
        self.theme = ModernTheme(dark_mode=True)
        self._apply_theme()
        
        # Agent
        self.agent = None
        self.is_scanning = False
        self.current_results = []
        
        # State
        self.search_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="name")
        self.status_var = tk.StringVar(value="Ready")
        self.progress_var = tk.DoubleVar(value=0)
        
        # Create UI
        self._create_widgets()
        self._create_layout()
        
        # Load default scan
        self.root.after(100, self._auto_scan)
    
    def _apply_theme(self):
        """Apply modern theme to root window."""
        self.root.configure(bg=self.theme.BG)
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use("clam")
        
        # Custom styles
        style.configure("TFrame", background=self.theme.BG)
        style.configure("TLabel", background=self.theme.BG, foreground=self.theme.FG)
        style.configure("TButton", background=self.theme.CARD_BG, foreground=self.theme.FG,
                       fieldbackground=self.theme.CARD_BG, borderwidth=1,
                       relief="solid", padding=5)
        style.map("TButton", background=[("active", self.theme.ACCENT)],
                 foreground=[("active", "white")])
        style.configure("TEntry", fieldbackground=self.theme.INPUT_BG,
                       foreground=self.theme.FG, padding=5)
        style.configure("TCombobox", fieldbackground=self.theme.INPUT_BG,
                       foreground=self.theme.FG)
        style.configure("TProgressbar", background=self.theme.ACCENT,
                       troughcolor=self.theme.CARD_BG)
        style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"),
                       foreground=self.theme.FG)
        style.configure("Subheader.TLabel", font=("Segoe UI", 10),
                       foreground=self.theme.MUTE)
        style.configure("Card.TFrame", background=self.theme.CARD_BG,
                       relief="solid", borderwidth=1)
    
    def _create_widgets(self):
        """Create all UI widgets."""
        
        # Header frame
        self.header_frame = tk.Frame(self.root, bg=self.theme.BG, height=60)
        self.header_frame.pack_propagate(False)
        
        self.title_label = tk.Label(self.header_frame,
                                   text="🗂️  File Mapper Agent",
                                   font=("Segoe UI", 16, "bold"),
                                   bg=self.theme.BG, fg=self.theme.FG)
        
        self.subtitle_label = tk.Label(self.header_frame,
                                      text="Intelligent file system explorer",
                                      font=("Segoe UI", 9),
                                      bg=self.theme.BG, fg=self.theme.MUTE)
        
        # Search frame (glassmorphism style)
        self.search_frame = tk.Frame(self.root, bg=self.theme.CARD_BG,
                                    relief="solid", bd=1, highlightbackground=self.theme.BORDER)
        
        self.search_icon = tk.Label(self.search_frame, text="🔍",
                                   font=("Segoe UI", 12), bg=self.theme.CARD_BG,
                                   fg=self.theme.MUTE)
        
        self.search_entry = tk.Entry(self.search_frame,
                                    textvariable=self.search_var,
                                    font=("Segoe UI", 11),
                                    bg=self.theme.INPUT_BG,
                                    fg=self.theme.FG,
                                    insertbackground=self.theme.FG,
                                    bd=0,
                                    relief="flat")
        self.search_entry.bind("<Return>", lambda e: self.perform_search())
        self.search_entry.bind("<KeyRelease>", self._on_search_typing)
        
        self.search_btn = tk.Button(self.search_frame,
                                   text="Search",
                                   font=("Segoe UI", 10, "bold"),
                                   bg=self.theme.ACCENT,
                                   fg="white",
                                   activebackground=self.theme.ACCENT_HOVER,
                                   activeforeground="white",
                                   bd=0,
                                   relief="flat",
                                   padx=16,
                                   cursor="hand2",
                                   command=self.perform_search)
        
        self.filter_combo = ttk.Combobox(self.search_frame,
                                        textvariable=self.filter_var,
                                        values=["name", "extension", "regex"],
                                        state="readonly",
                                        width=10,
                                        font=("Segoe UI", 9))
        
        # Stats frame
        self.stats_frame = tk.Frame(self.root, bg=self.theme.CARD_BG,
                                   relief="solid", bd=1,
                                   highlightbackground=self.theme.BORDER)
        
        self.stats_labels = {}
        for i, (key, label) in enumerate([
            ("files", "📄 Files"),
            ("dirs", "📁 Dirs"),
            ("size", "📊 Size"),
            ("time", "⚡ Time")
        ]):
            frame = tk.Frame(self.stats_frame, bg=self.theme.CARD_BG)
            frame.pack(side="left", expand=True, fill="both", padx=10, pady=10)
            
            lbl = tk.Label(frame, text=label, font=("Segoe UI", 8),
                          bg=self.theme.CARD_BG, fg=self.theme.MUTE)
            lbl.pack(anchor="w")
            
            val = tk.Label(frame, text="0", font=("Segoe UI", 14, "bold"),
                          bg=self.theme.CARD_BG, fg=self.theme.FG)
            val.pack(anchor="w")
            self.stats_labels[key] = val
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(self.root,
                                           variable=self.progress_var,
                                           maximum=100,
                                           mode="determinate")
        
        # Results frame (scrollable)
        self.results_canvas = tk.Canvas(self.root, bg=self.theme.BG,
                                       highlightthickness=0)
        self.results_scroll = ttk.Scrollbar(self.root,
                                           orient="vertical",
                                           command=self.results_canvas.yview)
        
        self.results_inner = tk.Frame(self.results_canvas, bg=self.theme.BG)
        self.results_inner.bind("<Configure>",
                               lambda e: self.results_canvas.configure(
                                   scrollregion=self.results_canvas.bbox("all")))
        
        self.results_canvas.create_window((0, 0), window=self.results_inner,
                                         anchor="nw", width=980)
        self.results_canvas.configure(yscrollcommand=self.results_scroll.set)
        
        # Status bar
        self.status_frame = tk.Frame(self.root, bg=self.theme.BORDER,
                                    height=20)
        self.status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(self.status_frame,
                                    textvariable=self.status_var,
                                    font=("Segoe UI", 9),
                                    bg=self.theme.BG,
                                    fg=self.theme.MUTE,
                                    anchor="w")
        
        # Context menu
        self.context_menu = tk.Menu(self.root, tearoff=0, bg=self.theme.CARD_BG,
                                   fg=self.theme.FG, activebackground=self.theme.ACCENT,
                                   activeforeground="white")
        self.context_menu.add_command(label="Open", command=lambda: None)
        self.context_menu.add_command(label="Info", command=lambda: None)
        self.context_menu.add_command(label="Copy Path", command=lambda: None)
    
    def _create_layout(self):
        """Arrange widgets in layout."""
        # Header
        self.header_frame.pack(fill="x", padx=20, pady=(10, 0))
        self.title_label.pack(anchor="w")
        self.subtitle_label.pack(anchor="w", pady=(2, 0))
        
        # Search
        self.search_frame.pack(fill="x", padx=20, pady=15)
        self.search_icon.pack(side="left", padx=(12, 5))
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.filter_combo.pack(side="left", padx=(0, 10))
        self.search_btn.pack(side="left")
        
        # Stats
        self.stats_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        # Progress
        self.progress_bar.pack(fill="x", padx=20, pady=(0, 10))
        
        # Results
        self.results_canvas.pack(side="left", fill="both", expand=True,
                                padx=20, pady=(0, 10))
        self.results_scroll.pack(side="right", fill="y", pady=(0, 10))
        
        # Status
        self.status_frame.pack(fill="x", side="bottom")
        self.status_label.pack(fill="x", padx=10)
    
    def _auto_scan(self):
        """Perform auto-scan on startup."""
        threading.Thread(target=self._init_agent, daemon=True).start()
    
    def _init_agent(self):
        """Initialize the FileMapperAgent."""
        try:
            root_path = str(Path.home() / "Downloads" / "bulr")
            if not Path(root_path).exists():
                root_path = str(Path.home())
            
            self.update_status("Initializing scanner...")
            self.agent = FileMapperAgent(
                root_path=root_path,
                max_depth=5,
                cache_file=str(Path(root_path) / ".file_index_cache.json")
            )
            
            self.update_status("Scanning file system...")
            self.after_threadsafe(self.root, lambda: self.progress_var.set(50))
            
            stats = self.agent.scan()
            
            self.after_threadsafe(self.root, lambda: self.progress_var.set(100))
            self.update_status(f"Ready - {stats['total_files']} files indexed")
            self.update_stats(stats)
            
            # Show initial results
            self.after_threadsafe(self.root, self._show_all_files)
            
        except Exception as e:
            self.update_status(f"Error: {str(e)}")
            self._show_error("Scan failed", str(e))
    
    def _show_all_files(self):
        """Display all files from index."""
        if not self.agent or not self.agent.index:
            return
        
        self.clear_results()
        self.status_var.set(f"Showing all {len(self.agent.index)} files")
        
        # Sort by path and show first 100
        items = sorted(self.agent.index.values(), key=lambda e: e.path)[:100]
        for entry in items:
            self._add_result_card(entry)
    
    def perform_search(self, event=None):
        """Execute search."""
        query = self.search_var.get().strip()
        if not query:
            self._show_all_files()
            return
        
        if not self.agent:
            self.update_status("Agent not initialized")
            return
        
        search_type = self.filter_var.get()
        self.update_status(f"Searching: '{query}' ({search_type})...")
        self.progress_var.set(50)
        
        threading.Thread(
            target=lambda: self._execute_search(query, search_type),
            daemon=True
        ).start()
    
    def _execute_search(self, query, search_type):
        """Execute search in background thread."""
        try:
            results = self.agent.search(query, search_type)
            
            self.after_threadsafe(self.root, lambda: self._display_results(results))
            self.after_threadsafe(self.root, lambda: self.progress_var.set(100))
            self.after_threadsafe(self.root,
                lambda: self.update_status(f"Found {len(results)} result(s)"))
        except Exception as e:
            self.after_threadsafe(self.root,
                lambda: self.update_status(f"Search error: {str(e)}"))
    
    def _display_results(self, results):
        """Display search results."""
        self.clear_results()
        self.current_results = results
        
        if not results:
            # Show empty state
            empty = tk.Label(self.results_inner,
                           text="📭 No files found",
                           font=("Segoe UI", 12),
                           bg=self.theme.BG,
                           fg=self.theme.MUTE)
            empty.pack(pady=40)
            return
        
        for entry in results[:100]:  # Limit to 100 for performance
            self._add_result_card(entry)
    
    def _add_result_card(self, entry):
        """Add a result card to the results area."""
        def on_open(e=entry):
            self._open_file(e)
        
        def on_info(e=entry):
            self._show_info(e)
        
        card = SearchResultCard(self.results_inner, entry, self.theme,
                               on_open, on_info)
        card.pack(fill="x", pady=4, padx=4)
    
    def _on_search_typing(self, event):
        """Handle search-as-you-type."""
        # Debounce: only search after 300ms of no typing
        if hasattr(self, '_search_after'):
            self.root.after_cancel(self._search_after)
        
        if len(self.search_var.get()) >= 2:
            self._search_after = self.root.after(300, self.perform_search)
    
    def _open_file(self, entry):
        """Open and read a file."""
        content = self.agent.read_file(entry.path)
        if content is None:
            self._show_error("Cannot read",
                           f"Cannot read '{entry.name}' (binary file or permission denied)")
            return
        
        # Create view dialog
        dialog = tk.Toplevel(self.root)
        dialog.title(f"📄 {entry.name}")
        dialog.geometry("800x500")
        dialog.configure(bg=self.theme.BG)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Path label
        path_frame = tk.Frame(dialog, bg=self.theme.CARD_BG,
                             height=30, relief="solid", bd=1,
                             highlightbackground=self.theme.BORDER)
        path_frame.pack(fill="x")
        
        path_label = tk.Label(path_frame, text=entry.path,
                             font=("Segoe UI", 9),
                             bg=self.theme.CARD_BG,
                             fg=self.theme.MUTE,
                             anchor="w")
        path_label.pack(fill="x", padx=10)
        
        # Text area
        text_frame = tk.Frame(dialog, bg=self.theme.BG)
        text_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        text = scrolledtext.ScrolledText(text_frame,
                                        wrap="word",
                                        font=("Consolas", 10),
                                        bg=self.theme.INPUT_BG,
                                        fg=self.theme.FG,
                                        insertbackground=self.theme.FG,
                                        relief="flat",
                                        padx=10,
                                        pady=10,
                                        borderwidth=0)
        text.pack(fill="both", expand=True)
        
        # Truncate if too long
        if len(content) > 50000:
            content = content[:50000] + "\n\n...(truncated)"
        
        text.insert("1.0", content)
        text.configure(state="disabled")
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg=self.theme.CARD_BG,
                            height=40, relief="solid", bd=1,
                            highlightbackground=self.theme.BORDER)
        btn_frame.pack(fill="x", side="bottom")
        
        copy_btn = tk.Button(btn_frame,
                            text="📋 Copy to Clipboard",
                            font=("Segoe UI", 9),
                            bg=self.theme.ACCENT,
                            fg="white",
                            activebackground=self.theme.ACCENT_HOVER,
                            activeforeground="white",
                            bd=0,
                            relief="flat",
                            padx=16,
                            cursor="hand2",
                            command=lambda: self._copy_to_clipboard(content, dialog))
        copy_btn.pack(side="right", padx=10, pady=5)
        
        close_btn = tk.Button(btn_frame,
                             text="Close",
                             font=("Segoe UI", 9),
                             bg=self.theme.CARD_BG,
                             fg=self.theme.FG,
                             activebackground=self.theme.CARD_BG,
                             activeforeground=self.theme.FG,
                             bd=0,
                             relief="flat",
                             padx=16,
                             cursor="hand2",
                             command=dialog.destroy)
        close_btn.pack(side="right", padx=(0, 5), pady=5)
    
    def _show_info(self, entry):
        """Show file info dialog."""
        info = self.agent.get_info(entry.path)
        if not info:
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"ℹ️ {entry.name}")
        dialog.geometry("500x450")
        dialog.configure(bg=self.theme.BG)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Header
        header = tk.Frame(dialog, bg=self.theme.CARD_BG,
                         height=80, relief="solid", bd=1,
                         highlightbackground=self.theme.BORDER)
        header.pack(fill="x")
        
        icon = self._get_file_icon(entry) or "📄"
        icon_label = tk.Label(header, text=icon,
                             font=("Segoe UI Emoji", 32),
                             bg=self.theme.CARD_BG,
                             fg=self.theme.FG)
        icon_label.place(x=20, y=15)
        
        name_label = tk.Label(header, text=info['name'],
                             font=("Segoe UI", 14, "bold"),
                             bg=self.theme.CARD_BG,
                             fg=self.theme.FG,
                             anchor="w")
        name_label.place(x=70, y=15, width=380)
        
        type_label = tk.Label(header, text=info['type'].capitalize(),
                             font=("Segoe UI", 9),
                             bg=self.theme.CARD_BG,
                             fg=self.theme.MUTE,
                             anchor="w")
        type_label.place(x=70, y=42, width=380)
        
        # Details
        details_frame = tk.Frame(dialog, bg=self.theme.BG)
        details_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        fields = [
            ("📄 Path", "path"),
            ("📏 Size", "size"),
            ("📅 Created", "created_date"),
            ("🕐 Modified", "modified_date"),
            ("🔐 Permissions", "permissions"),
            ("🎨 MIME Type", "mime_type"),
            ("📂 Parent", "parent"),
        ]
        
        for i, (label, key) in enumerate(fields):
            row = tk.Frame(details_frame, bg=self.theme.BG)
            row.pack(fill="x", pady=3)
            
            lbl = tk.Label(row, text=label,
                          font=("Segoe UI", 9),
                          bg=self.theme.BG,
                          fg=self.theme.MUTE,
                          width=12,
                          anchor="w")
            lbl.pack(side="left")
            
            val = tk.Label(row, text=str(info.get(key, "-")),
                          font=("Segoe UI", 9),
                          bg=self.theme.BG,
                          fg=self.theme.FG,
                          anchor="w",
                          justify="left",
                          wraplength=380)
            val.pack(side="left", fill="x", expand=True)
        
        # Footer
        footer = tk.Frame(dialog, bg=self.theme.CARD_BG,
                         height=30, relief="solid", bd=1,
                         highlightbackground=self.theme.BORDER)
        footer.pack(fill="x", side="bottom")
        
        close_btn = tk.Button(footer,
                             text="Close",
                             font=("Segoe UI", 9),
                             bg=self.theme.ACCENT,
                             fg="white",
                             activebackground=self.theme.ACCENT_HOVER,
                             activeforeground="white",
                             bd=0,
                             relief="flat",
                             padx=20,
                             cursor="hand2",
                             command=dialog.destroy)
        close_btn.pack(pady=5)
    
    def _get_file_icon(self, entry):
        """Get icon for file type."""
        if entry.type == "directory":
            return "📁"
        ext = entry.extension.lower()
        icons = {
            ".py": "🐍", ".js": "📜", ".ts": "📜",
            ".md": "📄", ".txt": "📄",
            ".json": "⚙️", ".yaml": "⚙️",
            ".png": "🖼️", ".jpg": "🖼️",
            ".pdf": "📑",
        }
        return icons.get(ext, "📄")
    
    def _copy_to_clipboard(self, text, dialog):
        """Copy text to clipboard."""
        try:
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
            self.update_status("Copied to clipboard", temp=True)
        except Exception as e:
            self.update_status(f"Copy failed: {e}", temp=True)
    
    def update_status(self, message, temp=False):
        """Update status bar."""
        self.status_var.set(message)
        if temp:
            self.root.after(3000, lambda: self.status_var.set(
                f"Ready - {self.agent.stats.get('total_files', 0)} files indexed" if self.agent else "Ready"))
    
    def update_stats(self, stats):
        """Update statistics display."""
        self.stats_labels["files"].config(text=f"{stats['total_files']:,}")
        self.stats_labels["dirs"].config(text=f"{stats['total_directories']:,}")
        self.stats_labels["size"].config(text=self._format_size(stats['total_size']))
        self.stats_labels["time"].config(text=f"{stats['scan_time']:.2f}s")
    
    def _format_size(self, size):
        """Format file size."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    
    def _show_error(self, title, message):
        """Show error dialog."""
        # Custom styled messagebox using tkinter
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("400x200")
        dialog.configure(bg=self.theme.BG)
        dialog.transient(self.root)
        dialog.grab_set()
        
        icon_label = tk.Label(dialog, text="❌", font=("Segoe UI", 32),
                             bg=self.theme.BG, fg=self.theme.DANGER)
        icon_label.pack(pady=(20, 5))
        
        title_label = tk.Label(dialog, text=title, font=("Segoe UI", 14, "bold"),
                              bg=self.theme.BG, fg=self.theme.DANGER)
        title_label.pack(pady=(0, 10))
        
        msg_label = tk.Label(dialog, text=message, font=("Segoe UI", 10),
                            bg=self.theme.BG, fg=self.theme.FG,
                            wraplength=350, justify="center")
        msg_label.pack(pady=(0, 20), padx=20)
        
        ok_btn = tk.Button(dialog, text="OK",
                          font=("Segoe UI", 10),
                          bg=self.theme.DANGER,
                          fg="white",
                          activebackground="#cf222e",
                          activeforeground="white",
                          bd=0,
                          relief="flat",
                          padx=20,
                          cursor="hand2",
                          command=dialog.destroy)
        ok_btn.pack(pady=5)
    
    def clear_results(self):
        """Clear all result cards."""
        for widget in self.results_inner.winfo_children():
            widget.destroy()
    
    @staticmethod
    def after_threadsafe(widget, func):
        """Safely schedule a function on the main thread."""
        widget.after(0, func)


# Check for ttkbootstrap
try:
    import ttkbootstrap as ttk
    from ttkbootstrap.constants import *
    TTB_AVAILABLE = True
except ImportError:
    TTB_AVAILABLE = False


def main():
    """Main entry point."""
    if TTB_AVAILABLE:
        root = ttk.Window(themename="darkly")
        # Custom styling would go here
    else:
        root = tk.Tk()
    
    # Set window icon (if available)
    try:
        icon_path = Path(__file__).parent / "icon.png"
        if icon_path.exists():
            root.iconphoto(True, tk.PhotoImage(file=str(icon_path)))
    except:
        pass
    
    # Create app
    app = FileMapperGUI(root)
    
    # Handle window close
    def on_closing():
        root.quit()
        root.destroy()
        sys.exit(0)
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Run
    root.mainloop()


if __name__ == "__main__":
    main()
