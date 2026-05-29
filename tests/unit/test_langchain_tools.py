"""Unit tests for LangChain tool wrappers."""
import json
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

from app.tools import langchain_tools as lt


def test_classify_vehicle_damage_parses_multiple_paths(monkeypatch, tmp_path):
    uploads_dir = tmp_path / "data" / "uploads"
    claim_dir = uploads_dir / "CLM-TEST"
    claim_dir.mkdir(parents=True)

    img1 = claim_dir / "damage_scene.png"
    img2 = claim_dir / "rear_bump_damage.jpg"
    img1.write_bytes(b"x")
    img2.write_bytes(b"y")

    monkeypatch.setattr(lt, "UPLOAD_DIR", uploads_dir)

    captured = {}

    def fake_classify_damage(image_input):
        captured["image_input"] = image_input
        return {
            "severity": "moderate",
            "confidence": 0.87,
            "damage_types": ["dent"],
        }

    monkeypatch.setattr(lt.damage_classifier, "classify_damage", fake_classify_damage)

    tool_input = "uploads/CLM-TEST/damage_scene.png, uploads/CLM-TEST/rear_bump_damage.jpg"
    result_text = lt.classify_vehicle_damage(tool_input)
    result = json.loads(result_text)

    assert isinstance(captured["image_input"], list)
    assert len(captured["image_input"]) == 2
    assert captured["image_input"][0].endswith("damage_scene.png")
    assert captured["image_input"][1].endswith("rear_bump_damage.jpg")
    assert result["severity"] == "moderate"


def test_detect_ai_generated_image_aggregates_multi_input(monkeypatch, tmp_path):
    uploads_dir = tmp_path / "data" / "uploads"
    claim_dir = uploads_dir / "CLM-TEST"
    claim_dir.mkdir(parents=True)

    img1 = claim_dir / "img_1.png"
    img2 = claim_dir / "img_2.png"
    img1.write_bytes(b"x")
    img2.write_bytes(b"y")

    monkeypatch.setattr(lt, "UPLOAD_DIR", uploads_dir)

    def fake_detect(path):
        if path.endswith("img_1.png"):
            return {
                "is_ai_generated": False,
                "confidence": 0.9,
                "artificial_score": 0.1,
                "human_score": 0.9,
                "prediction": "human",
            }
        return {
            "is_ai_generated": True,
            "confidence": 0.8,
            "artificial_score": 0.85,
            "human_score": 0.15,
            "prediction": "artificial",
        }

    monkeypatch.setattr(lt.ai_image_detector, "detect_ai_image", fake_detect)

    tool_input = "uploads/CLM-TEST/img_1.png\nuploads/CLM-TEST/img_2.png"
    result_text = lt.detect_ai_generated_image(tool_input)
    result = json.loads(result_text)

    assert result["images_analyzed"] == 2
    assert result["is_ai_generated"] is True
    assert result["prediction"] == "artificial"
    assert len(result["per_image_results"]) == 2


def test_estimate_repair_cost_parses_key_value_blob(monkeypatch):
    captured = {}

    def fake_estimate_cost(input_data):
        captured["input_data"] = input_data
        return 8123.45

    monkeypatch.setattr(lt.estimate, "estimate_cost", fake_estimate_cost)

    blob_input = (
        'claim_type="car", damage_severity="severe", vehicle_info=None, diagnosis_codes=None, '
        'policy_info={"policy_number":"CAR-2024-001234","policy_type":"car","coverage_limit":50000.0}'
    )
    result_text = lt.estimate_repair_cost(blob_input)
    result = json.loads(result_text)

    assert captured["input_data"]["claim_type"] == "car"
    assert captured["input_data"]["damage_severity"] == "severe"
    assert captured["input_data"]["policy_info"]["policy_number"] == "CAR-2024-001234"
    assert result["estimated_cost"] == 8123.45
    assert result["claim_type"] == "car"


def test_extract_text_from_image_ignores_placeholder_input(monkeypatch):
    called = {"count": 0}

    def fake_extract_text(_):
        called["count"] += 1
        return "unexpected"

    monkeypatch.setattr(lt.ocr, "extract_text", fake_extract_text)

    result = lt.extract_text_from_image("None (no document images provided)")

    assert result == "No image paths provided."
    assert called["count"] == 0
