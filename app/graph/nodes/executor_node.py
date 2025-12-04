"""Executor node: runs the selected agent with appropriate tools."""
import logging
from datetime import datetime
from app.graph.state_schemas import ClaimState
from app.agents import car_agent, health_agent

logger = logging.getLogger(__name__)


def execute(state: ClaimState) -> ClaimState:
    """
    Execute the selected agent.
    
    The agent will use ReAct to:
    - Analyze claim data
    - Use tools to gather information
    - Provide reasoning and estimate
    """
    logger.info(f"Executing agent for claim {state['claim_id']}")
    
    selected_agent = state.get("selected_agent")
    
    try:
        # Run appropriate agent
        if selected_agent == "car_agent":
            result = car_agent.run_car_agent(state)
        elif selected_agent == "health_agent":
            result = health_agent.run_health_agent(state)
        else:
            raise ValueError(f"Unknown agent: {selected_agent}")
        
        # Store agent output
        state["agent_output"] = result
        state["agent_reasoning"] = result.get("reasoning", "")
        state["estimated_amount"] = result.get("estimated_amount", 0.0)
        
        # Add trace
        state["traces"].append({
            "node": "executor_node",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent": selected_agent,
            "action": "Agent execution completed",
            "estimated_amount": state["estimated_amount"]
        })
        
        logger.info(f"Agent execution completed for claim {state['claim_id']}")
        
    except Exception as e:
        logger.error(f"Error in agent execution: {e}", exc_info=True)
        state["agent_output"] = {"error": str(e)}
        state["agent_reasoning"] = f"Error: {str(e)}"
        state["estimated_amount"] = 0.0
    
    return state
