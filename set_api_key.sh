#!/bin/bash
# Helper script to set OpenAI API key

if [ -z "$1" ]; then
    echo "Usage: ./set_api_key.sh sk-your-api-key-here"
    echo ""
    echo "Or set it manually:"
    echo "  export OPENAI_API_KEY='sk-your-api-key-here'"
    exit 1
fi

export OPENAI_API_KEY="$1"
echo "✓ API key set for current session"
echo ""
echo "To make it permanent, add to ~/.zshrc:"
echo "  export OPENAI_API_KEY='$1'"
