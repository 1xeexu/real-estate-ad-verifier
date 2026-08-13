// frontend/src/pages/Compare.jsx

import { useState, useEffect, useRef } from "react";
import { ArrowLeft, FileDown, Loader2 } from "lucide-react";
import { getVerification, fetchListings } from "../api";
import ComparisonTable from "../components/ComparisonTable";
import PriceComparison from "../components/PriceComparison";
import ExaggerationCheck from "../components/ExaggerationCheck";
import DisclosureCheck from "../components/DisclosureCheck";
import Checklist from "../components/Checklist";
import ReportDocument from "../components/ReportDocument";
import { exportElementToPdf } from "../pdfReport";
import { formatKrw } from "../utils";

function Compare({ verificationId, onBack }) {
  const [status, setStatus] = useState("processing");
  const [result, setResult] = useState(null);
  const [listing, setListing] = useState(null);
  const [exporting, setExporting] = useState(false);
  const reportRef = useRef(null);

  useEffect(() => {
    const timer = setInterval(async () => {
      try {
        const data = await getVerification(verificationId);
        if (data.status === "completed") {
          clearInterval(timer);
          setResult(data);
          setStatus("completed");
          const listings = await fetchListings();
          setListing(listings.find((l) => l.listing_id === data.listing_id));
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

  const handleExport = async () => {
    if (!reportRef.current) return;
    setExporting(true);
    try {
      await exportElementToPdf(reportRef.current, `대조리포트_${result.listing_id}.pdf`);
    } finally {
      setExporting(false);
    }
  };

  const canExport = status === "completed" && result && listing;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 헤더 */}
      <header className="border-b border-gray-200 bg-white sticky top-0 z-10">
        <div className="relative px-6 py-3 flex items-center justify-between">
          <button onClick={onBack} className="flex items-center gap-1.5 text-sm text-gray-600 hover:text-gray-900">
            <ArrowLeft className="w-4 h-4" /> 목록
          </button>

          <h1 className="absolute left-1/2 -translate-x-1/2 text-sm font-semibold text-gray-900">
            대조 결과
          </h1>

          <button
            onClick={handleExport}
            disabled={!canExport || exporting}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-gray-900 text-white text-sm font-medium disabled:bg-gray-300 hover:bg-gray-700"
          >
            {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileDown className="w-4 h-4" />}
            리포트 PDF 저장
          </button>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-6 space-y-4">
        {status === "processing" && (
          <div className="flex flex-col items-center justify-center text-center py-32 text-gray-500">
            <Loader2 className="w-8 h-8 animate-spin mb-4 text-gray-400" />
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
            {/* 매물 정보 카드 */}
            {listing && (
              <div className="border border-gray-200 rounded-lg bg-white p-4">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-mono text-gray-400">{listing.listing_id}</span>
                  <span className="text-xs px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">
                    {listing.building_type}
                  </span>
                </div>
                <p className="text-base font-semibold text-gray-900">{listing.address}</p>
                <p className="text-sm text-gray-500 mt-1">{listing.ad_text}</p>
                <div className="flex flex-wrap gap-4 mt-3 text-sm text-gray-700">
                  <span>전용 <strong className="font-medium">{listing.advertised_area_m2}m²</strong></span>
                  <span>보증 <strong className="font-medium">{formatKrw(listing.deposit_krw)}</strong></span>
                  <span>월세 <strong className="font-medium">{formatKrw(listing.monthly_rent_krw)}</strong></span>
                </div>
              </div>
            )}

            {/* 대조 결과 요약 */}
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
            <PriceComparison price_comparison={result.price_comparison} listingId={result.listing_id} />
            <ExaggerationCheck phrases={result.disclosure_check?.exaggeration_phrases} />
            <DisclosureCheck disclosure={result.disclosure_check} />
            <Checklist checklist={result.checklist} />

            {/* 하단 PDF 버튼 */}
            <div className="border-t border-gray-200 pt-4">
              <button
                onClick={handleExport}
                disabled={!canExport || exporting}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-gray-900 text-white text-sm font-medium disabled:bg-gray-300 hover:bg-gray-700"
              >
                {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileDown className="w-4 h-4" />}
                리포트 PDF 저장
              </button>

              <p className="text-xs text-gray-500 leading-relaxed pt-2">
                본 결과는 광고값과 공적 장부의 대조 결과이며 허위매물 판정이 아닙니다. 계약 전 직접 확인이 필요합니다.
              </p>
            </div>
          </>
        )}
      </main>

      {/* PDF 캡처용 숨겨진 리포트 (화면 밖에 위치) */}
      <div style={{ position: "fixed", left: "-99999px", top: 0 }}>
        <div ref={reportRef}>
          {listing && result && <ReportDocument listing={listing} result={result} />}
        </div>
      </div>
    </div>
  );
}

export default Compare;