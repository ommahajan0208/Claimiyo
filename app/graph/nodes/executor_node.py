"""Executor node: runs the selected agent with LangChain ReAct agents."""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from app.graph.state_schemas import ClaimState
from app.agents import car_agent, health_agent

logger = logging.getLogger(__name__)


def execute(state: ClaimState) -> ClaimState:
    """
    Execute the selected agent using LangChain ReAct pattern.
    
    The agent will use ReAct to:
    - Analyze claim data
    - Use tools to gather information
    - Make APPROVE/REJECT decisions with reasoning
    - Capture intermediate steps for traceability
    
    Args:
        state: Current claim state
        
    Returns:
        Updated state with agent output and decision
    """
    claim_id = state.get("claim_id", "unknown")
    selected_agent = state.get("selected_agent")
    
    logger.info(f"Executing {selected_agent} for claim {claim_id}")
    
    if not selected_agent:
        error_msg = "No agent selected in state"
        logger.error(f"Executor node error for claim {claim_id}: {error_msg}")
        return _handle_execution_error(state, error_msg)
    
    try:
        # Run appropriate agent
        logger.info(f"Invoking {selected_agent} for claim {claim_id}")
        
        if selected_agent == "car_agent":
            agent_output = car_agent.run_car_agent(state)
        elif selected_agent == "health_agent":
            agent_output = health_agent.run_health_agent(state)
        else:
            raise ValueError(f"Unknown agent: {selected_agent}")
        
        # Store agent output in state
        state["agent_output"] = agent_output
        state["agent_reasoning"] = agent_output.get("reasoning", "")
        state["estimated_amount"] = agent_output.get("estimated_amount", 0.0)
        
        # Store intermediate steps for traceability (if not already in state)
        intermediate_steps = agent_output.get("intermediate_steps", [])
        # Initialize intermediate_steps if it doesn't exist or is None
        if state.get("intermediate_steps") is None:
            state["intermediate_steps"] = []
        # Extend with new steps if any
        if intermediate_steps:
            state["intermediate_steps"].extend(intermediate_steps)
        
        # Extract decision for logging
        decision = agent_output.get("decision", "UNKNOWN")
        confidence_score = agent_output.get("confidence_score", 0.0)
        tools_used = agent_output.get("tools_used", [])
        
        # Add trace entry
        state["traces"].append({
            "node": "executor_node",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent": selected_agent,
            "action": "Agent execution completed",
            "decision": decision,
            "estimated_amount": state["estimated_amount"],
            "confidence_score": confidence_score,
            "tools_used": tools_used,
            "intermediate_steps_count": len(intermediate_steps),
            "status": "success"
        })
        
        logger.info(
            f"Agent execution completed for claim {claim_id}: "
            f"Agent={selected_agent}, "
            f"Decision={decision}, "
            f"Amount=${state['estimated_amount']:.2f}, "
            f"Confidence={confidence_score:.2f}, "
            f"Tools used={len(tools_used)}, "
            f"Intermediate steps={len(intermediate_steps)}"
        )
        
        # Log any errors or warnings from agent output
        if agent_output.get("error"):
            logger.warning(
                f"Agent execution completed with error for claim {claim_id}: "
                f"{agent_output.get('error')}"
            )
        
        if agent_output.get("parsing_error"):
            logger.warning(
                f"Agent output parsing issue for claim {claim_id}: "
                f"{agent_output.get('parsing_error')}"
            )
        
        if agent_output.get("requires_review"):
            logger.info(
                f"Claim {claim_id} requires manual review based on agent decision"
            )
        
        return state
        
    except Exception as e:
        error_msg = f"Error in agent execution: {str(e)}"
        logger.error(
            f"Executor node error for claim {claim_id}: {error_msg}",
            exc_info=True
        )
        return _handle_execution_error(state, error_msg, selected_agent)


def _handle_execution_error(
    state: ClaimState,
    error_msg: str,
    agent_type: Optional[str] = None
) -> ClaimState:
    """
    Handle execution errors and update state accordingly.
    
    This function logs the error comprehensively and sets appropriate
    error state in the claim workflow.
    
    Args:
        state: Current claim state
        error_msg: Error message
        agent_type: Type of agent that failed (for logging)
        
    Returns:
        Updated state with error information
    """
    claim_id = state.get("claim_id", "unknown")
    
    logger.error(
        f"Handling execution error for claim {claim_id}, agent={agent_type}: {error_msg}",
        exc_info=True
    )
    
    # Set error state
    state["agent_output"] = {
        "decision": "REJECT",
        "reasoning": f"Error during agent execution: {error_msg}. Claim requires manual review.",
        "estimated_amount": 0.0,
        "confidence_score": 0.0,
        "key_factors": [f"Execution error: {error_msg}"],
        "tools_used": [],
        "intermediate_steps": [],
        "error": error_msg,
        "requires_review": True
    }
    state["agent_reasoning"] = f"Error: {error_msg}"
    state["estimated_amount"] = 0.0
    
    # Add error trace
    state["traces"].append({
        "node": "executor_node",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "agent": agent_type or "unknown",
        "action": "Agent execution failed",
        "error": error_msg,
        "status": "error",
        "requires_review": True
    })
    
    logger.info(
        f"Error state set for claim {claim_id}. Claim marked for manual review."
    )
    
    return state
