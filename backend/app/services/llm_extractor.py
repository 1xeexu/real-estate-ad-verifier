# backend/app/services/llm_extractor.py

import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

from google import genai
from google.genai import types

# 프롬프트 파일 로드
PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "extract_v1.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")
DISCLOSURE_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "disclosure_v1.txt"
DISCLOSURE_PROMPT = DISCLOSURE_PROMPT_PATH.read_text(encoding="utf-8")

PYEONG_TO_M2 = 3.3058

def pyeong_to_m2(pyeong: float) -> float:
    """평 → ㎡ 공통 변환"""
    return round(pyeong * PYEONG_TO_M2, 4)

_client = None

def _get_client():
    """Client를 실제로 필요할 때 한 번만 생성 (지연 생성)"""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY가 없습니다")
        _client = genai.Client(api_key=api_key)
    return _client

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "exclusive_area_m2":     {"type": "number", "nullable": True},
        "exclusive_area_pyeong": {"type": "number", "nullable": True},
        "supply_area_m2":        {"type": "number", "nullable": True},
        "supply_area_pyeong":    {"type": "number", "nullable": True},
        "floor":                 {"type": "integer", "nullable": True},
        "total_floors":          {"type": "integer", "nullable": True},
        "approval_date":         {"type": "string", "nullable": True},
        "main_use":              {"type": "string", "nullable": True},
    },
    "required": [
        "exclusive_area_m2", "exclusive_area_pyeong",
        "supply_area_m2", "supply_area_pyeong",
        "floor", "total_floors", "approval_date", "main_use",
    ],
    "propertyOrdering": [
        "exclusive_area_m2", "exclusive_area_pyeong",
        "supply_area_m2", "supply_area_pyeong",
        "floor", "total_floors", "approval_date", "main_use",
    ],
}

def extract_with_llm(ad_text: str) -> dict:
    """
    광고 원문 → 정형 dict.
    실패 시 빈 dict 반환
    """
    if not ad_text or not ad_text.strip():
        return {}

    try:
        client = _get_client()
        response = client.models.generate_content(
            model="gemini-flash-lite-latest",
            contents=ad_text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0,                          # 재현성
                response_mime_type="application/json",  # JSON 강제
                response_schema=RESPONSE_SCHEMA,        # 스키마 강제
            ),
        )
        raw = json.loads(response.text)
        
        # 평 → ㎡ 공통 변환
        result = {}
        # 전용면적: ㎡ 우선, 없으면 평 변환
        if raw.get("exclusive_area_m2") is not None:
            result["exclusive_area_m2"] = raw["exclusive_area_m2"]
        elif raw.get("exclusive_area_pyeong") is not None:
            result["exclusive_area_m2"] = pyeong_to_m2(raw["exclusive_area_pyeong"])
        # 공급면적
        if raw.get("supply_area_m2") is not None:
            result["supply_area_m2"] = raw["supply_area_m2"]
        elif raw.get("supply_area_pyeong") is not None:
            result["supply_area_m2"] = pyeong_to_m2(raw["supply_area_pyeong"])
        # 나머지 필드 (null 아닌 것만)
        for key in ("floor", "total_floors", "approval_date", "main_use"):
            if raw.get(key) is not None:
                result[key] = raw[key]
             
        return result 
           
    except Exception as e:
        print(f"[llm_extractor] 추출 실패: {e}")
        return {}
    
DISCLOSURE_SCHEMA = {
    "type": "object",
    "properties": {
        "exaggeration_phrases": {
            "type": "array",
            "items": {"type": "object", "properties": {
                "phrase": {"type": "string"},
                "category": {"type": "string"},
            }, "required": ["phrase", "category"]},
        },
        "required_items": {
            "type": "array",
            "items": {"type": "object", "properties": {
                "item": {"type": "string"},
                "present": {"type": "boolean"},
            }, "required": ["item", "present"]},
        },
    },
    "required": ["exaggeration_phrases", "required_items"],
}

