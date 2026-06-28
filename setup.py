#!/usr/bin/env python3
"""
FileMind - Installation and setup script.
Run with: python setup.py install
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith('#')]

setup(
    name="filemind",
    version="1.0.0",
    author="Beauttah k.",
    author_email="kiprutobeauttah@users.noreply.github.com",
    description="Intelligent file management agent for duplicate detection, cleanup suggestions, and search",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/kiprutobeauttah/filemind",
    packages=find_packages(include=['filemind', 'filemind.*']),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: System :: Filesystems",
        "Topic :: Utilities",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "filemind=filemind.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "filemind": ["../README.md", "../requirements.txt"],
    },
)
