"""Car insurance agent using LangChain ReAct pattern."""
import logging
import json
from typing import Dict, Any, List, Optional
from app.graph.state_schemas import ClaimState
from app.langchain_utils import create_llm, create_react_agent_executor
from app.tools.langchain_tools import get_car_agent_tools
from app.agents.prompts import get_car_agent_prompt
from app.config import (
    AGENT_MAX_ITERATIONS,
    AGENT_MAX_EXECUTION_TIME,
    AGENT_MAX_TOKENS,
    AGENT_TIMEOUT,
    AGENT_VERBOSE
)

logger = logging.getLogger(__name__)


def run_car_agent(state: ClaimState) -> Dict[str, Any]:
    """
    Run car insurance agent using LangChain ReAct pattern to assess vehicle damage claim.
    
    The agent will:
    1. Use tools to classify damage, extract text, check policy, and estimate costs
    2. Make APPROVE/REJECT decision with reasoning
    3. Return structured output with decision, reasoning, and intermediate steps
    
    Args:
        state: Current claim state with claim information
        
    Returns:
        Dictionary with:
        - decision: "APPROVE" or "REJECT"
        - reasoning: Explanation of the decision
        - estimated_amount: Estimated repair cost
        - confidence_score: Confidence in the decision (0.0 to 1.0)
        - key_factors: List of factors that influenced the decision
        - tools_used: List of tools used during execution
        - intermediate_steps: List of agent execution steps for traceability
        - error: Error message if execution failed
    """
    claim_id = state.get("claim_id", "unknown")
    logger.info(f"Running car agent (ReAct) for claim {claim_id}")
    
    try:
        # Get tools and prompt for car agent
        tools = get_car_agent_tools()
        prompt = get_car_agent_prompt()
        
        # Create LLM with deterministic settings for consistent decisions
        llm = create_llm(
            temperature=0.0,

            max_tokens=AGENT_MAX_TOKENS,
            timeout=AGENT_TIMEOUT
        )
        
        # Create ReAct agent executor
        executor = create_react_agent_executor(
            tools=tools,
            prompt=prompt,
            llm=llm,
            verbose=AGENT_VERBOSE,
            handle_parsing_errors=True,
            max_iterations=AGENT_MAX_ITERATIONS,
            max_execution_time=AGENT_MAX_EXECUTION_TIME,
            return_intermediate_steps=True
        )
        
        # Prepare input for the agent as a formatted string
        claim_data_str = json.dumps(state.get("claim_data", {}), indent=2)
        input_text = f"""Policy Number: {state.get('policy_number', '')}
Description: {state.get('description', '')}
Image Path: {state.get('image_path', 'N/A')}
Claim Data:
{claim_data_str}

Your analysis process should:
1. First, classify the vehicle damage from the image (if available) using classify_vehicle_damage
2. Extract any text from documents using extract_text_from_image
3. Retrieve policy information using get_policy_information
4. Estimate repair costs using estimate_repair_cost
5. Analyze all information and make a decision

Decision Criteria:
- APPROVE if: damage is legitimate, within policy coverage, repair cost is reasonable
- REJECT if: damage is not covered, exceeds policy limits, or shows signs of fraud
- Be conservative - when in doubt, flag for review"""
        
        input_data = {"input": input_text}
        
        logger.info(f"Invoking car agent executor for claim {claim_id}")
        
        # Execute the agent
        result = executor.invoke(input_data)
        
        # Parse the output
        agent_output = _parse_agent_output(result, claim_id)
        
        # Extract intermediate steps for traceability
        intermediate_steps = _extract_intermediate_steps(result.get("intermediate_steps", []))
        agent_output["intermediate_steps"] = intermediate_steps
        
        # Extract tools used
        tools_used = _extract_tools_used(result.get("intermediate_steps", []))
        agent_output["tools_used"] = tools_used
        
        logger.info(
            f"Car agent completed for claim {claim_id}: "
            f"Decision={agent_output.get('decision')}, "
            f"Amount=${agent_output.get('estimated_amount', 0.0):.2f}, "
            f"Confidence={agent_output.get('confidence_score', 0.0):.2f}, "
            f"Tools used: {len(tools_used)}"
        )
        
        return agent_output
        
    except Exception as e:
        error_msg = f"Error in car agent execution: {str(e)}"
        logger.error(f"Car agent error for claim {claim_id}: {error_msg}", exc_info=True)
        return _create_error_response(error_msg, claim_id)


