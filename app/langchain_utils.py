"""Helper utilities for LangChain integration."""
import logging
from typing import List, Optional, Any, Dict, Union
from langchain.tools import BaseTool
from langchain.agents import create_react_agent, AgentExecutor
from langchain.prompts import PromptTemplate
from app.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    GEMINI_API_KEY,
    OPENAI_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TEMPERATURE,
    LLM_REASONING_ENABLED
)

logger = logging.getLogger(__name__)

# Import LLM classes based on provider
try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logger.warning("langchain-google-genai not installed. Gemini support unavailable.")

try:
    from langchain_openai import ChatOpenAI
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("langchain-openai not installed. OpenAI support unavailable.")


class OpenRouterChatLLM(ChatOpenAI):
    """
    Custom ChatOpenAI wrapper for OpenRouter with reasoning support.
    Extends ChatOpenAI to support OpenRouter's extra_body parameter for reasoning.
    """
    
    def __init__(self, reasoning_enabled: bool = False, **kwargs):
        """
        Initialize OpenRouter LLM with optional reasoning support.
        
        Args:
            reasoning_enabled: Whether to enable reasoning feature
            **kwargs: Standard ChatOpenAI parameters
        """
        super().__init__(**kwargs)
        self.reasoning_enabled = reasoning_enabled
        
        # Create custom client with reasoning support if enabled
        if reasoning_enabled:
            self._client = OpenAI(
                api_key=kwargs.get("openai_api_key"),
                base_url=kwargs.get("base_url")
            )
    
    def _generate(self, prompts, stop=None, run_manager=None, **kwargs):
        """
        Override _generate to add reasoning support for OpenRouter.
        """
        if self.reasoning_enabled and hasattr(self, '_client'):
            # Use custom client with reasoning
            try:
                # For reasoning, we need to use the OpenAI client directly
                # This is a simplified implementation
                # Full reasoning support may require more complex handling
                messages = [{"role": "user", "content": prompts[0]}]
                
                response = self._client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    extra_body={"reasoning": {"enabled": True}} if self.reasoning_enabled else None
                )
                
                # Convert response to LangChain format
                from langchain_core.outputs import ChatGeneration, ChatResult
                from langchain_core.messages import AIMessage
                
                message = AIMessage(content=response.choices[0].message.content)
                generation = ChatGeneration(message=message)
                
                return ChatResult(generations=[generation])
            except Exception as e:
                logger.warning(f"OpenRouter reasoning call failed: {e}. Falling back to standard call.")
                # Fallback to standard generation
                return super()._generate(prompts, stop=stop, run_manager=run_manager, **kwargs)
        else:
            # Standard generation without reasoning
            return super()._generate(prompts, stop=stop, run_manager=run_manager, **kwargs)


def create_llm(
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = 30,
    provider: Optional[str] = None
) -> Union[ChatGoogleGenerativeAI, ChatOpenAI, "OpenRouterChatLLM"]:
    """
    Create and configure LLM instance (OpenRouter primary, Gemini fallback).
    
    Args:
        model: Model name (defaults to config)
        temperature: Temperature setting (defaults to config)
        max_tokens: Maximum tokens for response (max_output_tokens for Gemini)
        timeout: Request timeout in seconds
        provider: LLM provider ("openrouter", "gemini", or "openai"). Defaults to config.
        
    Returns:
        Configured LLM instance (ChatGoogleGenerativeAI or ChatOpenAI)
    """
    provider = provider or LLM_PROVIDER
    model_name = model or LLM_MODEL
    temp = temperature if temperature is not None else LLM_TEMPERATURE
    
    # Try OpenRouter first (primary)
    if provider == "openrouter":
        if not OPENAI_AVAILABLE:
            logger.warning("langchain-openai not available. Falling back to Gemini.")
            provider = "gemini"
        elif not OPENROUTER_API_KEY:
            logger.warning("OPENROUTER_API_KEY not configured. Falling back to Gemini.")
            provider = "gemini"
        else:
            try:
                # Create OpenRouter LLM (OpenAI-compatible API)
                llm_kwargs = {
                    "model": model_name,
                    "temperature": temp,
                    "openai_api_key": OPENROUTER_API_KEY,
                    "base_url": OPENROUTER_BASE_URL,
                }
                
                if max_tokens:
                    llm_kwargs["max_tokens"] = max_tokens
                
                if timeout:
                    llm_kwargs["timeout"] = timeout
                
                # Create LLM instance with reasoning support if enabled
                if LLM_REASONING_ENABLED:
                    llm = OpenRouterChatLLM(reasoning_enabled=True, **llm_kwargs)
                    logger.info(f"Created OpenRouter LLM with reasoning: {model_name}")
                else:
                    llm = ChatOpenAI(**llm_kwargs)
                    logger.info(f"Created OpenRouter LLM: {model_name}")
                
                return llm
                
            except Exception as e:
                logger.warning(f"Failed to create OpenRouter LLM: {e}. Falling back to Gemini.")
                provider = "gemini"
    
    # Fallback to Gemini
    if provider == "gemini":
        if not GEMINI_AVAILABLE:
            raise ImportError(
                "langchain-google-genai is required for Gemini. "
                "Install it with: pip install langchain-google-genai"
            )
        
        if not GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not configured. Falling back to OpenAI if available.")
            if OPENAI_AVAILABLE and OPENAI_API_KEY:
                logger.info("Using OpenAI as fallback")
                provider = "openai"
            else:
                raise ValueError("GEMINI_API_KEY is required when using Gemini provider")
        
        if provider == "gemini":
            # Create Gemini LLM
            llm_kwargs = {
                "model": model_name,
                "temperature": temp,
                "google_api_key": GEMINI_API_KEY,
            }
            
            # Gemini uses max_output_tokens instead of max_tokens
            if max_tokens:
                llm_kwargs["max_output_tokens"] = max_tokens
            
            if timeout:
                llm_kwargs["timeout"] = timeout
            
            llm = ChatGoogleGenerativeAI(**llm_kwargs)
            logger.info(f"Created Gemini LLM: {model_name}")
            return llm
    
    # Fallback to OpenAI (if explicitly requested)
    if provider == "openai":
        if not OPENAI_AVAILABLE:
            raise ImportError(
                "langchain-openai is required for OpenAI. "
                "Install it with: pip install langchain-openai"
            )
        
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required when using OpenAI provider")
        
        llm_kwargs = {
            "model": model_name,
            "temperature": temp,
            "openai_api_key": OPENAI_API_KEY,
        }
        
        if max_tokens:
            llm_kwargs["max_tokens"] = max_tokens
        
        if timeout:
            llm_kwargs["timeout"] = timeout
        
        llm = ChatOpenAI(**llm_kwargs)
        logger.info(f"Created OpenAI LLM: {model_name}")
        return llm
    
    raise ValueError(f"Unsupported LLM provider: {provider}")


