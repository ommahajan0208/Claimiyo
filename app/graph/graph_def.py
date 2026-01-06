"""LangGraph workflow definition."""
import logging
from langgraph.graph import StateGraph, END
from app.graph.state_schemas import ClaimState
from app.graph.nodes import (
    planner_node,
    executor_node,
    verifier_node,
    output_validation_node
)

logger = logging.getLogger(__name__)


def create_workflow() -> StateGraph:
    """
    Create and compile the LangGraph workflow for claim processing.
    
    Workflow:
        START -> Planner -> Executor -> Verifier -> Output Validation -> END
    """
    # Create graph
    workflow = StateGraph(ClaimState)
    
    # Add nodes
    workflow.add_node("planner", planner_node.plan)
    workflow.add_node("executor", executor_node.execute)
    workflow.add_node("verifier", verifier_node.verify)
    workflow.add_node("output_validation", output_validation_node.validate_output)
    
    # Define edges
    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "executor")
    workflow.add_edge("executor", "verifier")
    workflow.add_edge("verifier", "output_validation")
    workflow.add_edge("output_validation", END)
    
    # Compile and return
    return workflow.compile()
