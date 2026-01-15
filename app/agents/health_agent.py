"""Health insurance agent using LangChain ReAct pattern."""
import logging
import json
from typing import Dict, Any, List, Optional
from app.graph.state_schemas import ClaimState
from app.langchain_utils import create_llm, create_react_agent_executor
from app.tools.langchain_tools import get_health_agent_tools
from app.agents.prompts import get_health_agent_prompt
from app.config import (
    AGENT_MAX_ITERATIONS,
    AGENT_MAX_EXECUTION_TIME,
    AGENT_MAX_TOKENS,
    AGENT_TIMEOUT,
    AGENT_VERBOSE,
    UPLOAD_DIR
)

logger = logging.getLogger(__name__)


def run_health_agent(state: ClaimState) -> Dict[str, Any]:
    """
    Run health insurance agent using LangChain ReAct pattern to assess medical claim.
    
    The agent will:
    1. Use tools to extract medical codes, check policy, estimate costs, and detect fraud
    2. Make APPROVE/REJECT decision with reasoning
    3. Return structured output with decision, reasoning, and intermediate steps
    
    Args:
        state: Current claim state with claim information
        
    Returns:
        Dictionary with:
        - decision: "APPROVE" or "REJECT"
        - reasoning: Explanation of the decision
        - estimated_amount: Approved amount
        - confidence_score: Confidence in the decision (0.0 to 1.0)
        - key_factors: List of factors that influenced the decision
        - medical_codes_valid: Whether medical codes are valid
        - tools_used: List of tools used during execution
        - intermediate_steps: List of agent execution steps for traceability
        - error: Error message if execution failed
    """
    claim_id = state.get("claim_id", "unknown")
    logger.info(f"Running health agent (ReAct) for claim {claim_id}")
    
    try:
        # Get tools and prompt for health agent
        tools = get_health_agent_tools()
        prompt = get_health_agent_prompt()
        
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
        claim_data = state.get("claim_data", {})
        claim_data_str = json.dumps(claim_data, indent=2)
        
        # Build image paths string for the agent
        document_images = state.get("document_images", [])
        
        # Convert relative paths to absolute paths for tool execution
        document_images_abs = [str(UPLOAD_DIR.parent / path) for path in document_images] if document_images else []
        document_images_str = "\n".join([f"  - {img}" for img in document_images_abs]) if document_images_abs else "None"
        
        input_text = f"""Policy Number: {state.get('policy_number', '')}
Description: {state.get('description', '')}
Document Images (from PDFs - medical records, prescriptions, etc.):
{document_images_str}
Claim Data:
{claim_data_str}

Your analysis process should:
1. Extract and validate medical codes (ICD and CPT) using extract_medical_codes
2. Extract any text from document images using extract_text_from_image (for medical documents)
3. Check if document images are AI-generated using detect_ai_generated_image
4. Retrieve policy information using get_policy_information
5. Estimate approved amount using estimate_repair_cost
6. Check for fraud indicators using check_fraud_indicators (if needed)
7. Analyze all information and make a decision

Decision Criteria:
- APPROVE if: treatment is medically necessary, codes are valid, within policy coverage, amounts are reasonable
- REJECT if: not covered by policy, invalid codes, excessive charges, or fraud indicators present
- Consider medical necessity and standard billing practices"""
        
        input_data = {"input": input_text}
        
        logger.info(f"Invoking health agent executor for claim {claim_id}")
        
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
            f"Health agent completed for claim {claim_id}: "
            f"Decision={agent_output.get('decision')}, "
            f"Amount=${agent_output.get('estimated_amount', 0.0):.2f}, "
            f"Confidence={agent_output.get('confidence_score', 0.0):.2f}, "
            f"Tools used: {len(tools_used)}"
        )
        
        return agent_output
        
    except Exception as e:
        error_msg = f"Error in health agent execution: {str(e)}"
        logger.error(f"Health agent error for claim {claim_id}: {error_msg}", exc_info=True)
        return _create_error_response(error_msg, claim_id)


def _parse_agent_output(result: Dict[str, Any], claim_id: str) -> Dict[str, Any]:
    """
    Parse agent output and extract decision, reasoning, and other fields.
    
    This function tries (in order):
    1. To parse structured JSON from the output text
    2. To fall back to a text-only response with a best-effort decision
    
    Args:
        result: Agent executor result dictionary
        claim_id: Claim ID for logging
        
    Returns:
        Parsed agent output dictionary
    """
    output_text = result.get("output", "")
    json_data = _extract_json_from_text(output_text)
    
    if not json_data:
        logger.warning(
            f"Could not parse JSON from health agent output for claim {claim_id}. "
            f"Output preview: {output_text[:200]}"
        )
        decision = _extract_decision_from_text(output_text)
        return {
            "decision": decision,
            "reasoning": output_text,
            "estimated_amount": 0.0,
            "confidence_score": 0.5,
            "key_factors": [],
            "medical_codes_valid": False,
            "requires_review": True,
            "parsing_error": "Could not parse structured output",
            "raw_output": output_text
        }
    
    # Normalize decision to uppercase
    if "decision" in json_data:
        json_data["decision"] = json_data["decision"].upper()
    
    # Validate decision and set defaults
    if json_data.get("decision") not in ["APPROVE", "REJECT"]:
        logger.warning(
            f"Invalid or missing decision in output for claim {claim_id}, defaulting to REJECT"
        )
        json_data["decision"] = "REJECT"
        json_data["requires_review"] = True
    
    # Set default values for missing fields
    json_data.setdefault("estimated_amount", 0.0)
    json_data.setdefault("confidence_score", 0.5)
    json_data.setdefault("key_factors", [])
    json_data.setdefault("medical_codes_valid", False)
    
    return json_data


def _extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Best‑effort extraction of a JSON object from a free‑form response.

    The function is intentionally defensive – it tries several strategies and
    returns None if none succeed. This handles cases where the model returns
    JSON wrapped in markdown, explanatory text, or other formatting.

    Args:
        text: Raw text output from the agent

    Returns:
        Parsed JSON dictionary if found, None otherwise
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
        try:
            return json.loads(code_block_match.group(1))
        except Exception:
            pass

    # 3 First JSON‑looking object in the text
    object_match = re.search(
        r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", stripped, re.DOTALL
    )
    if object_match:
        try:
            return json.loads(object_match.group(0))
        except Exception:
            pass

    # 4 Fallback: walk from the first '{' to the matching '}' and try again
    start_idx = stripped.find("{")
    if start_idx != -1:
        brace_count = 0
        for i in range(start_idx, len(stripped)):
            if stripped[i] == "{":
                brace_count += 1
            elif stripped[i] == "}":
                brace_count -= 1
                if brace_count == 0:
                    try:
                        return json.loads(stripped[start_idx : i + 1])
                    except Exception:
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
        "medical_codes_valid": False,
        "tools_used": [],
        "intermediate_steps": [],
        "error": error_msg,
        "requires_review": True
    }
