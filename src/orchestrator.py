"""
Orchestrator for managing and executing RAG pipelines.

Selects appropriate pipelines for tasks and coordinates execution.
Designed to be easily extended with an autorater for dynamic pipeline selection.
"""

from __future__ import annotations
from typing import Any, Optional, Dict, List
from collections import defaultdict
from .pipelines import Pipeline
from .retrievers import Retriever, InMemoryVectorStore, ChromaVectorStore
from .llm_client import LLMClient
import os


class Orchestrator:
    """
    Orchestrator that manages pipelines and routes tasks to appropriate pipelines.
    
    Currently implements static RAG (single pipeline per task/clause_type).
    Future: Will integrate autorater for dynamic pipeline selection.
    """
    
    def __init__(self, pipelines: List[Pipeline]):
        """
        Initialize orchestrator with a list of pipelines.
        
        Args:
            pipelines: List of Pipeline instances to register
        """
        self.pipelines = pipelines
        self.registry = defaultdict(list)
        
        # Build registry: (task, clause_type) -> list[Pipeline]
        for pipeline in pipelines:
            key = (pipeline.task, pipeline.clause_type)
            self.registry[key].append(pipeline)
    
    def run_task(self, task: str, clause_type: str, input_payload: Dict) -> Dict:
        """
        Execute a task using the appropriate pipeline.
        
        For static RAG: Always uses the first pipeline for (task, clause_type).
        For future dynamic RAG: Will use autorater.choose(...) to select best pipeline.
        
        Args:
            task: Task name ("extract", "map_standard", "generate_sc")
            clause_type: Clause type ("escalation", "payment", "ld")
            input_payload: Task-specific input data
            
        Returns:
            Pipeline execution result dictionary
            
        Raises:
            ValueError: If no pipeline found for the given task/clause_type
        """
        key = (task, clause_type)
        
        if key not in self.registry:
            raise ValueError(
                f"No pipeline registered for task='{task}', clause_type='{clause_type}'. "
                f"Available: {list(self.registry.keys())}"
            )
        
        available_pipelines = self.registry[key]
        
        # STATIC RAG: Always use the first pipeline
        # TODO: Replace with autorater selection for dynamic RAG:
        #   selected_pipeline = self.autorater.choose(
        #       task=task,
        #       clause_type=clause_type,
        #       input_payload=input_payload,
        #       candidate_pipelines=available_pipelines
        #   )
        selected_pipeline = available_pipelines[0]
        
        # Execute the selected pipeline
        result = selected_pipeline.run(input_payload)
        
        # Add orchestrator metadata
        result["__task"] = task
        result["__clause_type"] = clause_type
        result["__available_pipelines"] = [p.id for p in available_pipelines]
        
        return result
    
    def list_pipelines(self) -> Dict:
        """
        List all registered pipelines grouped by task and clause type.
        
        Returns:
            Dictionary mapping (task, clause_type) to list of pipeline IDs
        """
        return {
            f"{task}/{clause_type}": [p.id for p in pipelines]
            for (task, clause_type), pipelines in self.registry.items()
        }