def detect_disclosure_llm(ad_text: str) -> dict:
    """LLM으로 과장(변형)/명시의무 탐지"""
    if not ad_text or not ad_text.strip():
        return {"exaggeration_phrases": [], "required_items": []}
    try:
        client = _get_client()
        response = client.models.generate_content(
            model="gemini-flash-lite-latest",
            contents=ad_text,
            config=types.GenerateContentConfig(
                system_instruction=DISCLOSURE_PROMPT,
                temperature=0,
                response_mime_type="application/json",
                response_schema=DISCLOSURE_SCHEMA,
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"[detect_disclosure_llm] 실패: {e}")
        return {"exaggeration_phrases": [], "required_items": []}
    
CHECKLIST_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "checklist_v1.txt"
CHECKLIST_PROMPT = CHECKLIST_PROMPT_PATH.read_text(encoding="utf-8")

CHECKLIST_SCHEMA = {
    "type": "object",
    "properties": {
        "custom_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tier":     {"type": "string"},
                    "category": {"type": "string"},
                    "item":     {"type": "string"},
                    "reason":   {"type": "string"},
                    "how":      {"type": "string"},
                },
                "required": ["tier", "category", "item", "reason", "how"],
            },
        },
    },
    "required": ["custom_items"],
}

def generate_checklist_llm(payload: dict) -> dict:
    """
    매물 정보 + 규칙 신호(payload) → 맞춤형 체크리스트 항목
    실패 시 빈 항목 반환
    """
    if not payload:
        return {"custom_items": []}
    try:
        client = _get_client()
        response = client.models.generate_content(
            model="gemini-flash-lite-latest",
            contents=json.dumps(payload, ensure_ascii=False),
            config=types.GenerateContentConfig(
                system_instruction=CHECKLIST_PROMPT,
                temperature=0,
                response_mime_type="application/json",
                response_schema=CHECKLIST_SCHEMA,
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"[generate_checklist_llm] 실패: {e}")
        return {"custom_items": []}

# 전입신고 불가 여부 판정 (규칙 보조용 LLM)
MOVEIN_SCHEMA = {
    "type": "object",
    "properties": {
        "no_move_in": {"type": "boolean"},
        "evidence":   {"type": "string", "nullable": True},
    },
    "required": ["no_move_in"],
}

_MOVEIN_PROMPT = """너는 부동산 광고에서 '전입신고 불가' 신호를 판별하는 도구야.
광고 문구에 전입신고가 불가능하거나 제한된다는 의미가 있으면 no_move_in=true로 판단해.

전입신고 불가로 볼 수 있는 표현 예시:
- "전입신고 불가", "전입 불가", "전입 안됨", "전입안되요", "전입신고 안돼요"
- "전입신고 어려움", "전입 X", "전입신고는 협의"
- "잠만 자는 방", "잠만 주무실 분" (주거용 전입이 어려운 정황)

주의:
- 전입신고가 가능하다거나 언급이 없으면 no_move_in=false.
- 확실하지 않으면 false. 억지로 true로 하지 마.
- evidence에는 판단 근거가 된 광고 속 표현을 그대로 넣어(없으면 null).

광고 문구만 보고 판단해. JSON만 출력해."""

def detect_no_move_in_llm(ad_text: str) -> dict:
    """광고 문구에서 전입신고 불가 신호 판정"""
    if not ad_text or not ad_text.strip():
        return {"no_move_in": False, "evidence": None}
    try:
        client = _get_client()
        response = client.models.generate_content(
            model="gemini-flash-lite-latest",
            contents=ad_text,
            config=types.GenerateContentConfig(
                system_instruction=_MOVEIN_PROMPT,
                temperature=0,
                response_mime_type="application/json",
                response_schema=MOVEIN_SCHEMA,
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"[detect_no_move_in_llm] 실패: {e}")
        return {"no_move_in": False, "evidence": None}