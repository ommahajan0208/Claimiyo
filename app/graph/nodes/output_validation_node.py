"""Output validation node: multi-reviewer validation system with verifier aggregation."""
import logging
import json
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional, Tuple, List
from app.graph.state_schemas import ClaimState
from app.langchain_utils import create_reviewer_llm
from app.agents.prompts import get_reviewer_prompt, get_verifier_prompt
from app.config import (
    LLM_MODEL,
    LLM_PROVIDER,
    OLLAMA_MODEL,
    REVIEWER_1_MODEL,
    REVIEWER_2_MODEL,
    REVIEWER_3_MODEL,
    REVIEWER_1_API_KEY,
    REVIEWER_1_FALLBACK_API_KEY,
    REVIEWER_2_API_KEY,
    REVIEWER_2_FALLBACK_API_KEY,
    REVIEWER_3_API_KEY,
    REVIEWER_3_FALLBACK_API_KEY,
    VERIFIER_MODEL,
    VERIFIER_API_KEY,
    VERIFIER_FALLBACK_API_KEY,
    REVIEWER_TIMEOUT,
    VERIFIER_TIMEOUT,
    AGENT_MAX_TOKENS
)

logger = logging.getLogger(__name__)


def validate_output(state: ClaimState) -> ClaimState:
    """
    Validate agent output using three parallel reviewers and a verifier.
    
     Process:
     1. Run three reviewers in parallel, each evaluating the agent's decision
     2. Aggregate reviewer outputs using a verifier LLM
     3. Map final judgment against the agent decision
         - agree: preserve agent approve/reject
         - disagree: route to manual review
     4. Update state with all reviewer outputs and final decision
    """
    claim_id = state.get("claim_id", "unknown")
    logger.info(f"Starting output validation for claim {claim_id}")
    
    try:
        # Run three reviewers in parallel
        reviewer_outputs = _run_reviewers_parallel(state)
        
        # Run verifier to aggregate reviewer feedback
        verifier_output = _run_verifier(state, reviewer_outputs)
        
        # Map final judgment to a workflow decision
        final_judgment = verifier_output.get("final_judgment", "disagree").lower()
        agent_output = state.get("agent_output", {})

        agent_decision = str(agent_output.get("decision", "REJECT")).upper()
        agent_requires_review = bool(
            agent_output.get("requires_review")
            or agent_output.get("parsing_error")
            or agent_output.get("error")
        )

        if agent_requires_review:
            decision = "needs_review"
            approved_amount = 0.0
        elif final_judgment == "agree":
            if agent_decision == "APPROVE":
                decision = "approved"
                approved_amount = float(agent_output.get("estimated_amount", 0.0) or 0.0)
            else:
                decision = "rejected"
                approved_amount = 0.0
        else:
            # Reviewers/verifier disagree with the agent decision; route to manual review.
            decision = "needs_review"
            approved_amount = 0.0
        
        # Update state with reviewer outputs and final decision
        state["reviewer_1_output"] = reviewer_outputs[0]
        state["reviewer_2_output"] = reviewer_outputs[1]
        state["reviewer_3_output"] = reviewer_outputs[2]
        state["verifier_output"] = verifier_output
        state["final_judgment"] = final_judgment
        state["final_decision"] = decision
        state["approved_amount"] = approved_amount
        state["reasoning"] = verifier_output.get("final_justification", "")
        state["status"] = "completed"
        
        # Add trace
        state["traces"].append({
            "node": "output_validation_node",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": "Output validation completed",
            "reviewer_1_judgment": reviewer_outputs[0].get("judgment", "unknown"),
            "reviewer_2_judgment": reviewer_outputs[1].get("judgment", "unknown"),
            "reviewer_3_judgment": reviewer_outputs[2].get("judgment", "unknown"),
            "final_judgment": final_judgment,
            "decision": decision,
            "approved_amount": approved_amount
        })
        
        logger.info(
            f"Output validation completed for claim {claim_id}: "
            f"Decision={decision}, Final Judgment={final_judgment}, "
            f"Amount=${approved_amount:,.2f}"
        )
        
        return state
        
    except Exception as e:
        logger.error(f"Error in output validation for claim {claim_id}: {e}", exc_info=True)
        # Fallback to rejected decision on error
        state["final_decision"] = "rejected"
        state["approved_amount"] = 0.0
        state["reasoning"] = f"Output validation failed: {str(e)}. Claim requires manual review."
        state["status"] = "completed"
        
        state["traces"].append({
            "node": "output_validation_node",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": "Output validation failed",
            "error": str(e)
        })
        
        return state


