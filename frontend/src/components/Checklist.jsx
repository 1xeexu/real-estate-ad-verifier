// frontend/src/components/Checklist.jsx

import Section from "./Section";
import { ClipboardCheck, ShieldCheck, AlertTriangle, Eye, FileText } from "lucide-react";

const TIER_META = {
  tier1: {
    icon: AlertTriangle,
    badge: "border-red-200 bg-red-50 text-red-700",
    dot: "text-red-500",
  },
  tier2: {
    icon: Eye,
    badge: "border-amber-200 bg-amber-50 text-amber-700",
    dot: "text-amber-500",
  },
  tier3: {
    icon: FileText,
    badge: "border-gray-200 bg-gray-100 text-gray-500",
    dot: "text-gray-400",
  },
};

const PRIORITY_META = {
  high:   { label: "중요", cls: "border-red-200 bg-red-50 text-red-700" },
  medium: { label: "권장", cls: "border-amber-200 bg-amber-50 text-amber-700" },
  low:    { label: "참고", cls: "border-gray-200 bg-gray-100 text-gray-500" },
};

function CustomItem({ item }) {
  return (
    <div className="pdf-block border border-gray-200 rounded-lg p-3">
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
  );
}

function PriorityBadge({ priority }) {
  const meta = PRIORITY_META[priority] || PRIORITY_META.low;
  return (
    <span className={`shrink-0 inline-flex items-center px-1.5 py-0.5 rounded border text-[11px] font-medium ${meta.cls}`}>
      {meta.label}
    </span>
  );
}

function CommonItem({ item }) {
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

  const groups = checklist.custom_groups || [];
  const common = checklist.common_items || [];

  return (
    <Section
      number="5"
      title="현장 확인 체크리스트"
      subtitle="계약 전 방문 시 직접 확인하면 좋은 항목입니다. 이 매물의 위험 신호는 심각도 3단계로, 그 아래 공통 필수 항목이 이어집니다."
    >
      {/* 이 매물 위험 신호 (tier 3단계) */}
      {groups.length > 0 && (
        <div className="mb-5 space-y-4">
          <div className="flex items-center gap-1.5">
            <ClipboardCheck className="w-4 h-4 text-gray-500" />
            <h4 className="text-sm font-semibold text-gray-900">이 매물 위험 신호</h4>
          </div>

          {groups.map((g) => {
            const meta = TIER_META[g.tier] || TIER_META.tier3;
            const Icon = meta.icon;
            return (
              <div key={g.tier} className="pdf-block">
                {/* 단계 헤더 */}
                <div className="flex items-center gap-2 mb-2">
                  <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-xs font-semibold ${meta.badge}`}>
                    <Icon className="w-3.5 h-3.5" />
                    {g.label}
                  </span>
                  <span className="text-xs text-gray-400">{g.desc}</span>
                </div>
                {/* 단계별 항목 */}
                <div className="space-y-2">
                  {g.items.map((it, i) => (
                    <CustomItem key={`${g.tier}-${i}`} item={it} />
                  ))}
                </div>
              </div>
            );
          })}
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
            <CommonItem key={it.id} item={it} />
          ))}
        </div>
      </div>
    </Section>
  );
}

export default Checklist;