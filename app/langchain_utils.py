"""Helper utilities for LangChain integration."""
import logging
from typing import List, Optional, Any, Dict, Union
from langchain.tools import BaseTool
from langchain.agents import create_react_agent, AgentExecutor
from langchain.prompts import PromptTemplate
from app.config import (
    GEMINI_API_KEY,
    OPENAI_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TEMPERATURE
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
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("langchain-openai not installed. OpenAI support unavailable.")


def create_llm(
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = 30,
    provider: Optional[str] = None
) -> Union[ChatGoogleGenerativeAI, ChatOpenAI]:
    """
    Create and configure LLM instance (Gemini by default, OpenAI optional).
    
    Args:
        model: Model name (defaults to config)
        temperature: Temperature setting (defaults to config)
        max_tokens: Maximum tokens for response (max_output_tokens for Gemini)
        timeout: Request timeout in seconds
        provider: LLM provider ("gemini" or "openai"). Defaults to config.
        
    Returns:
        Configured LLM instance (ChatGoogleGenerativeAI or ChatOpenAI)
    """
    provider = provider or LLM_PROVIDER
    model_name = model or LLM_MODEL
    temp = temperature if temperature is not None else LLM_TEMPERATURE
    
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
    
    # Fallback to OpenAI
    if provider == "openai" or (provider == "gemini" and not GEMINI_API_KEY):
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


def create_react_agent_executor(
    tools: List[BaseTool],
    prompt: PromptTemplate,
    llm: Optional[Union[ChatGoogleGenerativeAI, ChatOpenAI]] = None,
    verbose: bool = True,
    handle_parsing_errors: bool = True,
    max_iterations: int = 15,
    max_execution_time: Optional[int] = 300,
    return_intermediate_steps: bool = True
) -> AgentExecutor:
    """
    Create a production-ready ReAct agent executor with specified tools.
    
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
        Configured AgentExecutor instance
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