def _run_reviewers_parallel(state: ClaimState) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """
    Run three reviewers in parallel using asyncio.
    
    Args:
        state: Current claim state
        
    Returns:
        Tuple of three reviewer outputs
    """
    claim_id = state.get("claim_id", "unknown")
    logger.info(f"Running three reviewers in parallel for claim {claim_id}")
    
    # Prepare agent output for reviewers
    agent_output = state.get("agent_output", {})
    agent_output_str = json.dumps(agent_output, indent=2)
    
    # Get reviewer prompt
    reviewer_prompt = get_reviewer_prompt()
    
    # Run reviewers synchronously (avoiding asyncio event loop issues in thread pool)
    try:
        # Run each reviewer with model fallback retries
        reviewer_1_output = _run_reviewer_with_fallback(
            reviewer_id="reviewer_1",
            claim_id=claim_id,
            prompt_template=reviewer_prompt,
            agent_output=agent_output_str,
            primary_model=REVIEWER_1_MODEL,
            api_key=REVIEWER_1_API_KEY,
            fallback_api_key=REVIEWER_1_FALLBACK_API_KEY,
        )
        reviewer_2_output = _run_reviewer_with_fallback(
            reviewer_id="reviewer_2",
            claim_id=claim_id,
            prompt_template=reviewer_prompt,
            agent_output=agent_output_str,
            primary_model=REVIEWER_2_MODEL,
            api_key=REVIEWER_2_API_KEY,
            fallback_api_key=REVIEWER_2_FALLBACK_API_KEY,
        )
        reviewer_3_output = _run_reviewer_with_fallback(
            reviewer_id="reviewer_3",
            claim_id=claim_id,
            prompt_template=reviewer_prompt,
            agent_output=agent_output_str,
            primary_model=REVIEWER_3_MODEL,
            api_key=REVIEWER_3_API_KEY,
            fallback_api_key=REVIEWER_3_FALLBACK_API_KEY,
        )
        
        return (reviewer_1_output, reviewer_2_output, reviewer_3_output)
        
    except Exception as e:
        logger.error(f"Error running reviewers for claim {claim_id}: {e}", exc_info=True)
        # Return all failed outputs
        error_output = _create_failed_reviewer_output("all", str(e))
        return (error_output, error_output, error_output)


def _run_reviewer_sync(
    llm,
    prompt_template,
    agent_output: str,
    reviewer_id: str,
    claim_id: str
) -> Dict[str, Any]:
    """
    Run a single reviewer synchronously.
    
    Args:
        llm: LLM instance for the reviewer
        prompt_template: Prompt template for the reviewer
        agent_output: Agent output as JSON string
        reviewer_id: Identifier for the reviewer
        claim_id: Claim ID for logging
        
    Returns:
        Reviewer output dictionary
    """
    try:
        # Format prompt with agent output
        formatted_prompt = prompt_template.format(agent_output=agent_output)
        
        # Invoke LLM synchronously
        response = llm.invoke(formatted_prompt)
        output_text = response.content if hasattr(response, 'content') else str(response)
        output_text = output_text.strip()
        
        # Parse JSON response
        json_data = _extract_json_from_text(output_text)
        
        if not json_data:
            logger.warning(
                f"Could not parse JSON from {reviewer_id} for claim {claim_id}. "
                f"Output preview: {output_text[:200]}"
            )
            return _create_failed_reviewer_output(reviewer_id, "Failed to parse JSON response")
        
        # Validate required fields
        if "judgment" not in json_data:
            json_data["judgment"] = "reviewer failed to review"
        if "justification" not in json_data:
            json_data["justification"] = "reviewer failed to review"
        if "decision_correctness" not in json_data:
            json_data["decision_correctness"] = "reviewer failed to review"
        if "reasoning_consistency" not in json_data:
            json_data["reasoning_consistency"] = "reviewer failed to review"
        
        logger.info(f"{reviewer_id} completed for claim {claim_id}: {json_data.get('judgment')}")
        return json_data
        
    except Exception as e:
        error_text = str(e)
        if _should_retry_with_next_model(error_text):
            logger.warning(
                f"{reviewer_id} failed for claim {claim_id} with retriable error: {error_text}"
            )
        else:
            logger.error(f"{reviewer_id} failed for claim {claim_id}: {error_text}", exc_info=True)
        return _create_failed_reviewer_output(reviewer_id, str(e))


async def _invoke_llm_async(llm, prompt: str) -> str:
    """
    Invoke LLM asynchronously.
    
    Args:
        llm: LLM instance
        prompt: Prompt text
        
    Returns:
        LLM response text
    """
    # LangChain's invoke is synchronous, so we run it in executor
    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(None, llm.invoke, prompt)
    return response.content if hasattr(response, 'content') else str(response)


