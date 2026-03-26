# Quick Start: Generate Standards Mappings

## Step 1: Set OpenAI API Key

You need an OpenAI API key to run the batch mapper. Set it in your terminal:

```bash
export OPENAI_API_KEY="sk-your-actual-key-here"
```

If you don't have a key yet, see `GET_API_KEY.md` for instructions.

## Step 2: Activate Virtual Environment

```bash
cd /Users/erfanmoayed/Desktop/RAG/Static
source venv/bin/activate
```

## Step 3: Run Batch Mapper

Start with a small test (5 clauses) to verify everything works:

```bash
PYTHONPATH=/Users/erfanmoayed/Desktop/RAG/Static python3 src/batch_standard_mapper.py --kpi COI --limit 5
```

If that works, run for all clauses:

```bash
PYTHONPATH=/Users/erfanmoayed/Desktop/RAG/Static python3 src/batch_standard_mapper.py --kpi COI
```

This will:
- Process all payment clauses that impact COI
- Call the LLM for each clause (this costs money - see pricing below)
- Save results to `data/contracts/processed/standards_mappings.json`

## Step 4: Sync to Frontend

```bash
python3 scripts/sync_standards_to_web.py
```

This copies the JSON files to `frontend/src/data/` so the React app can use them.

## Step 5: Refresh Browser

The frontend should automatically reload. Navigate to the **Standards Comparison** tab to see the mappings!

## Cost Estimate

- **5 clauses (test)**: ~$0.05-0.25
- **All COI payment clauses**: ~$0.50-2.00 (depends on how many clauses)

The batch mapper uses `gpt-4o-mini` by default, which is cost-efficient.

## Troubleshooting

**"ModuleNotFoundError: No module named 'src'"**
- Make sure you're running from the project root
- Use: `PYTHONPATH=/Users/erfanmoayed/Desktop/RAG/Static python3 src/batch_standard_mapper.py ...`

**"Missing OPENAI_API_KEY"**
- Set the environment variable: `export OPENAI_API_KEY="sk-..."`
- Or pass it as a parameter (check the script for details)

**"No clauses selected for payment mapping"**
- Check that `clauses_with_kpis.json` has clauses with `primary_category == "Payment"` or `"Payment Friction"` in frictions



