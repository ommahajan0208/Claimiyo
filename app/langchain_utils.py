"""Helper utilities for LangChain integration - HuggingFace Hub + OpenRouter fallback."""
import logging
from typing import List, Optional, Any, Dict, Union
from langchain.tools import BaseTool
from langchain.agents import create_react_agent, AgentExecutor
from langchain.prompts import PromptTemplate
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field
from app.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    HUGGINGFACE_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TEMPERATURE
)

logger = logging.getLogger(__name__)

# Import HuggingFace Hub and OpenAI
from huggingface_hub import InferenceClient
from langchain_openai import ChatOpenAI


class HuggingFaceLLM(BaseChatModel):
    """Custom LangChain wrapper for HuggingFace InferenceClient."""
    
    client: Any = Field(default=None, exclude=True)
    repo_id: str = Field(...)
    huggingface_api_token: str = Field(...)
    temperature: float = Field(default=0.0)
    max_tokens: Optional[int] = Field(default=2000)
    
    def __init__(self, **data):
        super().__init__(**data)
        self.client = InferenceClient(
            model=self.repo_id,
            token=self.huggingface_api_token
        )
    
    @property
    def _llm_type(self) -> str:
        return "huggingface"
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        # Convert messages to HuggingFace format
        hf_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                hf_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                hf_messages.append({"role": "assistant", "content": msg.content})
            elif isinstance(msg, SystemMessage):
                hf_messages.append({"role": "system", "content": msg.content})
            else:
                hf_messages.append({"role": "user", "content": str(msg.content)})
        
        try:
            response = self.client.chat_completion(
                messages=hf_messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=False
            )
            
            content = response.choices[0].message.content
            message = AIMessage(content=content)
            generation = ChatGeneration(message=message)
            
            return ChatResult(generations=[generation])
            
        except Exception as e:
            logger.error(f"HuggingFace API call failed: {e}")
            raise


def create_llm(
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = 30,
    provider: Optional[str] = None
) -> Union[HuggingFaceLLM, ChatOpenAI]:
    """
    Create and configure LLM instance (HuggingFace primary, OpenRouter fallback).
    
    Args:
        model: Model name (defaults to config)
        temperature: Temperature setting (defaults to config)
        max_tokens: Maximum tokens for response
        timeout: Request timeout in seconds
        provider: LLM provider ("huggingface" or "openrouter"). Defaults to config.
        
    Returns:
        Configured LLM instance (HuggingFaceLLM or ChatOpenAI)
    """
    provider = provider or LLM_PROVIDER
    model_name = model or LLM_MODEL
    temp = temperature if temperature is not None else LLM_TEMPERATURE
    
    # Try HuggingFace first (primary)
    if provider == "huggingface":
        if not HUGGINGFACE_API_KEY:
            logger.warning("HUGGINGFACE_API_KEY not found, falling back to OpenRouter")
        else:
            try:
                logger.info(f"Creating HuggingFace LLM: {model_name}")
                llm = HuggingFaceLLM(
                    repo_id=model_name,
                    huggingface_api_token=HUGGINGFACE_API_KEY,
                    temperature=temp,
                    max_tokens=max_tokens
                )
                return llm
            except Exception as e:
                logger.warning(f"HuggingFace LLM creation failed: {e}, falling back to OpenRouter")
    
    # OpenRouter fallback
    if not OPENROUTER_API_KEY:
        raise ValueError("No valid API keys available (HuggingFace and OpenRouter both missing/failed)")
    
    logger.info(f"Creating OpenRouter LLM: {model_name}")
    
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
    
    llm = ChatOpenAI(**llm_kwargs)
    logger.info(f"Created OpenRouter LLM: {model_name}")
    
    return llm


def create_reviewer_llm(
    model_name: str = "gpt-3.5-turbo",
    api_key: Optional[str] = None,
    fallback_api_key: Optional[str] = None,
    temperature: float = 0.0,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = 60
) -> Union[HuggingFaceLLM, ChatOpenAI]:
    """
    Create LLM instances for reviewers and verifiers with fallback support.
    
    Args:
        model_name: Model name for reviewers
        api_key: Primary API key (HuggingFace or OpenRouter)
        fallback_api_key: Fallback API key (typically OpenRouter)
        temperature: Temperature setting
        max_tokens: Maximum tokens for response  
        timeout: Request timeout in seconds
        
    Returns:
        Configured LLM instance (HuggingFace or ChatOpenAI)
    """
    # Try primary API key first
    if api_key:
        try:
            # If primary is HuggingFace, create HuggingFace LLM
            if api_key == HUGGINGFACE_API_KEY or not fallback_api_key:
                logger.info(f"Creating HuggingFace reviewer LLM: {model_name}")
                return HuggingFaceLLM(
                    repo_id=model_name,
                    huggingface_api_token=api_key,
                    temperature=temperature,
                    max_tokens=max_tokens or 2000
                )
        except Exception as e:
            logger.warning(f"Failed to create HuggingFace reviewer LLM, using fallback: {e}")
    
    # Use fallback (OpenRouter) or default
    final_api_key = fallback_api_key or OPENROUTER_API_KEY
    if not final_api_key:
        raise ValueError("No API keys available for reviewer LLM")
    
    final_base_url = OPENROUTER_BASE_URL
    
    llm_kwargs = {
        "model": model_name,
        "temperature": temperature,
        "openai_api_key": final_api_key,
        "base_url": final_base_url,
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
    llm: Optional[ChatOpenAI] = None,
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