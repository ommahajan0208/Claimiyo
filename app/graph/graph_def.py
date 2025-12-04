"""LangGraph workflow definition."""
import logging
from langgraph.graph import StateGraph, END
from app.graph.state_schemas import ClaimState
from app.graph.nodes import (
    ingest_node,
    planner_node,
    executor_node,
    verifier_node,
    decision_node
)

logger = logging.getLogger(__name__)


def create_workflow() -> StateGraph:
    """
    Create and compile the LangGraph workflow for claim processing.
    
    Workflow:
        START -> Ingest -> Planner -> Executor -> Verifier -> Decision -> END
    """
    # Create graph
    workflow = StateGraph(ClaimState)
    
    # Add nodes
    workflow.add_node("ingest", ingest_node.ingest)
    workflow.add_node("planner", planner_node.plan)
    workflow.add_node("executor", executor_node.execute)
    workflow.add_node("verifier", verifier_node.verify)
    workflow.add_node("decision", decision_node.decide)
    
    # Define edges
    workflow.set_entry_point("ingest")
    workflow.add_edge("ingest", "planner")
    workflow.add_edge("planner", "executor")
    workflow.add_edge("executor", "verifier")
    workflow.add_edge("verifier", "decision")
    workflow.add_edge("decision", END)
    
    # Compile and return
    return workflow.compile()
