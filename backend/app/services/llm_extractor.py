# backend/app/services/llm_extractor.py

import json
from pathlib import Path
from openai import OpenAI

client = OpenAI()

# 프롬프트 파일 로드 (버전 관리)
PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "extract_v1.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

# OpenAI Structured Outputs용 JSON 스키마
EXTRACTION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "listing_extraction",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "exclusive_area_m2": {"type": ["number", "null"]},
                "supply_area_m2":    {"type": ["number", "null"]},
                "floor":             {"type": ["integer", "null"]},
                "total_floors":      {"type": ["integer", "null"]},
                "approval_date":     {"type": ["string", "null"]},
                "main_use":          {"type": ["string", "null"]},
            },
            "required": [
                "exclusive_area_m2", "supply_area_m2", "floor",
                "total_floors", "approval_date", "main_use",
            ],
            "additionalProperties": False,
        },
    },
}

def extract_with_llm(ad_text: str) -> dict:
    """
    광고 원문 → 정형 dict.
    실패 시 예외를 던지지 않고 빈 dict 반환 (호출부에서 폴백 처리)
    """
    if not ad_text or not ad_text.strip():
        return {}

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": ad_text},
            ],
            response_format=EXTRACTION_SCHEMA,   # JSON 스키마 강제
        )
        content = response.choices[0].message.content
        result = json.loads(content)

        # 필드 값이 None인 경우 제거
        return {k: v for k, v in result.items() if v is not None}

    except Exception as e:
        print(f"[llm_extractor] 추출 실패: {e}")
        return {}