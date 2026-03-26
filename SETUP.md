# Setup Guide for RAG Static Project

## Current Status

Your system has **Python 3.7.1**, but this project requires **Python 3.10+**.

## Quick Setup

### Step 1: Install Python 3.10+

**Option A: Using Homebrew (if installed)**
```bash
brew install python@3.11
```

**Option B: Download from python.org**
1. Visit: https://www.python.org/downloads/
2. Download Python 3.11 or 3.12 for macOS
3. Run the installer

**Option C: Using pyenv (if installed)**
```bash
pyenv install 3.11.0
pyenv local 3.11.0
```

### Step 2: Create Virtual Environment

```bash
# Use the newer Python version
python3.11 -m venv venv

# Activate it
source venv/bin/activate

# Verify version
python --version  # Should show 3.10+
```

### Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Run Prerequisites

```bash
# 1. Extract clauses from PDFs
python src/data_loader.py

# 2. Classify with KPIs and frictions
python src/kpi_classifier.py

# 3. Index into ChromaDB
python src/index_clauses.py
```

### Step 5: Set OpenAI API Key

```bash
export OPENAI_API_KEY="sk-your-key-here"
```

### Step 6: Run Example

```bash
python example_kpi_rag.py
```

## Troubleshooting

### If Python 3.10+ is not found:
- Check: `which python3.11` or `which python3.12`
- If using Homebrew: `brew list | grep python`
- Install Homebrew first: `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`

### If dependencies fail to install:
- Make sure you're using Python 3.10+
- Try: `pip install --upgrade pip setuptools wheel`
- Then: `pip install -r requirements.txt`

### If ChromaDB indexing fails:
- Make sure `clauses_with_kpis.json` has data (run `kpi_classifier.py` first)
- Check file: `ls -lh data/contracts/processed/clauses_with_kpis.json`

## Current System Info

- **Python Version**: 3.7.1 (too old)
- **Required**: 3.10+
- **Homebrew**: Not installed
- **Prerequisites Status**:
  - ✅ Project structure created
  - ❌ Python 3.10+ needed
  - ❌ Dependencies not installed
  - ❌ Clauses not processed (clauses_with_kpis.json is empty)