def create_example_orchestrator(
    schemas_dir: str = "schemas",
    model_name: str = "gpt-4o-mini",  # Default to cost-efficient model
    api_key: Optional[str] = None
) -> Orchestrator:
    """
    Factory function to create an example orchestrator with default pipelines.
    
    Sets up:
    - Three retrievers (contracts, standards, SC templates)
    - One LLM client
    - Three pipelines for escalation clause processing
    
    Args:
        schemas_dir: Directory containing schema JSON files
        model_name: LLM model name
        api_key: Optional API key for LLM client
        
    Returns:
        Configured Orchestrator instance
        
    Example:
        >>> orchestrator = create_example_orchestrator()
        >>> result = orchestrator.run_task(
        ...     "extract",
        ...     "escalation",
        ...     {"raw_text": "The contract price shall be adjusted..."}
        ... )
    """
    # Create retrievers
    # TODO: Replace with actual vector stores and embeddings
    contracts_store = InMemoryVectorStore([
        {
            "id": "contract_1",
            "text": "Example contract clause about escalation...",
            "metadata": {"type": "contract", "clause_type": "escalation"}
        }
    ])
    
    standards_store = InMemoryVectorStore([
        {
            "id": "standard_escalation_1",
            "text": "Standard escalation clause template...",
            "metadata": {"type": "standard", "clause_type": "escalation"}
        }
    ])
    
    templates_store = InMemoryVectorStore([
        {
            "id": "template_escalation_1",
            "text": "// Solidity template for escalation clause\ncontract EscalationContract { ... }",
            "metadata": {"type": "template", "clause_type": "escalation", "description": "Basic escalation contract"}
        }
    ])
    
    contracts_retriever = Retriever(contracts_store, default_k=5)
    standards_retriever = Retriever(standards_store, default_k=3)
    templates_retriever = Retriever(templates_store, default_k=3)
    
    # Create LLM client (uses gpt-4o-mini by default with cost controls)
    llm = LLMClient(model_name=model_name, api_key=api_key)
    
    # Create pipelines
    pipelines = [
        Pipeline(
            pipeline_id="extract_escalation_v1",
            task="extract",
            clause_type="escalation",
            retriever=contracts_retriever,
            llm=llm,
            prompt_template_id="extract_v1",
            schema_path=os.path.join(schemas_dir, "extraction_escalation_v1.json")
        ),
        Pipeline(
            pipeline_id="map_standard_escalation_v1",
            task="map_standard",
            clause_type="escalation",
            retriever=standards_retriever,
            llm=llm,
            prompt_template_id="map_standard_v1"
        ),
        Pipeline(
            pipeline_id="generate_sc_escalation_v1",
            task="generate_sc",
            clause_type="escalation",
            retriever=templates_retriever,
            llm=llm,
            prompt_template_id="generate_sc_v1"
        )
    ]
    
    return Orchestrator(pipelines=pipelines)


def create_chroma_orchestrator(
    schemas_dir: str = "schemas",
    model_name: str = "gpt-4o-mini",  # Default to cost-efficient model
    api_key: Optional[str] = None,
    collection_name: str = "contract_clauses",
    chroma_dir: Optional[str] = None
) -> Orchestrator:
    """
    Factory function to create an orchestrator using ChromaDB vector stores.
    
    Sets up:
    - ChromaDB retrievers for contracts, standards, and SC templates
    - One LLM client
    - Three pipelines for escalation clause processing
    
    Args:
        schemas_dir: Directory containing schema JSON files
        model_name: LLM model name
        api_key: Optional API key for LLM client
        collection_name: ChromaDB collection name (default: "contract_clauses")
        chroma_dir: Optional custom ChromaDB directory path
        
    Returns:
        Configured Orchestrator instance using ChromaDB
        
    Example:
        >>> orchestrator = create_chroma_orchestrator()
        >>> result = orchestrator.run_task(
        ...     "extract",
        ...     "escalation",
        ...     {"raw_text": "The contract price shall be adjusted..."}
        ... )
        
    Note:
        Make sure you've run src/index_clauses.py first to populate the ChromaDB collection.
    """
    from pathlib import Path
    
    # Set default chroma_dir if not provided
    if chroma_dir is None:
        base_dir = Path(__file__).resolve().parent.parent
        chroma_dir = str(base_dir / "chroma" / "contract_clauses")
    
    # Create ChromaDB vector stores
    # For now, all three use the same collection (contract_clauses)
    # In the future, you might want separate collections for standards and templates
    contracts_store = ChromaVectorStore(
        collection_name=collection_name,
        chroma_dir=Path(chroma_dir)
    )
    
    # For standards and templates, we'll use the same collection for now
    # TODO: Create separate collections for standards and SC templates if needed
    standards_store = ChromaVectorStore(
        collection_name=collection_name,
        chroma_dir=Path(chroma_dir)
    )
    
    templates_store = ChromaVectorStore(
        collection_name=collection_name,
        chroma_dir=Path(chroma_dir)
    )
    
    contracts_retriever = Retriever(contracts_store, default_k=5)
    standards_retriever = Retriever(standards_store, default_k=3)
    templates_retriever = Retriever(templates_store, default_k=3)
    
    # Create LLM client (uses gpt-4o-mini by default with cost controls)
    llm = LLMClient(model_name=model_name, api_key=api_key)
    
    # Create pipelines
    pipelines = [
        Pipeline(
            pipeline_id="extract_escalation_v1",
            task="extract",
            clause_type="escalation",
            retriever=contracts_retriever,
            llm=llm,
            prompt_template_id="extract_v1",
            schema_path=os.path.join(schemas_dir, "extraction_escalation_v1.json")
        ),
        Pipeline(
            pipeline_id="map_standard_escalation_v1",
            task="map_standard",
            clause_type="escalation",
            retriever=standards_retriever,
            llm=llm,
            prompt_template_id="map_standard_v1"
        ),
        Pipeline(
            pipeline_id="generate_sc_escalation_v1",
            task="generate_sc",
            clause_type="escalation",
            retriever=templates_retriever,
            llm=llm,
            prompt_template_id="generate_sc_v1"
        )
    ]
    
    return Orchestrator(pipelines=pipelines)


