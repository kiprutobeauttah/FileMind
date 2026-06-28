"""
Configuration management for FileMind.
Stores user preferences, scan settings, and ignore patterns.
"""

import json
from pathlib import Path
from typing import Dict, Any, List


class Config:
    """Manages user configuration for FileMind."""

    DEFAULT_CONFIG = {
        "database_path": "~/.filemind/filemind.db",
        "scan": {
            "workers": 4,
            "follow_symlinks": False,
            "ignore_patterns": [
                ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
                ".DS_Store", "Thumbs.db", ".idea", ".vscode", ".cache", "build", "dist"
            ]
        },
        "analysis": {
            "duplicate_threshold": 1.0,  # exact hash match
            "similarity_threshold": 0.85,  # text similarity
            "image_similarity_threshold": 0.9,  # perceptual hash
            "min_age_days": 180,  # cleanup suggestions
            "large_file_threshold_mb": 500,
            "max_comparison_size_mb": 10,  # max file size for similarity
        },
        "display": {
            "table_max_width": 120,
            "show_hidden": False,
            "color_theme": "default"
        }
    }

    def __init__(self, config_path: str = "~/.filemind/config.json"):
        self.config_path = Path(config_path).expanduser()
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self._config = self._load()

    def _load(self) -> Dict[str, Any]:
        """Load configuration from file or create default."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    user_config = json.load(f)
                # Merge with defaults
                return self._merge_config(self.DEFAULT_CONFIG, user_config)
            except Exception:
                return self.DEFAULT_CONFIG.copy()
        else:
            # Create default config file
            self._save(self.DEFAULT_CONFIG)
            return self.DEFAULT_CONFIG.copy()

    def _merge_config(self, base: Dict, update: Dict) -> Dict:
        """Deep merge two config dictionaries."""
        result = base.copy()
        for key, value in update.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    def _save(self, config: Dict[str, Any]):
        """Save configuration to file."""
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=2)

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get config value using dot notation, e.g., 'scan.workers'.
        """
        keys = key_path.split('.')
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any):
        """Set config value using dot notation."""
        keys = key_path.split('.')
        config = self._config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
        self._save(self._config)

    def reset(self):
        """Reset to default configuration."""
        self._config = self.DEFAULT_CONFIG.copy()
        self._save(self._config)

    @property
    def all(self) -> Dict[str, Any]:
        """Get full configuration dictionary."""
        return self._config.copy()

    def get_ignore_patterns(self) -> List[str]:
        """Get list of patterns to ignore during scanning."""
        return self.get("scan.ignore_patterns", [])

    def get_database_path(self) -> str:
        """Get database file path."""
        return self.get("database_path")
