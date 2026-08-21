// frontend/src/components/LedgerRisk.jsx

import Section from "./Section";
import { AlertTriangle, ShieldCheck, HelpCircle } from "lucide-react";

function LedgerRisk({ ledgerRisk }) {
  if (!ledgerRisk) return null;

  // 대장 조회 자체가 안 된 경우 → '확인 없음'과 구분해서 표시
  if (ledgerRisk.status !== "available") {
    return (
      <Section number="2" title="대장 기반 위험 정보" subtitle="건축물대장 주용도를 기준으로 계약 전 확인이 필요한 신호를 점검합니다.">
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <HelpCircle className="w-4 h-4 text-gray-400" />
          건축물대장을 조회할 수 없어 위험 정보를 확인하지 못했습니다.
        </div>
      </Section>
    );
  }

  const signals = ledgerRisk.signals || [];

  return (
    <Section number="2" title="대장 기반 위험 정보" subtitle="건축물대장 주용도를 기준으로 계약 전 확인이 필요한 신호를 점검합니다.">
      {signals.length === 0 ? (
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <ShieldCheck className="w-4 h-4 text-green-600" />
          건축물대장 주용도 기준 특이 신호가 확인되지 않았습니다.
        </div>
      ) : (
        <div className="space-y-2">
          {signals.map((sig) => (
            <div
              key={sig.code}
              className="flex items-start gap-2.5 rounded-md border border-red-200 bg-red-50 px-3 py-2.5"
            >
              <AlertTriangle className="w-4 h-4 text-red-600 mt-0.5 shrink-0" />
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-red-800">계약 위험</span>
                  {sig.evidence?.matched_keyword && (
                    <span className="text-xs px-1.5 py-0.5 rounded bg-red-100 text-red-700">
                      {sig.evidence.matched_keyword}
                    </span>
                  )}
                </div>
                <p className="text-sm text-red-900 mt-0.5">{sig.message}</p>
                {(sig.evidence?.main_purpose || sig.evidence?.detail_purpose) && (
                  <p className="text-[11px] text-red-600 mt-1">
                    대장 주용도: {sig.evidence.main_purpose || "—"}
                    {sig.evidence.detail_purpose ? ` / ${sig.evidence.detail_purpose}` : ""}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </Section>
  );
}

export default LedgerRisk;