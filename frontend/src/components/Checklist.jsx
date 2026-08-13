// frontend/src/components/Checklist.jsx

import Section from "./Section";
import { ClipboardCheck, ShieldCheck } from "lucide-react";

const PRIORITY_META = {
  high:   { label: "중요", cls: "border-red-200 bg-red-50 text-red-700" },
  medium: { label: "권장", cls: "border-amber-200 bg-amber-50 text-amber-700" },
  low:    { label: "참고", cls: "border-gray-200 bg-gray-100 text-gray-500" },
};

function PriorityBadge({ priority }) {
  const meta = PRIORITY_META[priority] || PRIORITY_META.low;
  return (
    <span className={`shrink-0 inline-flex items-center px-1.5 py-0.5 rounded border text-[11px] font-medium ${meta.cls}`}>
      {meta.label}
    </span>
  );
}

function CheckItem({ item }) {
  return (
    <div className="pdf-block border border-gray-200 rounded-lg p-3">
      <div className="flex items-start gap-2">
        <PriorityBadge priority={item.priority} />
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <p className="text-sm font-semibold text-gray-900">{item.item}</p>
            {item.category && (
              <span className="shrink-0 text-[10px] text-gray-400">{item.category}</span>
            )}
          </div>
          {item.reason && (
            <p className="text-xs text-gray-500 mt-1 leading-relaxed">{item.reason}</p>
          )}
          {item.how && (
            <p className="text-xs text-gray-700 mt-1.5 leading-relaxed">
              <span className="text-gray-400">확인 방법 | </span>
              {item.how}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

function Checklist({ checklist }) {
  if (!checklist) return null;

  const custom = checklist.custom_items || [];
  const common = checklist.common_items || [];

  return (
    <Section
      number="5"
      title="현장 확인 체크리스트"
      subtitle="계약 전 방문 시 직접 확인하면 좋은 항목입니다. 이 매물의 조건에 맞춘 항목과 공통 필수 항목으로 나뉩니다."
    >
      {/* 이 매물 맞춤 항목 */}
      {custom.length > 0 && (
        <div className="mb-5">
          <div className="flex items-center gap-1.5 mb-2">
            <ClipboardCheck className="w-4 h-4 text-gray-500" />
            <h4 className="text-sm font-semibold text-gray-900">이 매물 맞춤 확인</h4>
            <span className="text-xs text-gray-400">{custom.length}건</span>
          </div>
          <div className="space-y-2">
            {custom.map((it, i) => (
              <CheckItem key={`custom-${i}`} item={it} />
            ))}
          </div>
        </div>
      )}

      {/* 공통 필수 항목 */}
      <div>
        <div className="flex items-center gap-1.5 mb-2">
          <ShieldCheck className="w-4 h-4 text-gray-500" />
          <h4 className="text-sm font-semibold text-gray-900">공통 필수 확인</h4>
          <span className="text-xs text-gray-400">{common.length}건</span>
        </div>
        <div className="space-y-2">
          {common.map((it) => (
            <CheckItem key={it.id} item={it} />
          ))}
        </div>
      </div>
    </Section>
  );
}

export default Checklist;