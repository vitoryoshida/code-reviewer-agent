#!/bin/sh

git config core.hooksPath .githooks
echo "Git hooks configured."

# Check if pip is available and install dependencies
if command -v pip &> /dev/null; then
    echo "Installing Python dependencies..."
    pip install -r requirements.txt
else
    echo "Warning: pip is not available. Please install Python dependencies manually with: pip install -r requirements.txt"
fi
