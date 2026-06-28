#!/usr/bin/env python3
"""
File Mapper Agent - Modern Web GUI

A clean, modern, responsive web interface for file system exploration.
Uses built-in http.server for zero-dependency deployment.
"""

import os
import json
import http.server
import socketserver
import threading
import urllib.parse
from pathlib import Path
from datetime import datetime

# Import the agent
sys_path = str(Path(__file__).parent)
import sys
sys.path.insert(0, sys_path)

from file_mapper_agent import FileMapperAgent


class WebGUIHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler serving the modern web GUI."""
    
    def __init__(self, agent, *args, **kwargs):
        self.agent = agent
        super().__init__(*args, directory=str(Path(__file__).parent), **kwargs)
    
    def do_GET(self):
        """Handle GET requests."""
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == '/' or parsed.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(self._html_page().encode())
        
        elif parsed.path == '/api/search':
            query = urllib.parse.parse_qs(parsed.query).get('q', [''])[0]
            search_type = urllib.parse.parse_qs(parsed.query).get('type', ['name'])[0]
            
            results = self.agent.search(query, search_type) if query else []
            
            response = {
                'success': True,
                'results': [
                    {
                        'path': r.path,
                        'name': r.name,
                        'type': r.type,
                        'size': r.size,
                        'size_formatted': self._format_size(r.size),
                        'modified': r.modified,
                        'modified_date': datetime.fromtimestamp(r.modified).strftime('%Y-%m-%d %H:%M:%S'),
                        'permissions': r.permissions,
                        'extension': r.extension,
                        'mime_type': r.mime_type,
                        'parent': r.parent,
                        'depth': r.depth,
                    }
                    for r in results[:200]
                ],
                'count': len(results),
                'stats': self.agent.stats
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
        
        elif parsed.path == '/api/info':
            file_path = urllib.parse.parse_qs(parsed.query).get('path', [''])[0]
            
            if file_path and file_path in self.agent.index:
                entry = self.agent.index[file_path]
                info = self.agent.get_info(file_path)
                
                content = None
                if entry.type == 'file' and entry.is_readable:
                    content = self.agent.read_file(file_path)
                    if content and len(content) > 50000:
                        content = content[:50000] + '\n\n...(truncated)'
                
                response = {
                    'success': True,
                    'info': info,
                    'content': content,
                }
            else:
                response = {'success': False, 'error': 'File not found'}
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
        
        elif parsed.path == '/api/list':
            dir_path = urllib.parse.parse_qs(parsed.query).get('path', [self.agent.root_path])[0]
            
            entries = self.agent.list_directory(dir_path) if dir_path in self.agent.index else []
            
            response = {
                'success': True,
                'entries': [
                    {
                        'path': e.path,
                        'name': e.name,
                        'type': e.type,
                        'size': e.size,
                        'size_formatted': self._format_size(e.size),
                        'modified': e.modified,
                        'modified_date': datetime.fromtimestamp(e.modified).strftime('%Y-%m-%d %H:%M:%S'),
                        'permissions': e.permissions,
                    }
                    for e in entries
                ],
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
        
        elif parsed.path == '/api/stats':
            response = {
                'success': True,
                'stats': self.agent.stats,
                'root': str(self.agent.root_path),
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
        
        elif parsed.path.endswith('.css'):
            self.send_response(200)
            self.send_header('Content-type', 'text/css')
            self.end_headers()
            # Inline CSS in HTML, no separate CSS file
            self.wfile.write(b'')
        
        else:
            self.send_response(404)
            self.end_headers()
    
    def _format_size(self, size):
        """Format file size."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != 'B' else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    
    def _html_page(self):
        """Generate the modern HTML page."""
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>File Mapper Agent</title>
    <style>
        :root {
            --bg: #0d1117;
            --fg: #c9d1d9;
            --accent: #58a6ff;
            --accent-hover: #79b8ff;
            --card: #161b22;
            --border: #30363d;
            --muted: #8b949e;
            --success: #3fb950;
            --warning: #d29922;
            --danger: #f85149;
            --input-bg: #0d1117;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: var(--bg);
            color: var(--fg);
            min-height: 100vh;
            overflow-x: hidden;
        }
        
        /* Header */
        .header {
            background: var(--bg);
            border-bottom: 1px solid var(--border);
            padding: 20px 40px;
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(12px);
        }
        
        .header h1 {
            font-size: 24px;
            font-weight: 700;
            letter-spacing: -0.5px;
        }
        
        .header p {
            color: var(--muted);
            font-size: 14px;
            margin-top: 4px;
        }
        
        /* Search Bar */
        .search-section {
            padding: 20px 40px;
            background: linear-gradient(180deg, var(--card) 0%, transparent 100%);
        }
        
        .search-box {
            display: flex;
            gap: 12px;
            max-width: 800px;
            margin: 0 auto;
        }
        
        .search-box .icon {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 48px;
            height: 48px;
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 12px;
            color: var(--muted);
            font-size: 18px;
        }
        
        .search-box input {
            flex: 1;
            background: var(--input-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0 16px;
            font-size: 16px;
            color: var(--fg);
            outline: none;
            transition: all 0.2s;
        }
        
        .search-box input:focus {
            border-color: var(--accent);
            box-shadow: 0 0 0 3px rgba(88, 166, 255, 0.1);
        }
        
        .search-box select {
            background: var(--input-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0 16px;
            font-size: 14px;
            color: var(--fg);
            cursor: pointer;
            outline: none;
            min-width: 120px;
        }
        
        .search-box button {
            background: var(--accent);
            color: white;
            border: none;
            border-radius: 12px;
            padding: 0 28px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .search-box button:hover {
            background: var(--accent-hover);
            transform: translateY(-1px);
        }
        
        .search-box button:active {
            transform: translateY(0);
        }
        
        /* Stats */
        .stats-section {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 16px;
            padding: 20px 40px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .stat-card {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px;
            transition: all 0.3s;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            border-color: var(--accent);
        }
        
        .stat-icon {
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 18px;
            margin-bottom: 12px;
        }
        
        .stat-icon.files { background: rgba(59, 187, 89, 0.2); color: var(--success); }
        .stat-icon.dirs { background: rgba(88, 166, 255, 0.2); color: var(--accent); }
        .stat-icon.size { background: rgba(210, 153, 34, 0.2); color: var(--warning); }
        .stat-icon.time { background: rgba(139, 148, 158, 0.2); color: var(--muted); }
        
        .stat-label {
            font-size: 12px;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .stat-value {
            font-size: 28px;
            font-weight: 700;
            margin-top: 4px;
            color: var(--fg);
        }
        
        /* Progress */
        .progress-section {
            padding: 0 40px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .progress-bar {
            height: 4px;
            background: var(--border);
            border-radius: 2px;
            overflow: hidden;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--accent), var(--accent-hover));
            border-radius: 2px;
            transition: width 0.3s;
        }
        
        /* Results */
        .results-section {
            padding: 20px 40px 60px;
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .results-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }
        
        .results-title {
            font-size: 18px;
            font-weight: 600;
        }
        
        .results-count {
            color: var(--muted);
            font-size: 14px;
        }
        
        .results-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
            gap: 12px;
        }
        
        .result-card {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 16px;
            cursor: pointer;
            transition: all 0.2s;
            position: relative;
            overflow: hidden;
        }
        
        .result-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 0;
            background: linear-gradient(180deg, rgba(88, 166, 255, 0.1), transparent);
            transition: height 0.2s;
        }
        
        .result-card:hover::before {
            height: 100%;
        }
        
        .result-card:hover {
            border-color: var(--accent);
            transform: translateY(-2px);
        }
        
        .result-card:focus {
            outline: 2px solid var(--accent);
            outline-offset: 2px;
        }
        
        .result-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 8px;
        }
        
        .result-icon {
            font-size: 20px;
            width: 32px;
            height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .result-name {
            font-weight: 600;
            font-size: 14px;
            color: var(--fg);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        
        .result-path {
            font-size: 11px;
            color: var(--muted);
            margin-bottom: 8px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        
        .result-meta {
            display: flex;
            gap: 12px;
            font-size: 11px;
            color: var(--muted);
        }
        
        .result-actions {
            display: flex;
            gap: 8px;
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid var(--border);
        }
        
        .result-actions button {
            flex: 1;
            padding: 6px 12px;
            font-size: 12px;
            font-weight: 500;
            border: 1px solid var(--border);
            border-radius: 6px;
            background: transparent;
            color: var(--fg);
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .result-actions button:hover {
            background: var(--accent);
            border-color: var(--accent);
            color: white;
        }
        
        .result-actions button.primary {
            background: var(--accent);
            border-color: var(--accent);
            color: white;
        }
        
        .result-actions button.primary:hover {
            background: var(--accent-hover);
            border-color: var(--accent-hover);
        }
        
        /* Modal */
        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.7);
            backdrop-filter: blur(4px);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s;
        }
        
        .modal-overlay.active {
            opacity: 1;
            visibility: visible;
        }
        
        .modal {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 16px;
            width: 90%;
            max-width: 800px;
            max-height: 90vh;
            overflow: hidden;
            transform: scale(0.95);
            transition: transform 0.3s;
        }
        
        .modal-overlay.active .modal {
            transform: scale(1);
        }
        
        .modal-header {
            padding: 20px 24px;
            border-bottom: 1px solid var(--border);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .modal-header h2 {
            font-size: 18px;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .modal-close {
            background: none;
            border: none;
            color: var(--muted);
            font-size: 24px;
            cursor: pointer;
            padding: 4px;
            line-height: 1;
            transition: color 0.2s;
        }
        
        .modal-close:hover {
            color: var(--fg);
        }
        
        .modal-body {
            padding: 24px;
            overflow-y: auto;
        }
        
        .file-info-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
        }
        
        .info-item {
            background: var(--bg);
            border-radius: 8px;
            padding: 12px;
        }
        
        .info-label {
            font-size: 11px;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 4px;
        }
        
        .info-value {
            font-size: 14px;
            color: var(--fg);
            word-break: break-all;
        }
        
        .file-content {
            background: var(--input-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 16px;
            margin-top: 16px;
        }
        
        .file-content pre {
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 13px;
            line-height: 1.6;
            color: var(--fg);
            white-space: pre-wrap;
            word-break: break-all;
            max-height: 400px;
            overflow-y: auto;
        }
        
        .modal-footer {
            padding: 16px 24px;
            border-top: 1px solid var(--border);
            display: flex;
            gap: 12px;
            justify-content: flex-end;
        }
        
        .btn {
            padding: 10px 20px;
            font-size: 14px;
            font-weight: 500;
            border: 1px solid var(--border);
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn-primary {
            background: var(--accent);
            border-color: var(--accent);
            color: white;
        }
        
        .btn-primary:hover {
            background: var(--accent-hover);
            border-color: var(--accent-hover);
        }
        
        .btn-ghost {
            background: transparent;
            color: var(--fg);
        }
        
        .btn-ghost:hover {
            background: var(--border);
        }
        
        /* Empty state */
        .empty-state {
            text-align: center;
            padding: 60px 20px;
            color: var(--muted);
        }
        
        .empty-state-icon {
            font-size: 48px;
            margin-bottom: 16px;
            opacity: 0.5;
        }
        
        .empty-state h3 {
            font-size: 18px;
            margin-bottom: 8px;
            color: var(--fg);
        }
        
        /* Loading */
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 2px solid var(--border);
            border-top-color: var(--accent);
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        /* Responsive */
        @media (max-width: 768px) {
            .header, .search-section, .stats-section, .results-section, .progress-section {
                padding: 16px;
            }
            
            .stats-section {
                grid-template-columns: repeat(2, 1fr);
            }
            
            .search-box {
                flex-direction: column;
            }
            
            .search-box select {
                width: 100%;
            }
            
            .results-grid {
                grid-template-columns: 1fr;
            }
            
            .file-info-grid {
                grid-template-columns: 1fr;
            }
        }
        
        @media (prefers-reduced-motion: reduce) {
            * {
                transition: none !important;
                animation: none !important;
            }
        }
    </style>
</head>
<body>
    <!-- Header -->
    <header class="header">
        <h1>🗂️ File Mapper Agent</h1>
        <p>Intelligent file system explorer & search</p>
    </header>
    
    <!-- Search -->
    <section class="search-section">
        <div class="search-box">
            <div class="icon">🔍</div>
            <input type="text" id="searchInput" placeholder="Search files by name, extension, or pattern..." autocomplete="off">
            <select id="searchType">
                <option value="name">Name (Partial)</option>
                <option value="extension">Extension</option>
                <option value="regex">Regex</option>
            </select>
            <button id="searchBtn">Search</button>
        </div>
    </section>
    
    <!-- Stats -->
    <section class="stats-section" id="statsSection" style="display: none;">
        <div class="stat-card">
            <div class="stat-icon files">📄</div>
            <div class="stat-label">Files</div>
            <div class="stat-value" id="statFiles">0</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon dirs">📁</div>
            <div class="stat-label">Directories</div>
            <div class="stat-value" id="statDirs">0</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon size">📊</div>
            <div class="stat-label">Total Size</div>
            <div class="stat-value" id="statSize">0</div>
        </div>
        <div class="stat-card">
            <div class="stat-icon time">⚡</div>
            <div class="stat-label">Scan Time</div>
            <div class="stat-value" id="statTime">0</div>
        </div>
    </section>
    
    <!-- Progress -->
    <section class="progress-section" id="progressSection" style="display: none;">
        <div class="progress-bar">
            <div class="progress-fill" id="progressFill" style="width: 0%"></div>
        </div>
    </section>
    
    <!-- Results -->
    <section class="results-section">
        <div class="results-header">
            <h2 class="results-title">Results</h2>
            <span class="results-count" id="resultsCount">Ready</span>
        </div>
        <div class="results-grid" id="resultsGrid">
            <div class="empty-state" id="emptyState">
                <div class="empty-state-icon">📂</div>
                <h3>No results yet</h3>
                <p>Enter a search term above to find files</p>
            </div>
        </div>
    </section>
    
    <!-- Modal -->
    <div class="modal-overlay" id="modalOverlay">
        <div class="modal">
            <div class="modal-header">
                <h2 id="modalTitle">File Details</h2>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body" id="modalBody">
                Loading...
            </div>
            <div class="modal-footer">
                <button class="btn btn-ghost" onclick="closeModal()">Close</button>
                <button class="btn btn-primary" id="copyBtn" onclick="copyContent()">📋 Copy Content</button>
            </div>
        </div>
    </div>
    
    <script>
        let currentResults = [];
        let agentRoot = '';
        
        // Initialize
        document.addEventListener('DOMContentLoaded', () => {
            loadStats();
            
            document.getElementById('searchBtn').addEventListener('click', performSearch);
            document.getElementById('searchInput').addEventListener('keydown', (e) => {
                if (e.key === 'Enter') performSearch();
            });
            
            // Auto-focus search
            document.getElementById('searchInput').focus();
        });
        
        function loadStats() {
            fetch('/api/stats')
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        const s = data.stats;
                        document.getElementById('statFiles').textContent = s.total_files.toLocaleString();
                        document.getElementById('statDirs').textContent = s.total_directories.toLocaleString();
                        document.getElementById('statSize').textContent = formatSize(s.total_size);
                        document.getElementById('statTime').textContent = s.scan_time.toFixed(2) + 's';
                        document.getElementById('statsSection').style.display = 'grid';
                        agentRoot = data.root;
                    }
                });
        }
        
        function performSearch() {
            const query = document.getElementById('searchInput').value.trim();
            const type = document.getElementById('searchType').value;
            
            if (!query) {
                showEmpty('Enter a search term');
                return;
            }
            
            showProgress();
            
            fetch(`/api/search?q=${encodeURIComponent(query)}&type=${type}`)
                .then(r => r.json())
                .then(data => {
                    hideProgress();
                    currentResults = data.results;
                    displayResults(currentResults);
                    document.getElementById('resultsCount').textContent = 
                        `${data.count} result${data.count !== 1 ? 's' : ''}`;
                })
                .catch(err => {
                    hideProgress();
                    showEmpty('Search failed');
                    console.error(err);
                });
        }
        
        function displayResults(results) {
            const grid = document.getElementById('resultsGrid');
            const empty = document.getElementById('emptyState');
            
            if (!results || results.length === 0) {
                empty.style.display = 'block';
                grid.innerHTML = '';
                grid.appendChild(empty);
                return;
            }
            
            empty.style.display = 'none';
            grid.innerHTML = '';
            
            results.forEach(entry => {
                const card = createResultCard(entry);
                grid.appendChild(card);
            });
        }
        
        function createResultCard(entry) {
            const div = document.createElement('div');
            div.className = 'result-card';
            div.tabIndex = 0;
            div.innerHTML = `
                <div class="result-header">
                    <div class="result-icon">${getIcon(entry)}</div>
                    <div class="result-name" title="${escapeHtml(entry.name)}">${escapeHtml(entry.name)}</div>
                </div>
                <div class="result-path" title="${entry.path}">${truncatePath(entry.path)}</div>
                <div class="result-meta">
                    <span>${entry.size_formatted}</span>
                    <span>${entry.modified_date}</span>
                    <span>${entry.permissions}</span>
                </div>
                <div class="result-actions">
                    <button class="primary" onclick="openFile('${entry.path}')">📄 Open</button>
                    <button onclick="showInfo('${entry.path}')">ℹ️ Info</button>
                </div>
            `;
            
            div.addEventListener('click', (e) => {
                if (!e.target.closest('button')) openFile(entry.path);
            });
            
            div.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    openFile(entry.path);
                }
            });
            
            return div;
        }
        
        function openFile(path) {
            document.getElementById('modalBody').innerHTML = '<div style="text-align:center;padding:40px;"><div class="loading"></div><p style="margin-top:12px;">Loading...</p></div>';
            document.getElementById('modalTitle').textContent = '📄 ' + path.split('/').pop();
            document.getElementById('modalOverlay').classList.add('active');
            
            fetch(`/api/info?path=${encodeURIComponent(path)}`)
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        const info = data.info;
                        let html = `
                            <div class="file-info-grid">
                                <div class="info-item">
                                    <div class="info-label">Name</div>
                                    <div class="info-value">${escapeHtml(info.name)}</div>
                                </div>
                                <div class="info-item">
                                    <div class="info-label">Type</div>
                                    <div class="info-value">${info.type} (${info.mime_type})</div>
                                </div>
                                <div class="info-item">
                                    <div class="info-label">Size</div>
                                    <div class="info-value">${info.size_formatted} (${info.size} bytes)</div>
                                </div>
                                <div class="info-item">
                                    <div class="info-label">Permissions</div>
                                    <div class="info-value">${info.permissions}</div>
                                </div>
                                <div class="info-item">
                                    <div class="info-label">Created</div>
                                    <div class="info-value">${info.created_date}</div>
                                </div>
                                <div class="info-item">
                                    <div class="info-label">Modified</div>
                                    <div class="info-value">${info.modified_date}</div>
                                </div>
                                <div class="info-item" style="grid-column: span 2;">
                                    <div class="info-label">Parent Directory</div>
                                    <div class="info-value">${escapeHtml(info.parent)}</div>
                                </div>
                            </div>
                        `;
                        
                        if (data.content !== null) {
                            html += `
                                <div class="file-content">
                                    <pre>${escapeHtml(data.content)}</pre>
                                </div>
                            `;
                            document.getElementById('copyBtn').style.display = 'inline-block';
                        } else {
                            html += '<p style="margin-top:12px;color:var(--muted);">Binary file - content not displayed</p>';
                            document.getElementById('copyBtn').style.display = 'none';
                        }
                        
                        document.getElementById('modalBody').innerHTML = html;
                    } else {
                        document.getElementById('modalBody').innerHTML = 
                            '<p style="color:var(--danger);">Error: ' + escapeHtml(data.error) + '</p>';
                    }
                })
                .catch(err => {
                    document.getElementById('modalBody').innerHTML = 
                        '<p style="color:var(--danger);">Failed to load file info</p>';
                    console.error(err);
                });
        }
        
        function showInfo(path) {
            openFile(path);
        }
        
        function closeModal() {
            document.getElementById('modalOverlay').classList.remove('active');
        }
        
        function copyContent() {
            const content = document.querySelector('#modalBody pre');
            if (content) {
                navigator.clipboard.writeText(content.textContent)
                    .then(() => {
                        const btn = document.getElementById('copyBtn');
                        const original = btn.textContent;
                        btn.textContent = '✓ Copied!';
                        setTimeout(() => btn.textContent = original, 2000);
                    });
            }
        }
        
        function showProgress() {
            document.getElementById('progressSection').style.display = 'block';
            document.getElementById('progressFill').style.width = '50%';
        }
        
        function hideProgress() {
            document.getElementById('progressFill').style.width = '100%';
            setTimeout(() => {
                document.getElementById('progressSection').style.display = 'none';
            }, 300);
        }
        
        function showEmpty(message) {
            const grid = document.getElementById('resultsGrid');
            const empty = document.getElementById('emptyState');
            empty.querySelector('p').textContent = message;
            empty.style.display = 'block';
            grid.innerHTML = '';
            grid.appendChild(empty);
        }
        
        function getIcon(entry) {
            if (entry.type === 'directory') return '📁';
            const ext = entry.extension.toLowerCase();
            const icons = {
                '.py': '🐍', '.js': '📜', '.ts': '📜',
                '.md': '📄', '.txt': '📄',
                '.json': '⚙️', '.yaml': '⚙️',
                '.png': '🖼️', '.jpg': '🖼️',
                '.pdf': '📑',
            };
            return icons[ext] || '📄';
        }
        
        function truncatePath(path) {
            if (path.length > 60) {
                return '...' + path.slice(-57);
            }
            return path;
        }
        
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        
        function formatSize(bytes) {
            if (bytes === 0) return '0 B';
            const sizes = ['B', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(1024));
            return parseFloat((bytes / Math.pow(1024, i)).toFixed(1)) + ' ' + sizes[i];
        }
        
        // Close modal on escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') closeModal();
        });
        
        // Close modal on overlay click
        document.getElementById('modalOverlay').addEventListener('click', (e) => {
            if (e.target === document.getElementById('modalOverlay')) closeModal();
        });
    </script>
</body>
</html>
"""
    
    def log_message(self, format, *args):
        pass  # Suppress HTTP logs


def main():
    """Start the web GUI server."""
    root_path = str(Path.home() / "Downloads" / "bulr")
    if not Path(root_path).exists():
        root_path = str(Path.home())
    
    print(f"Initializing File Mapper Agent for: {root_path}")
    agent = FileMapperAgent(
        root_path=root_path,
        max_depth=5,
        cache_file=str(Path(root_path) / ".file_index_cache.json")
    )
    
    print("Scanning file system...")
    stats = agent.scan()
    print(f"Indexed {stats['total_files']} files in {stats['scan_time']:.2f}s")
    
    # Create handler factory
    def handler(*args, **kwargs):
        return WebGUIHandler(agent, *args, **kwargs)
    
    PORT = 8888
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"\n{'='*60}")
        print(f"  File Mapper Agent - Web GUI")
        print(f"{'='*60}")
        print(f"  🌐 Open: http://localhost:{PORT}")
        print(f"  📁 Root: {root_path}")
        print(f"  📄 Files: {stats['total_files']:,}")
        print(f"  ⚡ Press Ctrl+C to stop")
        print(f"{'='*60}\n")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Shutting down...")


if __name__ == "__main__":
    main()
