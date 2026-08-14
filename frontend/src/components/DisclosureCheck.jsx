import Section from "./Section";
import { Check, X } from "lucide-react";
import { METHOD_LABEL } from "../utils";

function DisclosureCheck({ disclosure }) {
  if (!disclosure) return null;
  return (
    <Section number="4" title="명시의무 항목" subtitle="공인중개사 의무 표시 항목의 누락 여부를 점검합니다.">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-gray-600">
          누락 항목 <span className="font-semibold text-gray-900">{disclosure.missing_count}건</span>
        </span>
        <span className="inline-flex items-center px-2.5 py-0.5 rounded border border-orange-200 bg-orange-50 text-orange-700 text-xs font-medium">
          {disclosure.risk_level}
        </span>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1.5">
        {(disclosure.required_items || []).map((it) => (
          <div key={it.item} className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2">
              {it.present ? (
                <span className="flex items-center justify-center w-4 h-4 rounded-full bg-green-50 text-green-600">
                  <Check className="w-3 h-3" />
                </span>
              ) : (
                <span className="flex items-center justify-center w-4 h-4 rounded-full bg-red-50 text-red-600">
                  <X className="w-3 h-3" />
                </span>
              )}
              <span className={it.present ? "text-gray-700" : "text-gray-900 font-medium"}>{it.item}</span>
            </span>
            <span className="text-[10px] text-gray-400">{METHOD_LABEL[it.method] || it.method}</span>
          </div>
        ))}
      </div>
    </Section>
  );
}
export default DisclosureCheck;