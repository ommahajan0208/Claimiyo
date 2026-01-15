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
    AGENT_VERBOSE,
    UPLOAD_DIR
)

logger = logging.getLogger(__name__)


def run_car_agent(state: ClaimState) -> Dict[str, Any]:
    """
    Run car insurance agent using LangChain ReAct pattern to assess vehicle claim.
    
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
        
        # Build image paths string for the agent
        damage_images = state.get("damage_images", [])
        document_images = state.get("document_images", [])
        
        # For backwards compatibility, also check image_path
        image_path_legacy = state.get("image_path")
        if image_path_legacy and not damage_images:
            damage_images = [image_path_legacy]
        
        # Convert relative paths to absolute paths for tool execution
        damage_images_abs = [str(UPLOAD_DIR.parent / path) for path in damage_images] if damage_images else []
        document_images_abs = [str(UPLOAD_DIR.parent / path) for path in document_images] if document_images else []
        
        damage_images_str = "\n".join([f"  - {img}" for img in damage_images_abs]) if damage_images_abs else "None"
        document_images_str = "\n".join([f"  - {img}" for img in document_images_abs]) if document_images_abs else "None"
        
        input_text = f"""Policy Number: {state.get('policy_number', '')}
Description: {state.get('description', '')}
Damage Images: 
{damage_images_str}
Document Images (from PDFs):
{document_images_str}
Claim Data:
{claim_data_str}

Your analysis process should:
1. First, classify the vehicle damage from damage images (if available) using classify_vehicle_damage
2. Extract any text from document images using extract_text_from_image (for insurance documents, receipts)
3. Check if document images are AI-generated using detect_ai_generated_image
4. Retrieve policy information using get_policy_information
5. Estimate repair costs using estimate_repair_cost
6. Analyze all information and make a decision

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
    Parse agent output and normalize it into a consistent dictionary.

    This function tries (in order):
    1. To parse structured JSON from the output text
    2. To fall back to a text-only response with a best-effort decision
    """
    output_text = result.get("output") or ""

    # Best effort: try to recover a JSON object from the text
    json_data = _extract_json_from_text(output_text)

    if not json_data:
        # Completely unstructured output – keep everything as free‑form reasoning
        logger.warning(
            f"Could not parse JSON from car agent output for claim {claim_id}. "
            f"Output preview: {output_text[:200]}"
        )
        decision = _extract_decision_from_text(output_text)
        return {
            "decision": decision,
            "reasoning": output_text,
            "estimated_amount": 0.0,
            "confidence_score": 0.5,
            "key_factors": [],
            "requires_review": True,
            "parsing_error": "Could not parse structured output",
            "raw_output": output_text,
        }

    # Normalize the structured payload so the rest of the system can rely on it
    # -----------------------------------------------------------------------
    # Decision: always present and always one of APPROVE / REJECT
    if "decision" in json_data and isinstance(json_data["decision"], str):
        json_data["decision"] = json_data["decision"].upper()

    if "decision" not in json_data or json_data["decision"] not in ["APPROVE", "REJECT"]:
        logger.warning(
            f"Invalid or missing decision in output for claim {claim_id}, "
            "defaulting to REJECT and marking for review"
        )
        json_data["decision"] = "REJECT"
        json_data["requires_review"] = True

    # Numeric fields with sensible defaults
    json_data.setdefault("estimated_amount", 0.0)
    json_data.setdefault("confidence_score", 0.5)

    # Lists with sensible defaults
    json_data.setdefault("key_factors", [])

    return json_data


def _extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Best‑effort extraction of a JSON object from a free‑form response.

    The function is intentionally defensive – it tries several strategies and
    simply returns None if all of them fail.
    """
    import re

    if not text:
        return None

    stripped = text.strip()

    # 1 Direct JSON – the model returned only a JSON object
    try:
        return json.loads(stripped)
    except Exception:
        pass

    # 2 JSON inside a fenced code block ```json { ... } ```
    code_block_match = re.search(
        r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL
    )
    if code_block_match:
        candidate = code_block_match.group(1)
        try:
            return json.loads(candidate)
        except Exception:
            pass

    # 3 First JSON‑looking object in the text
    object_match = re.search(
        r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", stripped, re.DOTALL
    )
    if object_match:
        candidate = object_match.group(0)
        try:
            return json.loads(candidate)
        except Exception:
            pass

    # 4 Fallback: walk from the first '{' to the matching '}' and try again
    start_idx = stripped.find("{")
    if start_idx != -1:
        brace_count = 0
        for i, ch in enumerate(stripped[start_idx:], start=start_idx):
            if ch == "{":
                brace_count += 1
            elif ch == "}":
                brace_count -= 1
                if brace_count == 0:
                    candidate = stripped[start_idx : i + 1]
                    try:
                        return json.loads(candidate)
                    except Exception:
                        break

    # Nothing worked – let the caller fall back to text handling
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

