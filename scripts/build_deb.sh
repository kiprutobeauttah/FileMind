#!/bin/bash
set -e

echo "Building FileMind .deb package..."

# Ensure build dependencies
pip install stdeb

# Clean previous builds
rm -rf build dist deb_dist

# Build .deb
python3 setup.py bdist_deb

echo ""
echo "✅ .deb package built successfully!"
echo "   Location: deb_dist/filemind_1.0.0-1_all.deb"
echo ""
echo "To install:"
echo "  sudo dpkg -i deb_dist/filemind_1.0.0-1_all.deb"
