"""Helper utilities for LangChain integration - HuggingFace, OpenRouter, and Ollama providers."""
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
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    HUGGINGFACE_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TEMPERATURE
)

logger = logging.getLogger(__name__)

# Import HuggingFace Hub and OpenAI
from huggingface_hub import InferenceClient
from langchain_openai import ChatOpenAI

try:
    # Compatible with langchain==0.1.x / langchain-community==0.0.x
    from langchain_community.chat_models import ChatOllama
except ImportError:
    try:
        # Optional support for newer LangChain stacks.
        from langchain_ollama import ChatOllama
    except ImportError:
        ChatOllama = None


def _normalize_openrouter_model_name(model_name: str) -> str:
    """Normalize common model-id aliases to OpenRouter canonical names."""
    if not model_name:
        return model_name

    canonical_map = {
        "qwen/qwen2.5-72b-instruct": "qwen/qwen-2.5-72b-instruct",
        "qwen/qwen2.5-32b-instruct": "qwen/qwen-2.5-32b-instruct",
        "qwen/qwen2.5-14b-instruct": "qwen/qwen-2.5-14b-instruct",
        "qwen/qwen2.5-7b-instruct": "qwen/qwen-2.5-7b-instruct",
        "deepseek-ai/deepseek-r1-distill-llama-70b": "deepseek/deepseek-r1-distill-llama-70b",
    }

    normalized = model_name.strip()
    return canonical_map.get(normalized.lower(), normalized)


def _build_ollama_kwargs(
    model_name: str,
    temperature: float,
    max_tokens: Optional[int] = None,
    timeout: Optional[int] = None,
) -> Dict[str, Any]:
    """Build kwargs for ChatOllama, mapping generic options to Ollama-compatible fields."""
    kwargs: Dict[str, Any] = {
        "base_url": OLLAMA_BASE_URL,
        "model": model_name.strip(),
        "temperature": temperature,
    }

    if timeout:
        kwargs["timeout"] = timeout

    if max_tokens:
        kwargs["num_predict"] = max_tokens

    return kwargs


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
) -> Union[HuggingFaceLLM, ChatOpenAI, Any]:
    """
    Create and configure LLM instance for configured provider.
    
    Args:
        model: Model name (defaults to config)
        temperature: Temperature setting (defaults to config)
        max_tokens: Maximum tokens for response
        timeout: Request timeout in seconds
        provider: LLM provider ("huggingface", "openrouter", or "ollama"). Defaults to config.
        
    Returns:
        Configured LLM instance
    """
    provider = (provider or LLM_PROVIDER).lower()
    model_name = model or (OLLAMA_MODEL if provider == "ollama" else LLM_MODEL)
    temp = temperature if temperature is not None else LLM_TEMPERATURE

    if provider == "ollama":
        if ChatOllama is None:
            raise ValueError(
                "LLM_PROVIDER=ollama but ChatOllama is unavailable. "
                "Install a compatible package: langchain-community (0.0.x) or langchain-ollama (newer stack)."
            )

        ollama_kwargs = _build_ollama_kwargs(
            model_name=model_name,
            temperature=temp,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        logger.info(f"Creating Ollama LLM: {model_name}")
        return ChatOllama(**ollama_kwargs)
    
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
    timeout: Optional[int] = 60,
    provider: Optional[str] = None,
) -> Union[HuggingFaceLLM, ChatOpenAI, Any]:
    """
    Create LLM instances for reviewers and verifiers with fallback support.
    
    Args:
        model_name: Model name for reviewers
        api_key: Primary API key (HuggingFace or OpenRouter)
        fallback_api_key: Fallback API key (typically OpenRouter)
        temperature: Temperature setting
        max_tokens: Maximum tokens for response  
        timeout: Request timeout in seconds
        provider: LLM provider override. Defaults to app-level LLM_PROVIDER.
        
    Returns:
        Configured LLM instance
    """
    active_provider = (provider or LLM_PROVIDER).lower()

    if active_provider == "ollama":
        if ChatOllama is None:
            raise ValueError(
                "LLM_PROVIDER=ollama but ChatOllama is unavailable. "
                "Install a compatible package: langchain-community (0.0.x) or langchain-ollama (newer stack)."
            )

        target_model = model_name or OLLAMA_MODEL
        ollama_kwargs = _build_ollama_kwargs(
            model_name=target_model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        logger.info(f"Creating Ollama reviewer/verifier LLM: {target_model}")
        return ChatOllama(**ollama_kwargs)

    def _is_hf_key(key: Optional[str]) -> bool:
        return bool(key and key.startswith("hf_"))

    # Prefer OpenRouter-compatible keys for reviewer/verifier models.
    # This avoids accidentally sending HuggingFace tokens to OpenRouter.
    openrouter_key_candidates = [api_key, fallback_api_key, OPENROUTER_API_KEY]
    final_openrouter_key = next(
        (k for k in openrouter_key_candidates if k and not _is_hf_key(k)),
        None,
    )

    normalized_model_name = _normalize_openrouter_model_name(model_name)

    if final_openrouter_key:
        llm_kwargs = {
            "model": normalized_model_name,
            "temperature": temperature,
            "openai_api_key": final_openrouter_key,
            "base_url": OPENROUTER_BASE_URL,
        }

        if max_tokens:
            llm_kwargs["max_tokens"] = max_tokens

        if timeout:
            llm_kwargs["timeout"] = timeout

        llm = ChatOpenAI(**llm_kwargs)
        logger.info(f"Created reviewer/verifier LLM: {normalized_model_name}")
        return llm

    # Fallback to HuggingFace only when a HF key is actually available.
    hf_key_candidates = [api_key, fallback_api_key, HUGGINGFACE_API_KEY]
    final_hf_key = next((k for k in hf_key_candidates if _is_hf_key(k)), None)

    if final_hf_key:
        logger.info(f"Creating HuggingFace reviewer LLM: {model_name}")
        return HuggingFaceLLM(
            repo_id=model_name,
            huggingface_api_token=final_hf_key,
            temperature=temperature,
            max_tokens=max_tokens or 2000,
        )

    raise ValueError("No valid API keys available for reviewer LLM")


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
    
    parsing_error_handler: Union[bool, str]
    if handle_parsing_errors is True:
        parsing_error_handler = (
            "Invalid Format. Respond briefly and use EXACTLY this schema in plain text: "
            "Thought: ...\\nAction: one tool name\\nAction Input: valid input\\n"
            "or finalize with Final Answer: <valid JSON object>."
        )
    else:
        parsing_error_handler = handle_parsing_errors

    # Create executor with error handling
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=verbose,
        handle_parsing_errors=parsing_error_handler,
        max_iterations=max_iterations,
        max_execution_time=max_execution_time,
        return_intermediate_steps=return_intermediate_steps
    )
    
    logger.info(f"Created ReAct agent executor with {len(tools)} tools")
    
    return executor