def create_chroma_orchestrator_with_standards(
    model_name: str = "gpt-4o-mini",
    api_key: Optional[str] = None,
    chroma_db_dir: str = "chroma_db"
) -> Orchestrator:
    """
    Factory that creates an orchestrator using:
      - contract_clauses collection for extraction
      - standard_clauses collection for mapping to standards
      - (later: templates collection for smart contract generation)
    
    Args:
        model_name: LLM model name (default: "gpt-4o-mini")
        api_key: Optional API key for LLM client
        chroma_db_dir: Base directory for ChromaDB persistence
        
    Returns:
        Configured Orchestrator instance with separate collections for contracts and standards
        
    Example:
        >>> orchestrator = create_chroma_orchestrator_with_standards()
        >>> result = orchestrator.run_task(
        ...     "extract",
        ...     "payment",
        ...     {"raw_text": "The Employer shall pay..."}
        ... )
        
    Note:
        Make sure you've run:
        - src/index_clauses.py to populate contract_clauses collection
        - src/index_standards.py to populate standard_clauses collection
    """
    from pathlib import Path
    
    base_dir = Path(__file__).resolve().parent.parent
    
    # Create stores
    contracts_store = ChromaVectorStore(
        collection_name="contract_clauses",
        chroma_dir=base_dir / "chroma" / "contract_clauses"
    )
    
    standards_store = ChromaVectorStore(
        collection_name="standard_clauses",
        chroma_dir=base_dir / "chroma" / "standard_clauses"
    )
    
    # Wrap them in retrievers
    contracts_retriever = Retriever(contracts_store, default_k=5)
    standards_retriever = Retriever(standards_store, default_k=5)
    
    # Create LLM client
    llm = LLMClient(model_name=model_name, api_key=api_key)
    
    # Create pipelines
    schemas_dir = "schemas"
    extract_pipeline = Pipeline(
        pipeline_id="extract_payment_v1",
        task="extract",
        clause_type="payment",
        retriever=contracts_retriever,
        llm=llm,
        prompt_template_id="extract_v1",
        schema_path=os.path.join(schemas_dir, "extraction_payment_v1.json")
    )
    
    map_standard_pipeline = Pipeline(
        pipeline_id="map_standard_payment_v1",
        task="map_standard",
        clause_type="payment",
        retriever=standards_retriever,
        llm=llm,
        prompt_template_id="map_standard_v1"
    )
    
    # Instantiate and return
    return Orchestrator(pipelines=[extract_pipeline, map_standard_pipeline])


