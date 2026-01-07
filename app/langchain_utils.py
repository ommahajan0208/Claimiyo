"""Helper utilities for LangChain integration."""
import logging
from typing import List, Optional, Any, Dict, Union
from langchain.tools import BaseTool
from langchain.agents import create_react_agent, AgentExecutor
from langchain.prompts import PromptTemplate
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from app.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    HUGGINGFACE_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TEMPERATURE
)

logger = logging.getLogger(__name__)

# Import HuggingFace InferenceClient
try:
    from huggingface_hub import InferenceClient
    HUGGINGFACE_AVAILABLE = True
except ImportError:
    HUGGINGFACE_AVAILABLE = False
    logger.warning("huggingface_hub not installed. HuggingFace support unavailable.")

# Import OpenRouter/OpenAI for fallback
try:
    from langchain_openai import ChatOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("langchain-openai not installed. OpenRouter fallback unavailable.")


class HuggingFaceChatLLM(BaseChatModel):
    """
    Custom LangChain LLM wrapper for HuggingFace InferenceClient.
    Extends BaseChatModel to support HuggingFace's chat completions API.
    """
    
    def __init__(
        self,
        model: str,
        api_key: str,
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None,
        **kwargs
    ):
        """
        Initialize HuggingFace LLM.
        
        Args:
            model: Model name (e.g., "deepseek-ai/DeepSeek-V3.2:novita")
            api_key: HuggingFace API key
            temperature: Temperature setting
            max_tokens: Maximum tokens for response
            timeout: Request timeout in seconds
        """
        super().__init__(**kwargs)
        self.model = model
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self._client: Optional[InferenceClient] = None
        
        # Initialize client
        if HUGGINGFACE_AVAILABLE and api_key:
            try:
                self._client = InferenceClient(api_key=api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize HuggingFace client: {e}")
                self._client = None
        else:
            self._client = None
    
    @property
    def _llm_type(self) -> str:
        """Return type of LLM."""
        return "huggingface"
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any
    ) -> ChatResult:
        """
        Generate chat response from HuggingFace.
        
        Args:
            messages: List of LangChain messages
            stop: Optional list of stop sequences
            run_manager: Optional run manager
            **kwargs: Additional arguments
            
        Returns:
            ChatResult with generated message
        """
        if not self._client:
            raise ValueError("HuggingFace client not initialized. Check API key.")
        
        # Convert LangChain messages to HuggingFace format
        hf_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                hf_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                hf_messages.append({"role": "assistant", "content": msg.content})
            else:
                # Default to user role for other message types
                hf_messages.append({"role": "user", "content": str(msg.content)})
        
        # Prepare parameters
        params = {
            "model": self.model,
            "messages": hf_messages,
            "temperature": self.temperature,
        }
        
        if self.max_tokens:
            params["max_tokens"] = self.max_tokens
        
        try:
            # Call HuggingFace API
            completion = self._client.chat.completions.create(**params)
            
            # Extract response
            response_content = completion.choices[0].message.content
            
            # Create LangChain message and result
            message = AIMessage(content=response_content)
            generation = ChatGeneration(message=message)
            
            return ChatResult(generations=[generation])
            
        except Exception as e:
            logger.error(f"HuggingFace API call failed: {e}")
            raise
    
    def _stream(self, messages: List[BaseMessage], stop: Optional[List[str]] = None, run_manager: Optional[Any] = None, **kwargs: Any):
        """Streaming not implemented yet."""
        raise NotImplementedError("Streaming not supported for HuggingFaceChatLLM")


