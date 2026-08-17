// frontend/src/components/ReportDocument.jsx

import ComparisonTable from "./ComparisonTable";
import PriceComparison from "./PriceComparison";
import ExaggerationCheck from "./ExaggerationCheck";
import DisclosureCheck from "./DisclosureCheck";
import Checklist from "./Checklist";
import { formatKrw } from "../utils";

function ReportDocument({ listing, result }) {
  return (
    <div style={{ width: "794px", fontFamily: "sans-serif" }} className="bg-white p-10 text-gray-900">
      {/* 리포트 제목 */}
      <div className="pdf-block border-b border-gray-200 pb-4 mb-5">
        <h1 className="text-xl font-bold">허위매물 대조 분석 리포트</h1>
        <p className="text-xs text-gray-500 mt-1">Fake Estate AI · 공적 장부 대조 결과</p>
      </div>

      {/* 매물 정보 */}
      <div className="pdf-block grid grid-cols-[140px_1fr] gap-y-1.5 text-sm mb-6">
        <div className="text-gray-500">매물 ID</div><div className="font-medium">{listing.listing_id}</div>
        <div className="text-gray-500">주소</div><div className="font-medium">{listing.address}</div>
        <div className="text-gray-500">건물유형</div><div className="font-medium">{listing.building_type}</div>
        <div className="text-gray-500">광고 면적</div><div className="font-medium">{listing.advertised_area_m2} m²</div>
        <div className="text-gray-500">광고 가격</div>
        <div className="font-medium">보증 {formatKrw(listing.deposit_krw)} / 월세 {formatKrw(listing.monthly_rent_krw)}</div>
        <div className="text-gray-500">광고 문구</div><div className="font-medium">{listing.ad_text}</div>
      </div>

      {/* 각 섹션을 pdf-block으로 감싸 페이지 중간 잘림 방지 */}
      <div className="space-y-4">
        <div className="pdf-block"><ComparisonTable comparisons={result.comparisons} /></div>
        <div className="pdf-block"><PriceComparison price_comparison={result.price_comparison} /></div>
        <div className="pdf-block"><ExaggerationCheck phrases={result.disclosure_check?.exaggeration_phrases} /></div>
        <div className="pdf-block"><DisclosureCheck disclosure={result.disclosure_check} /></div>
        <div className="pdf-block"><Checklist checklist={result.checklist} /></div>
      </div>

      <p className="pdf-block mt-6 pt-4 border-t border-gray-200 text-[11px] text-gray-500 leading-relaxed">
        본 결과는 광고값과 공적 장부의 대조 결과이며 허위매물 판정이 아닙니다. 계약 전 직접 확인이 필요합니다.
      </p>
    </div>
  );
}

export default ReportDocument;