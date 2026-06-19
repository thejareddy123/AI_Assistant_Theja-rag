# ==============================================================
# app/providers/base_provider.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   This defines an INTERFACE (abstract class) for LLM providers.
#
#   PROBLEM WITHOUT THIS:
#     If you call OpenAI directly from services:
#       response = openai.chat.completions.create(...)
#     Then switching to Gemini means changing 10+ files.
#
#   SOLUTION (Provider Pattern):
#     All services call: provider.generate(messages)
#     To switch from OpenAI → Gemini, change ONLY one file.
#
#   BEGINNER ANALOGY:
#     A power socket interface: your devices don't care if power
#     comes from coal or solar - they just plug into the socket.
#     The socket is the "interface".
# ==============================================================

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """
    Standardized response from any LLM provider.
    
    WHY A DATACLASS?
        A simple container for the response.
        OpenAI returns different structure than Gemini.
        We normalize everything into this class.
    """
    content: str           # The actual AI response text
    model: str             # Which model was used (e.g., "gpt-4o-mini")
    input_tokens: int      # Tokens in the prompt (for cost tracking)
    output_tokens: int     # Tokens in the response (for cost tracking)
    total_tokens: int      # Total tokens used


class BaseLLMProvider(ABC):
    """
    Abstract base class for all LLM providers.
    
    Any LLM provider (OpenAI, Gemini, Claude, Llama) must implement
    these methods. This enforces a consistent interface.
    
    ABSTRACT METHOD = must be implemented in subclasses.
    If a subclass forgets to implement it, Python raises an error.
    """
    
    @abstractmethod
    def generate(
        self,
        messages: List,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """
        Generate a response from the LLM.
        
        Args:
            messages: List of LangChain message objects
                     (SystemMessage, HumanMessage, AIMessage)
            temperature: Creativity level (0.0=focused, 1.0=creative)
            max_tokens: Maximum length of response
            
        Returns:
            LLMResponse with content and token counts
        """
        pass
    
    @abstractmethod
    def generate_simple(self, prompt: str) -> str:
        """
        Simple one-shot generation without history.
        Used for quick tasks like title generation.
        
        Args:
            prompt: A plain text prompt
            
        Returns:
            Response text as string
        """
        pass
    
    @abstractmethod
    def get_model_name(self) -> str:
        """Returns the model name/identifier"""
        pass
