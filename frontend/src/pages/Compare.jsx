// frontend/src/pages/Compare.jsx

import { useState, useEffect } from "react";
import { ArrowLeft } from "lucide-react";
import { getVerification } from "../api";
import ComparisonTable from "../components/ComparisonTable";
import PriceComparison from "../components/PriceComparison";
import ExaggerationCheck from "../components/ExaggerationCheck";
import DisclosureCheck from "../components/DisclosureCheck";

function Compare({ verificationId, onBack }) {
  const [status, setStatus] = useState("processing");
  const [result, setResult] = useState(null);

  useEffect(() => {
    const timer = setInterval(async () => {
      try {
        const data = await getVerification(verificationId);
        if (data.status === "completed") {
          clearInterval(timer);
          setResult(data);
          setStatus("completed");
        } else if (data.status === "failed") {
          clearInterval(timer);
          setStatus("failed");
        }
      } catch {
        clearInterval(timer);
        setStatus("failed");
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [verificationId]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 헤더 */}
      <header className="border-b border-gray-200 bg-white sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-6 py-3 flex items-center justify-between">
          <button onClick={onBack} className="flex items-center gap-1.5 text-sm text-gray-600 hover:text-gray-900">
            <ArrowLeft className="w-4 h-4" /> 목록
          </button>
          <h1 className="text-sm font-semibold text-gray-900">대조 결과</h1>
          <div className="w-16" /> {/* 균형 맞춤용 */}
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-6 space-y-4">
        {status === "processing" && (
          <div className="border border-gray-200 rounded-lg bg-white p-10 text-center text-gray-500">
            <p className="text-sm font-medium text-gray-700">공적 장부 대조 중…</p>
            <p className="text-xs mt-1">건축물대장 · 실거래가 · 광고 문구를 대조하고 있습니다.</p>
          </div>
        )}

        {status === "failed" && (
          <div className="border border-gray-200 rounded-lg bg-white p-8 text-sm text-gray-500">
            대조에 실패했습니다. 다시 시도해주세요.
          </div>
        )}

        {status === "completed" && result && (
          <>
            <div className="flex items-center gap-2 flex-wrap text-xs text-gray-600">
              <span>대조 결과:</span>
              <span className="text-green-700 font-medium">{result.matched_count} 일치</span>
              <span className="text-gray-300">·</span>
              <span className="text-red-700 font-medium">{result.mismatch_count} 불일치</span>
              <span className="text-gray-300">·</span>
              <span className="text-gray-600 font-medium">{result.unverifiable_count} 확인불가</span>
              <span className="ml-auto text-gray-400">추출 방식: {result.extraction_method}</span>
            </div>

            <ComparisonTable comparisons={result.comparisons} />
            <PriceComparison price_comparison={result.price_comparison} />
            <ExaggerationCheck phrases={result.disclosure_check?.exaggeration_phrases} />
            <DisclosureCheck disclosure={result.disclosure_check} />

            <p className="text-xs text-gray-500 leading-relaxed pt-2">
              본 결과는 광고값과 공적 장부의 대조 결과이며 허위매물 판정이 아닙니다. 계약 전 직접 확인이 필요합니다.
            </p>
          </>
        )}
      </main>
    </div>
  );
}

export default Compare;