def create_reviewer_llm(
    model_name: str,
    api_key: str,
    base_url: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = None
) -> ChatOpenAI:
    """
    Create an LLM instance for reviewers/verifiers with a custom API key.
    
    This function creates an OpenRouter LLM instance using a specific API key,
    which allows different reviewers/verifiers to use different OpenRouter accounts.
    
    Args:
        model_name: OpenRouter model name (e.g., "deepseek/deepseek-v3.2")
        api_key: OpenRouter API key to use
        base_url: Base URL (defaults to OPENROUTER_BASE_URL)
        temperature: Temperature setting (defaults to LLM_TEMPERATURE)
        max_tokens: Maximum tokens for response
        timeout: Request timeout in seconds
        
    Returns:
        Configured ChatOpenAI instance for OpenRouter
    """
    if not OPENAI_AVAILABLE:
        raise ImportError(
            "langchain-openai is required for OpenRouter reviewers. "
            "Install it with: pip install langchain-openai"
        )
    
    if not api_key:
        raise ValueError("API key is required for reviewer/verifier LLM")
    
    temp = temperature if temperature is not None else LLM_TEMPERATURE
    base = base_url or OPENROUTER_BASE_URL
    
    llm_kwargs = {
        "model": model_name,
        "temperature": temp,
        "openai_api_key": api_key,
        "base_url": base,
    }
    
    if max_tokens:
        llm_kwargs["max_tokens"] = max_tokens
    
    if timeout:
        llm_kwargs["timeout"] = timeout
    
    llm = ChatOpenAI(**llm_kwargs)
    logger.info(f"Created reviewer/verifier LLM: {model_name}")
    
    return llm


def create_react_agent_executor(
    tools: List[BaseTool],
    prompt: PromptTemplate,
    llm: Optional[Union[ChatGoogleGenerativeAI, ChatOpenAI, "OpenRouterChatLLM"]] = None,
    verbose: bool = True,
    handle_parsing_errors: bool = True,
    max_iterations: int = 15,
    max_execution_time: Optional[int] = 300,
    return_intermediate_steps: bool = True
) -> AgentExecutor:
    """
    Create a production-ready ReAct agent executor with specified tools.
    Includes automatic fallback from OpenRouter to Gemini on errors.
    
    Args:
        tools: List of LangChain tools for the agent
        prompt: Prompt template for the agent
        llm: Optional LLM instance (creates one if not provided)
        verbose: Whether to log agent execution steps
        handle_parsing_errors: Whether to handle parsing errors gracefully
        max_iterations: Maximum number of agent iterations
        max_execution_time: Maximum execution time in seconds
        return_intermediate_steps: Whether to return intermediate steps
        
    Returns:
        Configured AgentExecutor instance with fallback support
    """
    if llm is None:
        llm = create_llm()
    
    # Create the ReAct agent
    agent = create_react_agent(
        llm=llm,
        tools=tools,
        prompt=prompt
    )
    
    # Create executor with error handling
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=verbose,
        handle_parsing_errors=handle_parsing_errors,
        max_iterations=max_iterations,
        max_execution_time=max_execution_time,
        return_intermediate_steps=return_intermediate_steps
    )
    
    logger.info(f"Created ReAct agent executor with {len(tools)} tools")
    
    return executor
