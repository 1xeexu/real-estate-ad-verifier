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