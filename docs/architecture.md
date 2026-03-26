# Architecture

```mermaid
flowchart LR
    A[Unstructured Documents] --> B[Extraction]
    B --> C[Standards Alignment]
    C --> D[KPI Reasoning]
    D --> E[Discrepancy and Structured Outputs]
```

Pipeline principle: **generation is bounded by structure**.  
Extraction and alignment produce typed artifacts; KPI reasoning and validation consume those artifacts under explicit constraints.

