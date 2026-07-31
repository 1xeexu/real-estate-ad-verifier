# backend/app/services/llm_extractor.py

import os
from pathlib import Path
from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# 프롬프트 파일 로드
PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "extract_v1.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "exclusive_area_m2": {"type": "number", "nullable": True},
        "supply_area_m2":     {"type": "number", "nullable": True},
        "floor":              {"type": "integer", "nullable": True},
        "total_floors":       {"type": "integer", "nullable": True},
        "approval_date":      {"type": "string", "nullable": True},
        "main_use":           {"type": "string", "nullable": True},
    },
    "required": [
        "exclusive_area_m2", "supply_area_m2", "floor",
        "total_floors", "approval_date", "main_use",
    ],
    "propertyOrdering": [
        "exclusive_area_m2", "supply_area_m2", "floor",
        "total_floors", "approval_date", "main_use",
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
        import json
        result = json.loads(response.text)

        # null 필드 제거
        return {k: v for k, v in result.items() if v is not None}

    except Exception as e:
        print(f"[llm_extractor] 추출 실패: {e}")
        return {}