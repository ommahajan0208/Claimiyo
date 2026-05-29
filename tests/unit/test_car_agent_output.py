"""Unit tests for car agent output parsing fallbacks."""

import sys
import types

if "ultralytics" not in sys.modules:
    ultralytics_stub = types.ModuleType("ultralytics")

    class _StubYOLO:
        pass

    setattr(ultralytics_stub, "YOLO", _StubYOLO)
    sys.modules["ultralytics"] = ultralytics_stub

if "cv2" not in sys.modules:
    cv2_stub = types.ModuleType("cv2")
    sys.modules["cv2"] = cv2_stub

if "pytesseract" not in sys.modules:
    pytesseract_stub = types.ModuleType("pytesseract")

    class _Output:
        DICT = "dict"

    setattr(pytesseract_stub, "Output", _Output)
    setattr(pytesseract_stub, "image_to_data", lambda *args, **kwargs: {"text": [], "conf": []})
    sys.modules["pytesseract"] = pytesseract_stub

from app.agents.car_agent import _parse_agent_output


class _Action:
    def __init__(self, tool, tool_input=""):
        self.tool = tool
        self.tool_input = tool_input


def test_parse_agent_output_recovers_from_intermediate_steps():
    result = {
        "output": "Agent stopped due to iteration limit or time limit.",
        "intermediate_steps": [
            (_Action("classify_vehicle_damage"), '{"severity": "severe", "confidence": 0.51}'),
            (_Action("get_policy_information"), '{"status": "active", "coverage_limit": 50000.0}'),
            (_Action("estimate_repair_cost"), '{"estimated_cost": 8000.0, "claim_type": "car"}'),
        ],
    }

    parsed = _parse_agent_output(result, "CLM-TEST")

    assert parsed["decision"] == "APPROVE"
    assert parsed["estimated_amount"] == 8000.0
    assert parsed["policy_coverage"] == "covered"
    assert parsed["requires_review"] is False


def test_parse_agent_output_unstructured_without_steps_returns_default_reject():
    result = {
        "output": "Agent stopped due to iteration limit or time limit.",
        "intermediate_steps": [],
    }

    parsed = _parse_agent_output(result, "CLM-TEST")

    assert parsed["decision"] == "REJECT"
    assert parsed["requires_review"] is True
    assert parsed["estimated_amount"] == 0.0
