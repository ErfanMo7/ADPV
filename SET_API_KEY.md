# Setting OpenAI API Key for Standards Alignment

The `/api/alignClause` endpoint requires an OpenAI API key to perform LLM-based alignment analysis.

## Quick Setup

### Option 1: Set in Current Terminal Session

```bash
export OPENAI_API_KEY="sk-your-actual-key-here"
```

Then restart your backend server:
```bash
# Stop the current server (Ctrl+C), then:
cd /Users/erfanmoayed/Desktop/RAG/Static
source venv/bin/activate
python main.py
```

### Option 2: Add to Your Shell Profile (Permanent)

Add this line to your `~/.zshrc` (or `~/.bashrc` if using bash):

```bash
export OPENAI_API_KEY="sk-your-actual-key-here"
```

Then reload:
```bash
source ~/.zshrc
```

### Option 3: Create a .env File (Recommended for Development)

Create a `.env` file in the project root:

```bash
cd /Users/erfanmoayed/Desktop/RAG/Static
echo 'OPENAI_API_KEY=sk-your-actual-key-here' > .env
```

Then modify `main.py` to load it (or use python-dotenv):
```bash
pip install python-dotenv
```

And add to `main.py`:
```python
from dotenv import load_dotenv
load_dotenv()
```

## Getting Your API Key

1. Visit: https://platform.openai.com/api-keys
2. Click "Create new secret key"
3. Copy the key (starts with `sk-proj-...`)

## Verify It's Set

```bash
echo $OPENAI_API_KEY
```

Should show your key (or be empty if not set).

## Cost

- **GPT-4o-mini**: ~$0.15 per 1M input tokens, ~$0.60 per 1M output tokens
- **Per alignment analysis**: ~$0.01-0.05 per clause
- **Very affordable** for testing

## After Setting

1. **Restart the backend server** (the environment variable needs to be loaded)
2. **Test the endpoint** - the error should be gone!






