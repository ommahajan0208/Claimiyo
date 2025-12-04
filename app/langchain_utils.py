"""Helper utilities for LangChain integration."""
import logging
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from app.config import OPENAI_API_KEY, LLM_MODEL, LLM_TEMPERATURE

logger = logging.getLogger(__name__)


def create_llm():
    """
    Create and configure LLM instance.
    
    Returns:
        Configured ChatOpenAI instance
    """
    if not OPENAI_API_KEY:
        logger.warning("OpenAI API key not configured")
    
    llm = ChatOpenAI(
        model=LLM_MODEL,
        temperature=LLM_TEMPERATURE,
        openai_api_key=OPENAI_API_KEY
    )
    
    return llm


def create_react_agent(tools, llm=None):
    """
    Create a ReAct agent with specified tools.
    
    Args:
        tools: List of tools for the agent
        llm: Optional LLM instance (creates one if not provided)
        
    Returns:
        Configured agent
        
    Note:
        This is a simplified version. In production, use:
        - langchain.agents.create_react_agent
        - Custom prompts for domain-specific instructions
        - Memory for multi-turn conversations
    """
    if llm is None:
        llm = create_llm()
    
    # Simplified agent creation
    # In production, use proper agent creation with:
    # from langchain.agents import create_react_agent, AgentExecutor
    
    return {
        "llm": llm,
        "tools": tools
    }


# Example tool decorator usage
@tool
def example_tool(query: str) -> str:
    """Example tool that the LLM can use."""
    return f"Processed: {query}"
