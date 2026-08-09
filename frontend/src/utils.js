// frontend/src/utils.js

// 원 → "400만원"
export function formatKrw(krw) {
  if (krw == null) return "-";
  const man = krw / 10000;
  return `${man.toLocaleString()}만원`;
}

// 대장값 null이면 "확인불가"
export function displayValue(value, unit) {
  if (value == null) return "확인불가";
  return unit ? `${value} ${unit}` : String(value);
}

// 대조 상태 라벨/색상
export const STATUS_META = {
  match:        { label: "일치",   dot: "bg-green-500", badge: "bg-green-50 text-green-700 border-green-200" },
  mismatch:     { label: "불일치", dot: "bg-red-500",   badge: "bg-red-50 text-red-700 border-red-200" },
  unverifiable: { label: "확인불가", dot: "bg-gray-400", badge: "bg-gray-50 text-gray-600 border-gray-200" },
};

// 과장 탐지 방식 라벨
export const METHOD_LABEL = { rule: "규칙", llm: "AI", "rule+llm": "규칙+AI" };