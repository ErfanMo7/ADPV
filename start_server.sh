#!/bin/bash
# Script to start the FastAPI server

echo "Starting FastAPI server on port 8002..."
echo "Make sure you're in the Static directory and have activated your virtual environment"
echo ""

# Check if we're in the right directory
if [ ! -f "main.py" ]; then
    echo "Error: main.py not found. Please run this script from the Static directory."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Warning: venv directory not found. Make sure you have a virtual environment set up."
    echo "You can create one with: python3 -m venv venv"
fi

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Start the server
python main.py