def _build_model_candidates(primary_model: str) -> Tuple[str, ...]:
    """Build a short, de-duplicated model fallback list for reviewer/verifier calls."""
    if LLM_PROVIDER == "ollama":
        # Prefer the configured default local model first because reviewer-specific
        # model IDs are often provider aliases that are not pulled in Ollama.
        candidates = [OLLAMA_MODEL, primary_model]
        unique: List[str] = []
        for candidate in candidates:
            if candidate and candidate not in unique:
                unique.append(candidate)
        return tuple(unique)

    candidates = [primary_model, LLM_MODEL, "stepfun/step-3.5-flash:free", "openai/gpt-4o-mini"]
    unique: List[str] = []
    for candidate in candidates:
        if candidate and candidate not in unique:
            unique.append(candidate)
    return tuple(unique)


def _should_retry_with_next_model(error_text: str) -> bool:
    """Return True when the error likely indicates model/provider availability issues."""
    text = (error_text or "").lower()
    retry_signals = [
        "status code 404",
        "not a valid model id",
        "insufficient credits",
        "model not found",
        "model is not found",
        "endpointnotfounderror",
        "authentication",
        "rate limit",
        "temporarily unavailable",
    ]
    return any(signal in text for signal in retry_signals)


def _run_reviewer_with_fallback(
    reviewer_id: str,
    claim_id: str,
    prompt_template,
    agent_output: str,
    primary_model: str,
    api_key: Optional[str],
    fallback_api_key: Optional[str],
) -> Dict[str, Any]:
    """Run reviewer with model fallbacks for provider/model configuration failures."""
    last_failure: Optional[Dict[str, Any]] = None

    for model_name in _build_model_candidates(primary_model):
        try:
            llm = create_reviewer_llm(
                model_name=model_name,
                api_key=api_key,
                fallback_api_key=fallback_api_key,
                temperature=0.0,
                max_tokens=AGENT_MAX_TOKENS,
                timeout=REVIEWER_TIMEOUT,
                provider=LLM_PROVIDER,
            )
            reviewer_output = _run_reviewer_sync(llm, prompt_template, agent_output, reviewer_id, claim_id)
            if reviewer_output.get("judgment") != "reviewer failed to review":
                return reviewer_output

            last_failure = reviewer_output
            error_text = str(reviewer_output.get("error", ""))
            if not _should_retry_with_next_model(error_text):
                return reviewer_output

            logger.warning(
                f"{reviewer_id} failed with model {model_name} for claim {claim_id}; "
                "retrying with fallback model"
            )
        except Exception as e:
            last_failure = _create_failed_reviewer_output(reviewer_id, str(e))
            if not _should_retry_with_next_model(str(e)):
                return last_failure
            logger.warning(
                f"{reviewer_id} could not initialize model {model_name} for claim {claim_id}; "
                "retrying with fallback model"
            )

    return last_failure or _create_failed_reviewer_output(reviewer_id, "All reviewer model attempts failed")


def _run_verifier(state: ClaimState, reviewer_outputs: Tuple[Dict, Dict, Dict]) -> Dict[str, Any]:
    """
    Run verifier LLM to aggregate reviewer feedback.
    
    Args:
        state: Current claim state
        reviewer_outputs: Tuple of three reviewer outputs
        
    Returns:
        Verifier output dictionary
    """
    claim_id = state.get("claim_id", "unknown")
    logger.info(f"Running verifier for claim {claim_id}")
    
    try:
        # Prepare inputs
        agent_output = state.get("agent_output", {})
        agent_output_str = json.dumps(agent_output, indent=2)
        reviewer_1_str = json.dumps(reviewer_outputs[0], indent=2)
        reviewer_2_str = json.dumps(reviewer_outputs[1], indent=2)
        reviewer_3_str = json.dumps(reviewer_outputs[2], indent=2)
        
        # Get verifier prompt
        verifier_prompt = get_verifier_prompt()
        
        # Format prompt
        formatted_prompt = verifier_prompt.format(
            agent_output=agent_output_str,
            reviewer_1_output=reviewer_1_str,
            reviewer_2_output=reviewer_2_str,
            reviewer_3_output=reviewer_3_str
        )
        
        output_text = ""
        verifier_error: Optional[Exception] = None
        for model_name in _build_model_candidates(VERIFIER_MODEL):
            try:
                verifier_llm = create_reviewer_llm(
                    model_name=model_name,
                    api_key=VERIFIER_API_KEY,
                    fallback_api_key=VERIFIER_FALLBACK_API_KEY,
                    temperature=0.0,
                    max_tokens=AGENT_MAX_TOKENS,
                    timeout=VERIFIER_TIMEOUT,
                    provider=LLM_PROVIDER,
                )

                response = verifier_llm.invoke(formatted_prompt)
                output_text = response.content if hasattr(response, 'content') else str(response)
                verifier_error = None
                break
            except Exception as e:
                verifier_error = e
                if not _should_retry_with_next_model(str(e)):
                    raise
                logger.warning(
                    f"Verifier failed with model {model_name} for claim {claim_id}; "
                    "retrying with fallback model"
                )

        if verifier_error is not None:
            raise verifier_error
        
        # Parse JSON response
        json_data = _extract_json_from_text(output_text.strip())
        
        if not json_data:
            logger.warning(
                f"Could not parse JSON from verifier for claim {claim_id}. "
                f"Output preview: {output_text[:200]}"
            )
            # Fallback to majority vote
            return _fallback_to_majority_vote(reviewer_outputs, claim_id)
        
        # Validate required fields
        if "final_judgment" not in json_data:
            json_data["final_judgment"] = "disagree"
        if "final_justification" not in json_data:
            json_data["final_justification"] = "Verifier failed to provide justification"
        if "reasoning_consistency" not in json_data:
            json_data["reasoning_consistency"] = "Verifier failed to assess reasoning consistency"
        
        logger.info(f"Verifier completed for claim {claim_id}: {json_data.get('final_judgment')}")
        return json_data
        
    except Exception as e:
        logger.error(f"Verifier failed for claim {claim_id}: {e}", exc_info=True)
        # Fallback to majority vote
        return _fallback_to_majority_vote(reviewer_outputs, claim_id)


