"""
LLM client abstraction for model interactions with cost control and token logging.

Provides a simple interface that can be swapped between different providers.
Includes safe defaults, token usage tracking, and budget guardrails.
"""

from __future__ import annotations
from typing import Optional
import os
import csv
from datetime import datetime
from pathlib import Path

# TODO: pip install openai>=1.0.0 (or your chosen client)
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # Will raise error in __init__ if not installed


class LLMClient:
    """
    LLM client wrapper with cost control and safe defaults.
    
    Supports OpenAI and compatible APIs. Includes token usage logging
    and budget guardrails for cost management.
    """
    
    def __init__(
        self,
        model_name: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        max_tokens: int = 800,
        temperature: float = 0.1
    ):
        """
        Initialize LLM client with safe defaults.
        
        Args:
            model_name: Model identifier (defaults to "gpt-4o-mini" for cost efficiency)
            api_key: Optional API key (defaults to OPENAI_API_KEY env var)
            base_url: Optional base URL for API (for custom endpoints, defaults to OPENAI_BASE_URL env var)
            max_tokens: Maximum tokens to generate (defaults to 800 for cost control)
            temperature: Sampling temperature (defaults to 0.1 for reproducibility)
            
        Raises:
            ImportError: If openai package is not installed
            ValueError: If API key is not provided and not found in environment
        """
        if OpenAI is None:
            raise ImportError(
                "OpenAI package not installed. Run: pip install openai>=1.0.0"
            )
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        
        if not self.api_key:
            raise ValueError(
                "Missing OPENAI_API_KEY. Set it in your environment or pass as parameter."
            )
        
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        
        # Default safe parameters
        self.model = model_name
        self.max_tokens = max_tokens
        self.temperature = temperature
        
        # Token usage tracking
        self._total_tokens_used = 0
        
        # CSV logging configuration
        base_dir = Path(__file__).resolve().parent.parent
        self.usage_log_path = base_dir / "data" / "llm_usage_log.csv"
        self.usage_log_path.parent.mkdir(parents=True, exist_ok=True)
    
    def generate(self, prompt: str, temperature: Optional[float] = None, max_tokens: Optional[int] = None) -> str:
        """
        Calls OpenAI API with safe defaults and cost controls.
        
        Returns raw text output from the model with token usage logging.
        
        Args:
            prompt: Input prompt string
            temperature: Optional override for temperature (defaults to self.temperature)
            max_tokens: Optional override for max_tokens (defaults to self.max_tokens)
            
        Returns:
            Generated text string, or error JSON string if budget/rate limit exceeded
        """
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a precise legal-AI assistant that extracts and generates contract data."},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
            )
            
            # Token-usage logging
            usage = response.usage
            self._total_tokens_used += usage.total_tokens
            
            print(
                f"[LLM] Model: {self.model}, "
                f"Prompt: {usage.prompt_tokens}, "
                f"Completion: {usage.completion_tokens}, "
                f"Total: {usage.total_tokens} (Cumulative: {self._total_tokens_used})"
            )
            
            # Log usage to CSV as well
            self._log_usage_csv(usage, prompt_preview=prompt)
            
            # Optional budget guardrail
            if self._total_tokens_used > 200000:
                print("⚠️ Token budget exceeded; stopping further calls.")
                return '{"error": "budget_limit"}'
            
            return response.choices[0].message.content.strip() if response.choices[0].message.content else ""
            
        except Exception as e:
            error_type = type(e).__name__
            if "RateLimit" in error_type or "429" in str(e) or "quota" in str(e).lower():
                print("⚠️ Rate limit or quota exceeded. Check billing or try later.")
                return '{"error": "rate_limit"}'
            else:
                print(f"❌ LLM call failed: {e}")
                return '{"error": "exception", "message": str(e)}'
    
    def generate_streaming(self, prompt: str, temperature: Optional[float] = None) -> str:
        """
        Generate text with streaming (optional, for future use).
        
        Args:
            prompt: Input prompt string
            temperature: Optional override for temperature
            
        Returns:
            Generated text string (streamed)
        """
        # TODO: Implement streaming if needed
        return self.generate(prompt, temperature=temperature)
    
    def _log_usage_csv(self, usage, prompt_preview: str = "") -> None:
        """
        Append token usage to a CSV file for later analysis.
        
        Columns:
        timestamp, model, prompt_tokens, completion_tokens, total_tokens, prompt_preview
        """
        try:
            is_new = not self.usage_log_path.exists()
            with self.usage_log_path.open("a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if is_new:
                    writer.writerow([
                        "timestamp",
                        "model",
                        "prompt_tokens",
                        "completion_tokens",
                        "total_tokens",
                        "prompt_preview",
                    ])
                writer.writerow([
                    datetime.utcnow().isoformat(),
                    self.model,
                    usage.prompt_tokens,
                    usage.completion_tokens,
                    usage.total_tokens,
                    prompt_preview[:200].replace("\n", " "),
                ])
        except Exception as e:
            print(f"⚠️ Failed to log LLM usage to CSV: {e}")
    
    def get_total_tokens_used(self) -> int:
        """
        Get cumulative token usage for this client instance.
        
        Returns:
            Total tokens used across all generate() calls
        """
        return self._total_tokens_used