def _parse_agent_output(result: Dict[str, Any], claim_id: str) -> Dict[str, Any]:
    """
    Parse agent output and extract decision, reasoning, and other fields.
    
    Args:
        result: Agent executor result dictionary
        claim_id: Claim ID for logging
        
    Returns:
        Parsed agent output dictionary
    """
    output_text = result.get("output", "")
    
    # Try to extract JSON from the output
    json_data = _extract_json_from_text(output_text)
    
    if not json_data:
        logger.warning(
            f"Could not parse JSON from car agent output for claim {claim_id}. "
            f"Output preview: {output_text[:200]}"
        )
        # Fallback: try to extract decision from text
        decision = _extract_decision_from_text(output_text)
        return {
            "decision": decision,
            "reasoning": output_text,
            "estimated_amount": 0.0,
            "confidence_score": 0.5,
            "key_factors": [],
            "requires_review": True,
            "parsing_error": "Could not parse structured output",
            "raw_output": output_text
        }
    
    # Ensure decision is uppercase
    if "decision" in json_data:
        json_data["decision"] = json_data["decision"].upper()
    
    # Validate and set defaults
    if "decision" not in json_data or json_data["decision"] not in ["APPROVE", "REJECT"]:
        logger.warning(f"Invalid or missing decision in output for claim {claim_id}, defaulting to REJECT")
        json_data["decision"] = "REJECT"
        json_data["requires_review"] = True
    
    if "estimated_amount" not in json_data:
        json_data["estimated_amount"] = 0.0
    
    if "confidence_score" not in json_data:
        json_data["confidence_score"] = 0.5
    
    if "key_factors" not in json_data:
        json_data["key_factors"] = []
    
    return json_data


def _extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """Extract JSON object from text, handling various formats."""
    import re
    
    if not text:
        return None
    
    # Try direct JSON parse first
    try:
        return json.loads(text.strip())
    except:
        pass
    
    # Try to find JSON in code blocks
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except:
            pass
    
    # Try to find JSON object in text
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except:
            pass
    
    # Try to extract just the JSON part if it starts with {
    start_idx = text.find('{')
    if start_idx != -1:
        # Find matching closing brace
        brace_count = 0
        for i in range(start_idx, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    try:
                        return json.loads(text[start_idx:i+1])
                    except:
                        pass
    
    return None


def _extract_decision_from_text(text: str) -> str:
    """Extract decision (APPROVE/REJECT) from text if JSON parsing fails."""
    text_upper = text.upper()
    if "APPROVE" in text_upper and "REJECT" not in text_upper:
        return "APPROVE"
    elif "REJECT" in text_upper:
        return "REJECT"
    else:
        return "REJECT"  # Default to reject if unclear


def _extract_intermediate_steps(intermediate_steps: List) -> List[Dict[str, Any]]:
    """
    Extract and format intermediate steps from agent execution.
    
    Args:
        intermediate_steps: List of intermediate steps from agent executor
        
    Returns:
        List of formatted step dictionaries
    """
    from datetime import datetime
    
    formatted_steps = []
    
    for step in intermediate_steps:
        if isinstance(step, tuple) and len(step) >= 2:
            action = step[0]
            observation = step[1]
            
            step_info = {
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "action": {
                    "tool": getattr(action, "tool", "unknown"),
                    "tool_input": str(getattr(action, "tool_input", ""))[:500],  # Limit length
                    "log": str(getattr(action, "log", ""))[:500] if hasattr(action, "log") else ""
                },
                "observation": str(observation)[:1000]  # Limit observation length
            }
            formatted_steps.append(step_info)
    
    return formatted_steps


def _extract_tools_used(intermediate_steps: List) -> List[str]:
    """Extract list of tool names used during execution."""
    tools = set()
    for step in intermediate_steps:
        if isinstance(step, tuple) and len(step) > 0:
            action = step[0]
            if hasattr(action, "tool"):
                tools.add(action.tool)
    return sorted(list(tools))


def _create_error_response(error_msg: str, claim_id: str) -> Dict[str, Any]:
    """
    Create error response when agent execution fails.
    
    Args:
        error_msg: Error message
        claim_id: Claim ID for logging
        
    Returns:
        Error response dictionary
    """
    logger.error(f"Creating error response for claim {claim_id}: {error_msg}")
    return {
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




# # PRODUCTION (Real LLM with ReAct):
# from langchain.agents import create_react_agent, AgentExecutor
# from langchain_openai import ChatOpenAI
# from langchain.prompts import PromptTemplate
# from langchain.tools import tool

# # Define tools as LangChain tools
# @tool
# def classify_vehicle_damage(image_path: str) -> str:
#     """Classifies vehicle damage severity from an image."""
#     result = damage_classifier.classify_damage(image_path)
#     return f"Severity: {result['severity']}, Types: {result['damage_types']}"

# @tool
# def get_repair_estimate(damage_info: dict) -> float:
#     """Estimates repair costs based on damage assessment."""
#     return estimate.estimate_cost(damage_info)

# def run_car_agent(state):
#     # Create LLM
#     llm = ChatOpenAI(model="gpt-4", temperature=0)
    
#     # Define tools
#     tools = [classify_vehicle_damage, get_repair_estimate, ...]
    
#     # Create prompt
#     prompt = PromptTemplate.from_template("""
#     You are a car insurance claims agent. Analyze this claim:
    
#     Policy: {policy_number}
#     Description: {description}
#     Image: {image_path}
    
#     Use available tools to:
#     1. Assess damage severity
#     2. Estimate repair costs
#     3. Check policy coverage
    
#     Provide your reasoning and final estimate.
#     """)
    
#     # Create ReAct agent
#     agent = create_react_agent(llm, tools, prompt)
#     executor = AgentExecutor(agent=agent, tools=tools)
    
#     # Run agent
#     result = executor.invoke({
#         "policy_number": state["policy_number"],
#         "description": state["description"],
#         "image_path": state["image_path"]
#     })
    
#     return {
#         "reasoning": result["output"],
#         "estimated_amount": extract_amount_from_output(result["output"])
#     }