def create_chroma_orchestrator_with_standards_and_templates(
    model_name: str = "gpt-4o-mini",
    api_key: Optional[str] = None,
    chroma_db_dir: str = "chroma_db"
) -> Orchestrator:
    """
    Factory that creates an orchestrator using:
      - contract_clauses for extraction
      - standard_clauses for mapping
      - payment_sc_templates for smart-contract generation (payment)
    
    Args:
        model_name: LLM model name (default: "gpt-4o-mini")
        api_key: Optional API key for LLM client
        chroma_db_dir: Base directory for ChromaDB persistence
        
    Returns:
        Configured Orchestrator instance with all three collections
        
    Example:
        >>> orchestrator = create_chroma_orchestrator_with_standards_and_templates()
        >>> result = orchestrator.run_task(
        ...     "generate_sc",
        ...     "payment",
        ...     {"sc_params": {...}}
        ... )
        
    Note:
        Make sure you've run:
        - src/index_clauses.py to populate contract_clauses collection
        - src/index_standards.py to populate standard_clauses collection
        - src/index_templates.py to populate payment_sc_templates collection
    """
    from pathlib import Path
    
    base_dir = Path(__file__).resolve().parent.parent
    
    # Build vector stores
    contracts_store = ChromaVectorStore(
        collection_name="contract_clauses",
        chroma_dir=base_dir / "chroma" / "contract_clauses"
    )
    
    standards_store = ChromaVectorStore(
        collection_name="standard_clauses",
        chroma_dir=base_dir / "chroma" / "standard_clauses"
    )
    
    templates_store = ChromaVectorStore(
        collection_name="payment_sc_templates",
        chroma_dir=base_dir / "chroma" / "payment_sc_templates"
    )
    
    # Wrap in retrievers
    contracts_retriever = Retriever(contracts_store, default_k=5)
    standards_retriever = Retriever(standards_store, default_k=5)
    templates_retriever = Retriever(templates_store, default_k=3)
    
    # LLM
    llm = LLMClient(model_name=model_name, api_key=api_key)
    
    # Pipelines
    schemas_dir = "schemas"
    
    # Extract pipeline (same as in create_chroma_orchestrator_with_standards)
    extract_pipeline = Pipeline(
        pipeline_id="extract_payment_v1",
        task="extract",
        clause_type="payment",
        retriever=contracts_retriever,
        llm=llm,
        prompt_template_id="extract_v1",
        schema_path=os.path.join(schemas_dir, "extraction_payment_v1.json")
    )
    
    # Map standard pipeline (same as before)
    map_standard_pipeline = Pipeline(
        pipeline_id="map_standard_payment_v1",
        task="map_standard",
        clause_type="payment",
        retriever=standards_retriever,
        llm=llm,
        prompt_template_id="map_standard_v1"
    )
    
    # Generate SC pipeline
    generate_sc_pipeline = Pipeline(
        pipeline_id="generate_sc_payment_v1",
        task="generate_sc",
        clause_type="payment",
        retriever=templates_retriever,
        llm=llm,
        prompt_template_id="generate_sc_v1",
        schema_path=None
    )
    
    # Return Orchestrator with all three pipelines
    return Orchestrator(pipelines=[extract_pipeline, map_standard_pipeline, generate_sc_pipeline])


# Example usage
if __name__ == "__main__":
    """
    Example usage of the orchestrator.
    
    This demonstrates how to use the static RAG system:
    """
    # Create orchestrator
    orchestrator = create_example_orchestrator()
    
    # Example 1: Extract clause
    print("Example 1: Extract clause")
    extract_result = orchestrator.run_task(
        "extract",
        "escalation",
        {
            "raw_text": "The contract price shall be adjusted quarterly based on the Consumer Price Index (CPI) with a base rate of 2.5% per annum."
        }
    )
    print(f"Pipeline used: {extract_result.get('__pipeline_id')}")
    print(f"Retrieved docs: {extract_result.get('__retrieved_ids')}")
    print()
    
    # Example 2: Map to standard
    print("Example 2: Map to standard clause")
    map_result = orchestrator.run_task(
        "map_standard",
        "escalation",
        {
            "extracted_clause": {
                "clause_type": "escalation",
                "adjustment_frequency": "quarterly",
                "index": "CPI",
                "base_rate": 0.025
            }
        }
    )
    print(f"Pipeline used: {map_result.get('__pipeline_id')}")
    print()
    
    # Example 3: Generate smart contract
    print("Example 3: Generate smart contract")
    sc_result = orchestrator.run_task(
        "generate_sc",
        "escalation",
        {
            "sc_params": {
                "extracted_data": {"base_rate": 0.025, "frequency": "quarterly"},
                "mapped_standard_id": "standard_escalation_1"
            }
        }
    )
    print(f"Pipeline used: {sc_result.get('__pipeline_id')}")
    print()
    
    # List all pipelines
    print("Registered pipelines:")
    for key, pipeline_ids in orchestrator.list_pipelines().items():
        print(f"  {key}: {pipeline_ids}")