def create_llm(
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = 30,
    provider: Optional[str] = None
) -> Union["HuggingFaceChatLLM", ChatOpenAI]:
    """
    Create and configure LLM instance (HuggingFace primary, OpenRouter fallback).
    
    Args:
        model: Model name (defaults to config)
        temperature: Temperature setting (defaults to config)
        max_tokens: Maximum tokens for response
        timeout: Request timeout in seconds
        provider: LLM provider ("huggingface" or "openrouter"). Defaults to config.
        
    Returns:
        Configured LLM instance (HuggingFaceChatLLM or ChatOpenAI for OpenRouter)
    """
    provider = provider or LLM_PROVIDER
    model_name = model or LLM_MODEL
    temp = temperature if temperature is not None else LLM_TEMPERATURE
    
    # Try HuggingFace first (primary)
    if provider == "huggingface":
        if not HUGGINGFACE_AVAILABLE:
            logger.warning("huggingface_hub not available. Falling back to OpenRouter.")
            provider = "openrouter"
        elif not HUGGINGFACE_API_KEY:
            logger.warning("HUGGINGFACE_API_KEY not configured. Falling back to OpenRouter.")
            provider = "openrouter"
        else:
            try:
                # Create HuggingFace LLM
                llm = HuggingFaceChatLLM(
                    model=model_name,
                    api_key=HUGGINGFACE_API_KEY,
                    temperature=temp,
                    max_tokens=max_tokens,
                    timeout=timeout
                )
                logger.info(f"Created HuggingFace LLM: {model_name}")
                return llm
                
            except Exception as e:
                logger.warning(f"Failed to create HuggingFace LLM: {e}. Falling back to OpenRouter.")
                provider = "openrouter"
    
    # Fallback to OpenRouter
    if provider == "openrouter":
        if not OPENAI_AVAILABLE:
            raise ImportError(
                "langchain-openai is required for OpenRouter fallback. "
                "Install it with: pip install langchain-openai"
            )
        
        if not OPENROUTER_API_KEY:
            raise ValueError(
                "OPENROUTER_API_KEY is required when using OpenRouter provider. "
                "HuggingFace failed and no OpenRouter fallback available."
            )
        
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
            
            llm = ChatOpenAI(**llm_kwargs)
            logger.info(f"Created OpenRouter LLM (fallback): {model_name}")
            return llm
            
        except Exception as e:
            logger.error(f"Failed to create OpenRouter LLM: {e}")
            raise ValueError(
                f"Both HuggingFace and OpenRouter failed. "
                f"HuggingFace error: {str(e) if 'HuggingFace' in str(e) else 'Unknown'}, "
                f"OpenRouter error: {e}"
            )
    
    raise ValueError(f"Unsupported LLM provider: {provider}. Use 'huggingface' or 'openrouter'.")


def create_reviewer_llm(
    model_name: str,
    api_key: str,
    fallback_api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = None
) -> Union["HuggingFaceChatLLM", ChatOpenAI]:
    """
    Create an LLM instance for reviewers/verifiers with HuggingFace primary and OpenRouter fallback.
    
    This function creates a HuggingFace LLM instance using a specific API key,
    with automatic fallback to OpenRouter if HuggingFace fails.
    
    Args:
        model_name: Model name (e.g., "deepseek-ai/DeepSeek-V3.2:novita" for HF, or OpenRouter model)
        api_key: HuggingFace API key to use (primary)
        fallback_api_key: OpenRouter API key for fallback (optional, defaults to OPENROUTER_API_KEY)
        base_url: Base URL for OpenRouter (defaults to OPENROUTER_BASE_URL)
        temperature: Temperature setting (defaults to LLM_TEMPERATURE)
        max_tokens: Maximum tokens for response
        timeout: Request timeout in seconds
        
    Returns:
        Configured LLM instance (HuggingFaceChatLLM or ChatOpenAI for OpenRouter fallback)
    """
    if not api_key:
        raise ValueError("API key is required for reviewer/verifier LLM")
    
    temp = temperature if temperature is not None else LLM_TEMPERATURE
    
    # Try HuggingFace first (primary)
    if HUGGINGFACE_AVAILABLE and api_key:
        try:
            llm = HuggingFaceChatLLM(
                model=model_name,
                api_key=api_key,
                temperature=temp,
                max_tokens=max_tokens,
                timeout=timeout
            )
            logger.info(f"Created reviewer/verifier HuggingFace LLM: {model_name}")
            return llm
            
        except Exception as e:
            logger.warning(f"Failed to create HuggingFace reviewer LLM: {e}. Falling back to OpenRouter.")
            # Fall through to OpenRouter fallback
    
    # Fallback to OpenRouter
    if not OPENAI_AVAILABLE:
        raise ImportError(
            "langchain-openai is required for OpenRouter fallback. "
            "Install it with: pip install langchain-openai"
        )
    
    fallback_key = fallback_api_key or OPENROUTER_API_KEY
    if not fallback_key:
        raise ValueError(
            "OpenRouter fallback API key is required when HuggingFace fails. "
            "Provide fallback_api_key or set OPENROUTER_API_KEY."
        )
    
    base = base_url or OPENROUTER_BASE_URL
    
    llm_kwargs = {
        "model": model_name,
        "temperature": temp,
        "openai_api_key": fallback_key,
        "base_url": base,
    }
    
    if max_tokens:
        llm_kwargs["max_tokens"] = max_tokens
    
    if timeout:
        llm_kwargs["timeout"] = timeout
    
    llm = ChatOpenAI(**llm_kwargs)
    logger.info(f"Created reviewer/verifier OpenRouter LLM (fallback): {model_name}")
    
    return llm


def create_react_agent_executor(
    tools: List[BaseTool],
    prompt: PromptTemplate,
    llm: Optional[Union["HuggingFaceChatLLM", ChatOpenAI]] = None,
    verbose: bool = True,
    handle_parsing_errors: bool = True,
    max_iterations: int = 15,
    max_execution_time: Optional[int] = 300,
    return_intermediate_steps: bool = True
) -> AgentExecutor:
    """
    Create a production-ready ReAct agent executor with specified tools.
    Includes automatic fallback from HuggingFace to OpenRouter on errors.
    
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