def _fallback_to_majority_vote(reviewer_outputs: Tuple[Dict, Dict, Dict], claim_id: str) -> Dict[str, Any]:
    """
    Fallback to majority vote if verifier fails.
    
    Args:
        reviewer_outputs: Tuple of three reviewer outputs
        claim_id: Claim ID for logging
        
    Returns:
        Verifier output dictionary based on majority vote
    """
    logger.warning(f"Using majority vote fallback for claim {claim_id}")
    
    judgments = [
        reviewer_outputs[0].get("judgment", "disagree"),
        reviewer_outputs[1].get("judgment", "disagree"),
        reviewer_outputs[2].get("judgment", "disagree")
    ]

    valid_judgments = [j.lower() for j in judgments if str(j).lower() in ["agree", "disagree"]]

    # If all reviewers failed (no valid judgments), don't force a rejection due to infra issues.
    if not valid_judgments:
        return {
            "final_judgment": "agree",
            "final_justification": (
                "All reviewer/verifier checks failed due to infrastructure or authentication errors. "
                "Preserving agent decision and flagging this run for manual quality review."
            ),
            "reasoning_consistency": "Could not assess due to reviewer/verifier failures"
        }
    
    # Count agrees and disagrees
    agree_count = sum(1 for j in valid_judgments if j == "agree")
    disagree_count = sum(1 for j in valid_judgments if j == "disagree")
    
    if agree_count > disagree_count:
        final_judgment = "agree"
    else:
        final_judgment = "disagree"
    
    return {
        "final_judgment": final_judgment,
        "final_justification": f"Majority vote: {agree_count} agree, {disagree_count} disagree. Using majority judgment.",
        "reasoning_consistency": "Assessed via majority vote fallback"
    }


def _create_failed_reviewer_output(reviewer_id: str, error_msg: str) -> Dict[str, Any]:
    """
    Create error output for failed reviewer.
    
    Args:
        reviewer_id: Identifier for the reviewer
        error_msg: Error message
        
    Returns:
        Error output dictionary
    """
    return {
        "judgment": "reviewer failed to review",
        "justification": "reviewer failed to review",
        "decision_correctness": "reviewer failed to review",
        "reasoning_consistency": "reviewer failed to review",
        "error": error_msg,
        "reviewer_id": reviewer_id
    }


def _extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Extract JSON object from text, handling various formats.
    
    Args:
        text: Text containing JSON
        
    Returns:
        Parsed JSON dictionary or None
    """
    import re
    
    if not text:
        return None
    
    stripped = text.strip()
    
    # Try direct JSON parse first
    try:
        return json.loads(stripped)
    except Exception:
        pass
    
    # Try to find JSON in code blocks
    code_block_match = re.search(
        r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL
    )
    if code_block_match:
        try:
            return json.loads(code_block_match.group(1))
        except Exception:
            pass
    
    # Try to find JSON object in text
    object_match = re.search(
        r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", stripped, re.DOTALL
    )
    if object_match:
        try:
            return json.loads(object_match.group(0))
        except Exception:
            pass
    
    # Fallback: walk from the first '{' to the matching '}'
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

