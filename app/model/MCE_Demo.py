"""
Medical Code Extractor (MCE) Pipeline - Three-Stage Lab Report Processing.

Architecture:
1. OCR Producer: Extracts raw text from lab report images (app/tools/ocr.py)
2. LLM Medical Enrichment: Uses HuggingFace LLM to enrich OCR with medical knowledge
3. LLM Structured Extractor & Code Mapper: Extracts structured lab data + LOINC/CPT/ICD codes

Output: Agent-friendly JSON with panels, tests, codes, confidence scores, and audit evidence.
"""
import os
import json
import logging
from typing import Dict, Any
from datetime import datetime

from app.agents.prompts import get_medisearch_prompt, get_mce_llm_system_prompt

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)



# ==========================================================
# STAGE 2: LLM Medical Enrichment Function
# ==========================================================
def call_llm_medical_enrichment(ocr_text: str) -> str:
    """
    Stage 2: Call HuggingFace LLM for medical knowledge enrichment.
    
    Takes raw OCR text and returns plain-text medical context:
    - Normalized test names
    - Suggested panel groupings
    - Typical units and reference ranges
    - OCR corrections
    
    Uses the same LLM as the main agent (meta-llama/Llama-3.3-70B-Instruct)
    via HuggingFace/OpenRouter infrastructure.
    
    Args:
        ocr_text: Raw OCR extracted text from lab report
        
    Returns:
        Plain-text medical enrichment (NOT JSON, NOT codes)
        
    Raises:
        ValueError: If LLM call fails
    """
    logger.info("STAGE 2: Calling HuggingFace LLM for medical enrichment")
    
    try:
        # Import here to avoid circular imports
        from app.langchain_utils import create_llm
        from app.config import AGENT_TIMEOUT
        
        # Create LLM with deterministic settings
        llm = create_llm(
            temperature=0.0,  # Deterministic for consistent enrichment
            max_tokens=2000,  # Sufficient for enrichment context
            timeout=AGENT_TIMEOUT
        )
        
        # Get medical enrichment prompt
        prompt = get_medisearch_prompt().format(ocr_text=ocr_text)
        
        logger.debug("Invoking LLM for medical context enrichment")
        
        # Call LLM
        response = llm.invoke(prompt)
        
        # Extract text from response
        enrichment = response.content if hasattr(response, 'content') else str(response)
        enrichment = enrichment.strip()
        
        if not enrichment:
            raise ValueError("LLM returned empty enrichment response")
        
        logger.info(f"STAGE 2 Complete: Enrichment generated ({len(enrichment)} chars)")
        return enrichment
        
    except Exception as e:
        logger.error(f"LLM medical enrichment failed: {str(e)}", exc_info=True)
        raise ValueError(f"Medical enrichment failed: {str(e)}")


