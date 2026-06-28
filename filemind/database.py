"""
Database module for caching file metadata and scan results.
Uses SQLAlchemy for ORM and SQLite for storage.
"""

import os
import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

Base = declarative_base()


class FileRecord(Base):
    """SQLAlchemy model for a file record."""
    __tablename__ = "files"

    id = Column(Integer, primary_key=True)
    path = Column(String, unique=True, index=True, nullable=False)
    filename = Column(String, index=True, nullable=False)
    directory = Column(String, index=True, nullable=False)
    size = Column(Integer, index=True, nullable=False)
    mtime = Column(Float, nullable=False)  # modification timestamp
    atime = Column(Float, nullable=False)  # access timestamp
    ctime = Column(Float, nullable=False)  # creation timestamp
    mime_type = Column(String, index=True)
    extension = Column(String, index=True)
    hash_md5 = Column(String(32), index=True)
    hash_sha256 = Column(String(64), index=True)
    is_symlink = Column(Boolean, default=False)
    scanned_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "path": self.path,
            "filename": self.filename,
            "directory": self.directory,
            "size": self.size,
            "mtime": self.mtime,
            "atime": self.atime,
            "ctime": self.ctime,
            "mime_type": self.mime_type,
            "extension": self.extension,
            "hash_md5": self.hash_md5,
            "hash_sha256": self.hash_sha256,
            "is_symlink": self.is_symlink,
            "scanned_at": self.scanned_at.isoformat() if self.scanned_at else None,
        }


class FileDatabase:
    """Manages SQLite database for file metadata caching."""

    def __init__(self, db_path: str = "~/.filemind/filemind.db"):
        self.db_path = Path(db_path).expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        engine_url = f"sqlite:///{self.db_path}"
        self.engine = create_engine(engine_url, echo=False, future=True)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def get_session(self) -> Session:
        return self.Session()

    def upsert_file(self, file_data: Dict[str, Any]) -> Optional[FileRecord]:
        """Insert or update a file record. Returns the record or None."""
        session = self.get_session()
        try:
            existing = session.query(FileRecord).filter_by(path=file_data["path"]).first()
            if existing:
                for key, value in file_data.items():
                    setattr(existing, key, value)
                record = existing
            else:
                record = FileRecord(**file_data)
                session.add(record)
            session.commit()
            return record
        except Exception as e:
            session.rollback()
            return None
        finally:
            session.close()

    def get_files_by_hash(self, hash_value: str, hash_type: str = "md5") -> list[FileRecord]:
        """Find all files with a specific hash."""
        session = self.get_session()
        column = getattr(FileRecord, f"hash_{hash_type}")
        results = session.query(FileRecord).filter(column == hash_value).all()
        session.close()
        return results

    def find_duplicates(self) -> Dict[str, list[FileRecord]]:
        """Group files by SHA256 hash to find duplicates."""
        session = self.get_session()
        duplicates = {}
        all_files = session.query(FileRecord).all()

        for file in all_files:
            if file.hash_sha256:
                if file.hash_sha256 not in duplicates:
                    duplicates[file.hash_sha256] = []
                duplicates[file.hash_sha256].append(file)

        # Filter to only groups with >1 file
        return {k: v for k, v in duplicates.items() if len(v) > 1}

    def get_large_files(self, min_size_mb: int = 100) -> list[FileRecord]:
        """Get files larger than specified size in MB."""
        session = self.get_session()
        min_bytes = min_size_mb * 1024 * 1024
        results = session.query(FileRecord).filter(FileRecord.size >= min_bytes).all()
        session.close()
        return results

    def get_old_files(self, days_threshold: int = 365) -> list[FileRecord]:
        """Get files not accessed in many days."""
        session = self.get_session()
        cutoff = datetime.utcnow().timestamp() - (days_threshold * 86400)
        results = session.query(FileRecord).filter(FileRecord.atime < cutoff).all()
        session.close()
        return results

    def delete_record(self, file_path: str) -> bool:
        """Remove a file record from database."""
        session = self.get_session()
        try:
            record = session.query(FileRecord).filter_by(path=file_path).first()
            if record:
                session.delete(record)
                session.commit()
                return True
            return False
        except Exception:
            session.rollback()
            return False
        finally:
            session.close()
