"""Car insurance agent using ReAct pattern."""
import logging
from typing import Dict, Any
from app.graph.state_schemas import ClaimState
from app.tools import damage_classifier, ocr, policy_lookup, estimate

logger = logging.getLogger(__name__)


def run_car_agent(state: ClaimState) -> Dict[str, Any]:
    """
    Run car insurance agent to assess vehicle damage claim.
    
    Steps:
    1. Classify damage from image (if available)
    2. Extract text from documents
    3. Check policy coverage
    4. Estimate repair costs 
    5. Provide reasoning and recommendation
    """
    logger.info(f"Running car agent for claim {state['claim_id']}")
    
    # Gather information
    damage_info = {}
    ocr_text = ""
    policy_info = {}
    estimated_cost = 0.0
    
    # Step 1: Analyze damage from image
    if state.get("image_path"):
        try:
            damage_info = damage_classifier.classify_damage(state["image_path"])
            logger.info(f"Damage classification: {damage_info.get('severity')}")
        except Exception as e:
            logger.error(f"Error classifying damage: {e}")
            damage_info = {"severity": "unknown", "error": str(e)}
    
    # Step 2: OCR if needed
    if state.get("image_path"):
        try:
            ocr_text = ocr.extract_text(state["image_path"])
        except Exception as e:
            logger.error(f"Error in OCR: {e}")
    
    # Step 3: Get policy information
    try:
        policy_info = policy_lookup.get_policy_info(state.get("policy_number", ""))
    except Exception as e:
        logger.error(f"Error getting policy info: {e}")
        policy_info = {"error": str(e)}
    
    # Step 4: Estimate repair cost
    try:
        estimate_input = {
            "claim_type": "car",
            "damage_severity": damage_info.get("severity", "unknown"),
            "vehicle_info": state.get("claim_data", {}).get("vehicle_info", {}),
            "description": state.get("description", "")
        }
        estimated_cost = estimate.estimate_cost(estimate_input)
        logger.info(f"Estimated repair cost: ${estimated_cost:,.2f}")
    except Exception as e:
        logger.error(f"Error estimating cost: {e}")
        estimated_cost = 0.0
    
    # Step 5: Generate reasoning
    severity = damage_info.get("severity", "unknown")
    reasoning_parts = []
    
    if severity != "unknown":
        reasoning_parts.append(f"Damage severity: {severity}")
    
    if damage_info.get("damage_types"):
        reasoning_parts.append(f"Damage types: {', '.join(damage_info['damage_types'])}")
    
    if estimated_cost > 0:
        reasoning_parts.append(f"Estimated repair cost: ${estimated_cost:,.2f}")
    
    if policy_info.get("deductible"):
        reasoning_parts.append(f"Policy deductible: ${policy_info['deductible']}")
    
    reasoning = ". ".join(reasoning_parts) + "."
    
    return {
        "reasoning": reasoning,
        "estimated_amount": estimated_cost,
        "damage_info": damage_info,
        "policy_info": policy_info,
        "ocr_text": ocr_text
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