# ==========================================================
# STAGE 3: LLM Structured Extraction & Code Mapping
# ==========================================================
def call_llm_for_structured_extraction(
    ocr_text: str,
    medical_enrichment_text: str,
) -> Dict[str, Any]:
    """
    Stage 3: Call HuggingFace LLM to extract structured lab data + codes.
    
    Takes OCR + LLM medical enrichment, returns structured JSON with:
    - Parsed lab values grouped by panels
    - Extracted LOINC/CPT/ICD-10 codes
    - Confidence scores for each test
    - Abnormality flags (HIGH/LOW/NORMAL)
    - Audit evidence (source snippets)
    
    Args:
        ocr_text: Raw OCR output from lab report
        medical_enrichment_text: Plain-text medical enrichment from Stage 2
        
    Returns:
        Dictionary with extraction_status, panels, codes, confidence scores
        
    Raises:
        ValueError: If LLM call fails
        json.JSONDecodeError: If LLM output is invalid JSON
    """
    logger.info("STAGE 3: Calling HuggingFace LLM for structured extraction")
    
    try:
        # Prepare user prompt
        user_prompt = f"""
OCR_TEXT:
<<<
{ocr_text}
>>>

MEDICAL_ENRICHMENT:
<<<
{medical_enrichment_text}
>>>

Return the final structured extraction JSON only. No explanation.
""".strip()
        
        # Import here to avoid circular imports
        from app.langchain_utils import create_llm
        from app.config import AGENT_MAX_TOKENS, AGENT_TIMEOUT
        
        logger.debug("Creating LLM instance for structured extraction")
        
        # Create LLM with deterministic settings
        llm = create_llm(
            temperature=0.0,  # Deterministic for consistent extraction
            max_tokens=4000,  # Allow more tokens for detailed JSON output
            timeout=AGENT_TIMEOUT
        )
        
        # Call LLM
        logger.info("Invoking HuggingFace LLM for extraction")
        response = llm.invoke(
            input=[
                {"role": "system", "content": get_mce_llm_system_prompt()},
                {"role": "user", "content": user_prompt},
            ]
        )
        
        # Parse response
        response_text = response.content if hasattr(response, 'content') else str(response)
        logger.debug(f"LLM response length: {len(response_text)} chars")
        
        # Extract JSON from response (handle markdown code blocks if present)
        json_text = response_text.strip()
        if json_text.startswith("```json"):
            json_text = json_text[7:]
        if json_text.startswith("```"):
            json_text = json_text[3:]
        if json_text.endswith("```"):
            json_text = json_text[:-3]
        json_text = json_text.strip()
        
        # Parse JSON
        result = json.loads(json_text)
        
        logger.info(
            f"STAGE 3 Complete: Extracted {result.get('tests_extracted', 0)} tests, "
            f"{result.get('tests_with_codes', 0)} with codes, "
            f"Avg confidence: {result.get('average_confidence', 0):.2f}"
        )
        
        return result
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM JSON response: {str(e)}")
        logger.debug(f"Raw response: {response_text[:500]}")
        raise ValueError(f"LLM returned invalid JSON: {str(e)}")
    except Exception as e:
        logger.error(f"LLM extraction failed: {str(e)}", exc_info=True)
        raise


# ==========================================================
# MCE Pipeline Orchestrator
# ==========================================================
def run_mce_pipeline(ocr_text: str) -> Dict[str, Any]:
    """
    Run the complete Medical Code Extraction (MCE) pipeline.
    
    Three-stage process:
    1. OCR Producer: Takes raw lab report image, outputs OCR text (external)
    2. LLM Medical Enrichment: Uses HuggingFace LLM to enrich OCR with medical context
    3. LLM Extractor Stage: Extracts structured data + LOINC codes (JSON)
    
    Args:
        ocr_text: Raw OCR extracted text from lab report image
        
    Returns:
        Dictionary with:
        - extraction_status: success/partial/failed
        - panels: List of detected panels with tests
        - tests_extracted: Count of tests found
        - tests_with_codes: Count with LOINC codes
        - average_confidence: Average extraction confidence
        - summary_for_agent: Human-readable summary
        
    Raises:
        ValueError: If LLM calls fail
        json.JSONDecodeError: If LLM returns invalid JSON
    """
    logger.info("=" * 70)
    logger.info("Starting MCE Pipeline (OCR -> LLM Enrichment -> LLM Extraction)")
    logger.info("=" * 70)
    
    try:
        # =========== STAGE 1: OCR Producer (External) ===========
        # Already done by app/tools/ocr.py - ocr_text is input to this function
        logger.info(f"STAGE 1: OCR input received ({len(ocr_text)} chars)")
        
        # =========== STAGE 2: LLM Medical Enrichment ===========
        medical_enrichment = call_llm_medical_enrichment(ocr_text)
        
        # =========== STAGE 3: LLM Extraction & Coding ===========
        final_json = call_llm_for_structured_extraction(
            ocr_text=ocr_text,
            medical_enrichment_text=medical_enrichment,
        )
        
        logger.info("=" * 70)
        logger.info("MCE Pipeline Completed Successfully")
        logger.info("=" * 70)
        
        return final_json
        
    except ValueError as e:
        logger.error(f"Pipeline error: {str(e)}")
        return _create_error_response(
            status="failed",
            message=str(e),
            suggestion="Check LLM configuration and API keys"
        )
    except Exception as e:
        logger.error(f"Pipeline error: {str(e)}", exc_info=True)
        return _create_error_response(
            status="failed",
            message=str(e),
            suggestion="Check logs for detailed error information"
        )


