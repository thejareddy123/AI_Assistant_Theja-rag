# ==============================================================
# app/providers/openai_provider.py
# ==============================================================
# WHY THIS FILE EXISTS:
#   Implements BaseLLMProvider using OpenAI via LangChain.
#
#   WHY USE LangChain's ChatOpenAI INSTEAD OF openai SDK directly?
#     1. LangChain handles retries automatically
#     2. LangChain messages integrate with our prompt templates
#     3. If we want streaming, callbacks, tracing - easy to add
#     4. Consistent interface with other LangChain components
#
# LANGCHAIN CONCEPTS:
#   - ChatOpenAI: LangChain wrapper around OpenAI's Chat API
#   - invoke(): The standard way to call any LangChain component
# ==============================================================

from langchain_openai import ChatOpenAI
from langchain.schema import BaseMessage
from typing import List, Optional
from loguru import logger

from app.providers.base_provider import BaseLLMProvider, LLMResponse
from app.config.settings import settings


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI LLM provider using LangChain's ChatOpenAI.
    
    USAGE:
        provider = OpenAIProvider()
        response = provider.generate(messages)
        print(response.content)  # AI's answer
        print(response.total_tokens)  # Cost tracking
    """
    
    def __init__(self):
        """Initialize the ChatOpenAI client with settings from .env"""
        
        # ChatOpenAI is LangChain's wrapper for OpenAI's Chat Completions API
        # It uses the same interface as other LangChain LLMs
        self.llm = ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_model,           # gpt-4o-mini
            temperature=settings.openai_temperature, # 0.7 by default
            max_tokens=settings.openai_max_tokens,  # 2000 by default
        )
        
        logger.info(f"OpenAI Provider initialized with model: {settings.openai_model}")
    
    def generate(
        self,
        messages: List[BaseMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """
        Generate a response from OpenAI using LangChain.
        
        HOW invoke() WORKS:
            llm.invoke(messages) sends the messages to OpenAI API
            and returns an AIMessage with the response.
            
            Internally it does:
            POST https://api.openai.com/v1/chat/completions
            {
                "model": "gpt-4o-mini",
                "messages": [...],
                "temperature": 0.7,
                "max_tokens": 2000
            }
        
        Args:
            messages: List of LangChain message objects from prompt_builder.py
            temperature: Override default temperature (optional)
            max_tokens: Override default max_tokens (optional)
            
        Returns:
            LLMResponse with content and usage stats
        """
        # Use custom settings if provided, otherwise use defaults
        llm = self.llm
        if temperature is not None or max_tokens is not None:
            # Create a new instance with overridden settings
            llm = ChatOpenAI(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                temperature=temperature or settings.openai_temperature,
                max_tokens=max_tokens or settings.openai_max_tokens,
            )
        
        logger.debug(f"Sending {len(messages)} messages to OpenAI")
        
        # invoke() is the standard LangChain way to call an LLM
        # It handles the HTTP request, error handling, retries
        response = llm.invoke(messages)
        
        # response.content has the AI's text response
        # response.usage_metadata has token counts (if available)
        content = response.content
        
        # Extract token usage (LangChain provides this via response_metadata)
        usage = response.response_metadata.get("token_usage", {})
        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", 0)
        
        logger.debug(f"Response received: {len(content)} chars, {total_tokens} tokens used")
        
        return LLMResponse(
            content=content,
            model=settings.openai_model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens
        )
    
    def generate_simple(self, prompt: str) -> str:
        """
        Simple single-prompt generation for quick tasks.
        
        USED FOR:
            - Auto-generating session titles from first message
            - Extracting skills from resume text
            - Quick one-off AI tasks
        
        Args:
            prompt: Plain text prompt
            
        Returns:
            AI response as plain string
        """
        from langchain.schema import HumanMessage
        
        logger.debug(f"Simple generation for prompt: {prompt[:100]}...")
        
        # For simple prompts, just wrap in HumanMessage
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return response.content
    
    def get_model_name(self) -> str:
        """Returns the current OpenAI model name"""
        return settings.openai_model


# --------------------------------------------------------------
# SINGLETON PATTERN
# Create ONE instance to reuse across the app.
# Creating a new OpenAIProvider each time wastes memory.
# 
# Usage: from app.providers.openai_provider import llm_provider
# --------------------------------------------------------------
llm_provider = OpenAIProvider()
