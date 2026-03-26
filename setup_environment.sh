#!/bin/bash
# Setup script for RAG Static project

echo "Setting up Python environment for RAG Static project..."

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "⚠️  Python $PYTHON_VERSION detected. Python 3.10+ is required."
    echo ""
    echo "To fix this, install Python 3.10+ using one of these methods:"
    echo ""
    echo "Option 1: Using Homebrew (recommended)"
    echo "  brew install python@3.11"
    echo "  python3.11 -m venv venv"
    echo "  source venv/bin/activate"
    echo ""
    echo "Option 2: Download from python.org"
    echo "  Visit: https://www.python.org/downloads/"
    echo ""
    exit 1
fi

echo "✓ Python version OK"
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "✓ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. python3 src/data_loader.py"
echo "  2. python3 src/kpi_classifier.py"
echo "  3. python3 src/index_clauses.py"
echo "  4. python3 example_kpi_rag.py"