def _create_error_response(
    status: str = "failed",
    message: str = "Unknown error",
    suggestion: str = None
) -> Dict[str, Any]:
    """Create a consistent error response."""
    return {
        "extraction_status": status,
        "extraction_timestamp": datetime.utcnow().isoformat(),
        "panels_detected": [],
        "tests_extracted": 0,
        "tests_with_codes": 0,
        "average_confidence": 0.0,
        "panels": [],
        "extraction_issues": [message],
        "summary_for_agent": f"Extraction failed: {message}. {suggestion if suggestion else ''}"
    }


# ==========================================================
# DEMONSTRATION & TESTING
# ==========================================================
if __name__ == "__main__":
    # Sample lab report OCR (from MCE_Demo.py example)
    sample_ocr_text = """
wild health. | : LABORATORY RESULTS HORMONES LOL- (<1000) Cortisol (10-18) - Small LDL-p (<527)
DHEA: (200-500 meg/dl) (<75) IGF (100-250) 108 Trighycerides (<150) Testosterone Total 2248
LDL Cholesterol (<100 mg/dl) 125 Testosterone, Free Totat Cholesterol SHBG (10-50 nmol/L) 60
HDL Cholesterol (>50 mg/dl) Progesterone (men) - METHYLATION TSH (0.4-4) al Homocysteine (<7) 68
Free 1.07 Free T3 (2.3-4.2 pg/ml) 18 ALT Estradiol (men) - (500-1500) 2000 Folate (12-25) 13.5
INFLAMMATION Folate RBC (>280) - TMAO uM) - OxLDL - Uric Acid AG ratio 23 CRP 0.63
VITAMINS AND MICRONUTRIENTS va 3 (>5.4) 6 INSULIN RESISTANCE / METABOLISM
'Vitamin D (50-100) - Fasting Glucose (<100 mg/d!) (iron) (30-100) 66 Fasting insulin (<5) (<5.8%)
aa HOMA-IR 0.24
""".strip()
    
    print("\n" + "=" * 80)
    print("MEDICAL CODE EXTRACTOR (MCE) PIPELINE DEMONSTRATION")
    print("=" * 80)
    print(f"\nInput: Lab Report OCR Text ({len(sample_ocr_text)} chars)")
    print("\nSample OCR (first 200 chars):")
    print("-" * 80)
    print(sample_ocr_text[:200] + "...")
    print("-" * 80)
    
    try:
        print("\nRunning MCE Pipeline...")
        print("(Stage 1: OCR input received)")
        print("(Stage 2: LLM medical enrichment in progress...)")
        print("(Stage 3: LLM extraction in progress...)")
        
        result = run_mce_pipeline(sample_ocr_text)
        
        print("\n" + "=" * 80)
        print("MCE PIPELINE RESULTS")
        print("=" * 80)
        print(json.dumps(result, indent=2))
        
        # Print summary for easy reading
        print("\n" + "=" * 80)
        print("SUMMARY FOR AGENT")
        print("=" * 80)
        summary = result.get("summary_for_agent", "No summary available")
        print(summary)
        
        # Print extraction issues if any
        issues = result.get("extraction_issues", [])
        if issues:
            print("\n" + "=" * 80)
            print("EXTRACTION ISSUES")
            print("=" * 80)
            for issue in issues:
                print(f"  - {issue}")
        
        # Print panels overview
        print("\n" + "=" * 80)
        print("PANELS OVERVIEW")
        print("=" * 80)
        panels = result.get("panels", [])
        for panel in panels:
            panel_name = panel.get("panel_name", "Unknown")
            tests_count = len(panel.get("tests", []))
            print(f"  {panel_name}: {tests_count} tests")
        
    except ValueError as e:
        print(f"\nError: {e}")
        print("\nPlease configure:")
        print("  1. HuggingFace API key: Set HUGGINGFACE_API_KEY in .env")
        print("  2. LLM configuration in app/config.py")
    except Exception as e:
        print(f"\nPipeline Error: {str(e)}")
        import traceback
        traceback.print_exc()
        print("\nCheck logs above for detailed error information.")


