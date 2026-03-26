"""
Pipeline abstraction for RAG tasks.

Each pipeline encapsulates a complete RAG workflow: retrieval -> prompt building -> LLM generation -> post-processing.
"""

from __future__ import annotations
from typing import Any, Optional, Dict
from .retrievers import Retriever
from .llm_client import LLMClient
from .prompts import build_extract_prompt, build_map_standard_prompt, build_generate_sc_prompt
from .utils import build_query, post_process, load_schema
import json
import os


class Pipeline:
    """
    Pipeline for executing a single RAG task.
    
    Each pipeline is configured for a specific task, clause type, and uses
    specific retrievers and prompt templates.
    """
    
    def __init__(
        self,
        pipeline_id: str,
        task: str,
        clause_type: str,
        retriever: Retriever,
        llm: LLMClient,
        prompt_template_id: str,
        schema_path: Optional[str] = None
    ):
        """
        Initialize pipeline.
        
        Args:
            pipeline_id: Unique identifier for this pipeline (e.g., "extract_escalation_v1")
            task: Task name ("extract", "map_standard", "generate_sc")
            clause_type: Type of clause ("escalation", "payment", "ld")
            retriever: Retriever instance for this pipeline
            llm: LLM client instance
            prompt_template_id: Identifier for prompt template (for future extensibility)
            schema_path: Optional path to JSON schema file (for extraction tasks)
        """
        self.id = pipeline_id
        self.task = task
        self.clause_type = clause_type
        self.retriever = retriever
        self.llm = llm
        self.prompt_template_id = prompt_template_id
        self.schema_path = schema_path
        self._schema_cache = None
    
    def _load_schema(self) -> Dict:
        """Lazy load schema if needed."""
        if self._schema_cache is None and self.schema_path:
            self._schema_cache = load_schema(self.schema_path)
        return self._schema_cache or {}
    
    def run(self, input_payload: Dict) -> Dict:
        """
        Execute the pipeline: retrieve -> prompt -> generate -> post-process.
        
        Args:
            input_payload: Task-specific input data
            
        Returns:
            Dictionary with:
            - Task-specific result data
            - "__pipeline_id": ID of pipeline used
            - "__retrieved_ids": List of retrieved document IDs
        """
        # Step 1: Build retrieval query
        query, metadata = build_query(self.task, self.clause_type, input_payload)
        
        # Step 2: Retrieve context documents
        context_docs = self.retriever.retrieve(query, metadata=metadata)
        retrieved_ids = [doc.get('id', f'doc_{i}') for i, doc in enumerate(context_docs)]
        
        # Debug: Print retrieval info (temporary for tuning)
        print(f"[DEBUG] Pipeline {self.id}:")
        print(f"  Query: {query[:100]}...")
        print(f"  Metadata filter: {metadata}")
        print(f"  Retrieved {len(retrieved_ids)} documents: {retrieved_ids[:3]}{'...' if len(retrieved_ids) > 3 else ''}")
        
        # Step 3: Build prompt based on task type
        if self.task == "extract":
            schema = self._load_schema()
            clause_text = input_payload.get("raw_text", "")
            prompt = build_extract_prompt(clause_text, self.clause_type, schema, context_docs)
            
        elif self.task == "map_standard":
            extracted_clause = input_payload.get("extracted_clause", {})
            prompt = build_map_standard_prompt(extracted_clause, context_docs)
            
        elif self.task == "generate_sc":
            sc_params = input_payload.get("sc_params", {})
            prompt = build_generate_sc_prompt(sc_params, context_docs)
            
        else:
            raise ValueError(f"Unknown task: {self.task}")
        
        # Step 4: Generate with LLM
        raw_output = self.llm.generate(prompt)
        
        # Step 5: Post-process output
        result = post_process(self.task, self.clause_type, raw_output)
        
        # Step 6: Add pipeline metadata
        result["__pipeline_id"] = self.id
        result["__retrieved_ids"] = retrieved_ids
        
        return result
    
    def __repr__(self) -> str:
        return f"Pipeline(id={self.id}, task={self.task}, clause_type={self.clause_type})"

