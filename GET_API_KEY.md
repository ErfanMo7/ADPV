# How to Get an OpenAI API Key

## Steps

1. **Go to OpenAI's website:**
   - Visit: https://platform.openai.com/

2. **Sign up or log in:**
   - Create an account if you don't have one
   - Or log in with existing credentials

3. **Navigate to API Keys:**
   - Go to: https://platform.openai.com/api-keys
   - Click "Create new secret key"
   - Give it a name (e.g., "RAG Static Project")
   - Copy the key immediately (you won't see it again!)

4. **Set it in your terminal:**
   ```bash
   export OPENAI_API_KEY="sk-your-key-here"
   ```

## Pricing

**OpenAI API is NOT free**, but they offer:
- **Free credits** for new accounts (usually $5-18 worth)
- **Pay-as-you-go** pricing after that
- **Very affordable** for testing/small projects:
  - GPT-4o-mini: ~$0.15 per 1M input tokens, ~$0.60 per 1M output tokens
  - For this RAG project, a few queries will cost pennies

## Cost Estimate for This Project

- **Clause classification**: ~588 clauses × small prompt = ~$0.10-0.50
- **RAG queries**: Each query ~$0.01-0.05
- **Total for testing**: Likely under $1-2

## Alternative: Use Rule-Based Only

If you want to test WITHOUT API costs, the system has a fallback:
- `clause_classifier.py` automatically falls back to rule-based classification if API key is missing
- You'll see warnings but it will still work
- Just won't have LLM-based semantic classification

## Set the Key

Once you have your key:
```bash
export OPENAI_API_KEY="sk-your-actual-key"
source venv/bin/activate
python example_kpi_rag.py
```
