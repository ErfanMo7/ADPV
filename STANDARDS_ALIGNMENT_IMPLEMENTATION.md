# Standards Alignment Implementation

## Overview

Complete implementation of the Clause Importance → Standards Alignment → Discrepancies & Remedies workflow.

## Components Created

### 1. Backend: Standards RAG Index (`src/standards_index.py`)

- **Purpose**: Retrieves relevant standard-form clauses using semantic search
- **Features**:
  - Uses ChromaDB for vector storage
  - Maps contract types to standard families (GC/CM → AIA A201, AE → AIA B101, etc.)
  - Filters by clause category for better relevance
  - Returns `StandardSnippet` objects with source, text, and metadata

### 2. Backend: Alignment Endpoint (`/api/alignClause`)

- **Location**: `src/api/server.py`
- **Method**: POST
- **Request Body**:
  ```json
  {
    "contract_id": "UF-642_GC_Executed-1",
    "contract_type": "GC",
    "clause_id": "1.1",
    "clause_category": "payment",
    "kpis": ["COI", "SDI", "CFA", "DF"]
  }
  ```

- **Response**:
  ```json
  {
    "summary_project_clause": "...",
    "summary_standard_requirements": "...",
    "alignment_assessment": {
      "status": "aligned" | "partial" | "missing" | "conflicting",
      "explanation": "..."
    },
    "discrepancies": [...],
    "suggested_remedies": [...],
    "smart_contract_pattern": {...},
    "standard_snippets": [...]
  }
  ```

- **Workflow**:
  1. Looks up project clause by contract_id and clause_id
  2. Retrieves 3-5 relevant standard snippets via RAG
  3. Calls LLM with alignment prompt template
  4. Returns structured analysis

### 3. LLM Prompt Template

- **Location**: `ALIGNMENT_PROMPT_TEMPLATE` constant in `src/api/server.py`
- **Purpose**: Guides LLM to perform structured alignment analysis
- **Output Format**: Strict JSON with all required fields

### 4. Frontend: ClauseStandardsPanel Component

- **Location**: `frontend/src/components/ClauseStandardsPanel.tsx`
- **Features**:
  - Right-side drawer panel (responsive: full-width on mobile, 50% on desktop)
  - Three-column layout:
    - **Left**: Project clause text
    - **Middle**: Relevant standard sections
    - **Right**: Analysis, discrepancies, remedies, smart contract pattern
  - Loading states and error handling
  - Color-coded status badges and KPI tags

### 5. Frontend: Integration with ClauseImportanceTab

- **Location**: `frontend/src/components/ClauseImportanceTab.tsx`
- **Changes**:
  - Added `selectedClause` state
  - Made table rows clickable
  - Renders `ClauseStandardsPanel` conditionally
  - Passes clause data to panel component

## Usage

1. **User clicks a clause row** in the Clause Importance table
2. **Panel opens** on the right side
3. **Backend is called** with clause details
4. **RAG retrieves** relevant standard snippets
5. **LLM analyzes** alignment and generates:
   - Discrepancies with severity scores
   - Suggested textual remedies
   - Smart contract automation patterns
6. **Results displayed** in structured format

## Testing

### Backend Test (cURL)

```bash
curl -X POST http://localhost:8002/api/alignClause \
  -H "Content-Type: application/json" \
  -d '{
    "contract_id": "UF-642_GC_Executed-1",
    "contract_type": "GC",
    "clause_id": "1.1",
    "clause_category": "payment",
    "kpis": ["COI", "SDI", "CFA", "DF"]
  }'
```

### Frontend Test

1. Open the website: `http://localhost:3000`
2. Select a contract
3. Click any clause row in the table
4. Panel should open with standards alignment analysis

## Dependencies

- **Backend**:
  - `chromadb` - Vector database
  - `sentence-transformers` - Embeddings
  - `openai` - LLM client
  - FastAPI - API framework

- **Frontend**:
  - React + TypeScript
  - Tailwind CSS (for styling)

## Configuration

- **LLM Model**: `gpt-4o-mini` (cost-efficient default)
- **RAG Retrieval**: Top 5 standard snippets
- **KPI Weights**: COI 0.35, SDI 0.30, CFA 0.20, DF 0.15

## Next Steps

1. **Index Standards**: Make sure standards are indexed:
   ```bash
   python src/index_standards.py
   ```

2. **Test Endpoint**: Verify the endpoint works with sample requests

3. **Enhance UI**: Add more visual polish, animations, export functionality

4. **Add Caching**: Cache LLM responses for frequently accessed clauses

5. **Error Handling**: Add more robust error handling for edge cases

## Files Modified/Created

### Created:
- `src/standards_index.py` - RAG index module
- `frontend/src/components/ClauseStandardsPanel.tsx` - Standards panel component
- `STANDARDS_ALIGNMENT_IMPLEMENTATION.md` - This file

### Modified:
- `src/api/server.py` - Added alignment endpoint and models
- `frontend/src/components/ClauseImportanceTab.tsx` - Integrated panel






