# How to Restart Server with API Key

## Current Status
The server is running **without** the API key, so you're seeing mock responses.

## Quick Fix

### Step 1: Stop Current Server
- Go to the terminal where `python main.py` is running
- Press **Ctrl+C** to stop it

### Step 2: Restart with API Key

**Option A: Use the startup script (easiest)**
```bash
cd /Users/erfanmoayed/Desktop/RAG/AD_Static Rag
./start_server_with_key.sh
```

**Option B: Manual restart**
```bash
cd /Users/erfanmoayed/Desktop/RAG/AD_Static Rag
export OPENAI_API_KEY='sk-your-key-here'
source venv/bin/activate
python main.py
```

## Verify It's Working

After restarting, you should see:
- Server starts without "WARNING: OPENAI_API_KEY not set" messages
- When you click a clause, you'll get **real LLM analysis** instead of mock responses
- The alignment analysis will be specific to the clause, not generic mock text

## Troubleshooting

If you still see mock responses:
1. Check the server terminal for any error messages
2. Verify the API key is set: `echo $OPENAI_API_KEY` (should show your key)
3. Make sure you restarted the server after setting the key
4. Check server logs for "OPENAI_API_KEY not set" warnings






