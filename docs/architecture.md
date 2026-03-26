# Architecture

```mermaid
flowchart LR
    A[Documents] --> B[Extraction]
    B --> C[Alignment]
    C --> D[KPI Reasoning]
    D --> E[Structured Outputs]

    subgraph G[Control Layer]
      T[Taxonomy]
      R[KPI Mapping Rules]
      V[Validation]
      H[Human Oversight]
    end

    T -. constrains .-> B
    T -. constrains .-> C
    R -. bounds .-> D
    V -. checks .-> E
    H -. reviews .-> E
```

Pipeline principle: **generation is bounded by structure**.  
Extraction and alignment produce typed artifacts; KPI reasoning and validation consume those artifacts under explicit constraints.

