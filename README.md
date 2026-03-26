# Static RAG Backend for Construction Contracts

A modular Retrieval-Augmented Generation (RAG) system designed for processing construction contracts. Built to be easily upgradable to Dynamic RAG with autorater support.

## Architecture

The system is organized into modular components:

- **Retrievers** (`src/retrievers.py`): Vector store abstraction for document retrieval
- **LLM Client** (`src/llm_client.py`): Wrapper for LLM API calls
- **Prompts** (`src/prompts.py`): Prompt building utilities for different tasks
- **Pipelines** (`src/pipelines.py`): Complete RAG workflows (retrieve → prompt → generate → post-process)
- **Orchestrator** (`src/orchestrator.py`): Routes tasks to appropriate pipelines
- **Utils** (`src/utils.py`): Helper functions for query building and post-processing

## Supported Tasks

1. **extract**: Extract structured information from raw clause text
2. **map_standard**: Map extracted clause to industry standard clauses
3. **generate_sc**: Generate smart contract code from contract parameters (SC-RAG v1)

## Quick Start

### Setup

1. **Install dependencies:**
   ```bash
   pip install pdfplumber chromadb sentence-transformers numpy
   ```

2. **Extract clauses from PDFs:**
   ```bash
   python3 src/data_loader.py
   ```

3. **Index clauses into ChromaDB:**
   ```bash
   python3 src/index_clauses.py
   ```

4. **Classify clauses with KPIs and frictions (using structure + LLM):**
   ```bash
   python3 src/kpi_classifier.py
   ```

5. **Export sample for human review (optional):**
   ```bash
   python3 src/export_kpi_sample.py
   ```

6. **Test KPI-aware RAG:**
   ```bash
   python3 example_kpi_rag.py
   ```

### Basic Usage

**Option 1: In-memory (for testing)**
```python
from src.orchestrator import create_example_orchestrator

orchestrator = create_example_orchestrator(
    schemas_dir="schemas",
    model_name="gpt-4",
    api_key="your-api-key-here"
)
```

**Option 2: ChromaDB (with real UF contract data)**
```python
from src.orchestrator import create_chroma_orchestrator

orchestrator = create_chroma_orchestrator(
    schemas_dir="schemas",
    model_name="gpt-4",
    api_key="your-api-key-here"
)

# Extract clause
result = orchestrator.run_task(
    "extract",
    "escalation",
    {
        "raw_text": "The contract price shall be adjusted quarterly based on CPI..."
    }
)
print(result)

# Map to standard
result = orchestrator.run_task(
    "map_standard",
    "escalation",
    {
        "extracted_clause": {
            "clause_type": "escalation",
            "adjustment_frequency": "quarterly",
            "index": "CPI"
        }
    }
)

# Generate smart contract
result = orchestrator.run_task(
    "generate_sc",
    "escalation",
    {
        "sc_params": {
            "extracted_data": {...},
            "mapped_standard_id": "standard_escalation_1"
        }
    }
)
```

## Project Structure

```
.
├── src/
│   ├── __init__.py
│   ├── retrievers.py      # Vector store and retriever abstractions (InMemory, ChromaDB)
│   ├── llm_client.py      # LLM client wrapper
│   ├── prompts.py         # Prompt building functions
│   ├── pipelines.py       # Pipeline class
│   ├── orchestrator.py    # Orchestrator and factory functions
│   ├── utils.py           # Utility functions
│   ├── data_loader.py     # PDF extraction and clause chunking (with section paths)
│   ├── index_clauses.py   # Embedding and ChromaDB indexing
│   ├── clause_classifier.py  # LLM-based clause type classification
│   ├── kpi_classifier.py  # KPI and friction classification (enhanced with structure + LLM)
│   └── export_kpi_sample.py  # Export sample for human review
├── schemas/
│   ├── extraction_*.json  # Extraction schemas per clause type
│   └── sc_params_*.json   # Smart contract parameter schemas
├── data/
│   ├── kpi_definitions.json  # KPI definitions and friction mappings
│   └── contracts/
│       ├── raw/            # Source PDF files
│       └── processed/      # Processed clause JSONs
└── README.md              # This file
```

## Design Principles

1. **Modularity**: Each component is independent and swappable
2. **Extensibility**: Clear extension points for:
   - Additional vector stores (ChromaDB, Pinecone, etc.)
   - Different LLM providers
   - Multiple pipelines per task (for dynamic RAG)
   - Autorater integration
3. **Simplicity**: No over-engineering; straightforward implementations with clear TODOs

## Future Upgrades

### Dynamic RAG with Autorater

The orchestrator is designed to easily integrate an autorater:

```python
# Current (static): Always uses first pipeline
selected_pipeline = available_pipelines[0]

# Future (dynamic): Autorater selects best pipeline
selected_pipeline = self.autorater.choose(
    task=task,
    clause_type=clause_type,
    input_payload=input_payload,
    candidate_pipelines=available_pipelines
)
```

### Adding New Pipelines

To add additional pipelines per task:

1. Create new `Pipeline` instances with different configurations
2. Register them with the orchestrator
3. The autorater will evaluate and select the best one

## TODOs

- [x] Replace placeholder vector store with ChromaDB (`ChromaVectorStore` implemented)
- [x] Add data loading utilities (`data_loader.py` for PDF extraction)
- [x] Add clause indexing (`index_clauses.py` for ChromaDB indexing)
- [x] Implement actual LLM API calls in `LLMClient` (OpenAI integration complete)
- [x] Add KPI and friction classification (`kpi_classifier.py`)
- [x] Add structure-aware section heading detection (`data_loader.py`)
- [x] Add LLM-based clause type classification (`clause_classifier.py`)
- [x] Add human-in-the-loop export for gold labels (`export_kpi_sample.py`)
- [x] Make ChromaDB index use enriched clauses with KPI/friction metadata
- [x] Add KPI and friction filtering to retrieval queries
- [ ] Implement autorater for dynamic pipeline selection
- [ ] Add separate ChromaDB collections for standards and SC templates
- [ ] Implement proper JSON schema validation
- [ ] Add logging and monitoring
- [x] Classify clause types automatically (LLM-based with rule-based fallback)
- [ ] Refine extraction schemas and prompts based on real results
- [ ] Build gold standard dataset from human-reviewed samples

## Requirements

- Python 3.10+
- (Future) Vector store library (ChromaDB, etc.)
- (Future) LLM API client (OpenAI, Anthropic, etc.)
- (Future) Embedding model library

## Testing

### End-to-End Test

Run the full escalation pipeline:

```bash
# Set your OpenAI API key
export OPENAI_API_KEY="sk-..."

# Run the test
python3 test_end_to_end.py
```

This will:
1. Extract clause data from raw text
2. Map to standard clauses
3. Generate a smart contract

Debug output shows retrieval queries, metadata filters, and JSON parsing results.

## Notes

- LLM client uses OpenAI API (set `OPENAI_API_KEY` environment variable)
- Vector store uses ChromaDB with sentence-transformers embeddings
- Schema files are placeholders; refine based on real extraction results
- Debug prints in `Pipeline.run()` and `utils.post_process()` help tune prompts



