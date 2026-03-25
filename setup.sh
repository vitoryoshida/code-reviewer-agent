#!/bin/sh

git config core.hooksPath .githooks
echo "Git hooks configured."

# Check if pip3 is available and install dependencies
if command -v pip3 > /dev/null 2>&1; then
    echo "Installing Python dependencies..."
    pip3 install -r requirements.txt
else
    echo "Warning: pip3 is not available. Please install Python dependencies manually with: pip3 install -r requirements.txt"
fi
