// frontend/src/components/PriceComparison.jsx

import { useState, useEffect } from "react";
import { ChevronDown, Loader2 } from "lucide-react";
import Section from "./Section";
import { formatKrw } from "../utils";
import { fetchPrice } from "../api";

function Row({ label, value, highlight }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
      <span className="text-sm text-gray-600">{label}</span>
      <span className={highlight ? "text-sm font-semibold text-gray-900" : "text-sm text-gray-800"}>{value}</span>
    </div>
  );
}

function PriceComparison({ price_comparison, listingId }) {
  const [price, setPrice] = useState(price_comparison);
  const [filters, setFilters] = useState({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setPrice(price_comparison);
  }, [price_comparison]);

  const applyFilter = async (key, value) => {
    const newFilters = { ...filters, [key]: value || undefined };
    setFilters(newFilters);
    setLoading(true);
    try {
      const params = { ...newFilters };
      if (newFilters.area === "15-40") { params.min_area_m2 = 15; params.max_area_m2 = 40; }
      else if (newFilters.area === "40-60") { params.min_area_m2 = 40; params.max_area_m2 = 60; }
      delete params.area;

      const result = await fetchPrice(listingId, params);
      setPrice(result);
    } catch (e) {
      console.log("실거래가 조회 실패:", e);
    } finally {
      setLoading(false);
    }
  };

  if (!price) return null;
  const p = price;

  // 실거래가 조회 결과 유효성: 인근 거래가 없거나 중앙값이 없으면 '확인 불가'로 처리
  const hasDeposit = p.nearby_median_deposit_krw != null;
  const hasRent = p.nearby_median_monthly_rent_krw != null;
  const hasAnyData = (p.nearby_transactions_count || 0) > 0 && (hasDeposit || hasRent);

  const depDiff = hasDeposit ? (p.advertised_deposit_krw || 0) - p.nearby_median_deposit_krw : null;
  const rentDiff = hasRent ? (p.advertised_monthly_rent_krw || 0) - p.nearby_median_monthly_rent_krw : null;

  const selectClass =
    "appearance-none text-xs text-gray-700 border border-gray-200 rounded-lg pl-3 pr-8 py-1.5 bg-white ";

  return (
    <Section number="3" title="실거래가 비교" subtitle="국토교통부 실거래가 공개시스템의 인근 거래 데이터와 광고 가격을 비교합니다.">
      <div className="flex flex-wrap items-center gap-2 mb-4">
        <span className="text-xs font-medium text-gray-500">비교 조건</span>
        <div className="relative">
          <select className={selectClass} onChange={(e) => applyFilter("property_type", e.target.value)}>
            <option value="">전체 유형</option>
            <option value="오피스텔">오피스텔</option>
            <option value="단독다가구">단독·다가구</option>
            <option value="연립다세대">연립·다세대</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-gray-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
        <div className="relative">
          <select className={selectClass} onChange={(e) => applyFilter("trade_type", e.target.value)}>
            <option value="">전체 거래</option>
            <option value="월세">월세</option>
            <option value="전세">전세</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-gray-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
        <div className="relative">
          <select className={selectClass} onChange={(e) => applyFilter("area", e.target.value)}>
            <option value="">전체 면적</option>
            <option value="15-40">15~40㎡</option>
            <option value="40-60">40~60㎡</option>
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-gray-400 absolute right-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
        {loading && (
          <span className="flex items-center gap-1 text-xs text-gray-400">
            <Loader2 className="w-3 h-3 animate-spin" /> 조회 중
          </span>
        )}
      </div>

      {!hasAnyData ? (
        <div className="text-sm text-gray-500 py-2">
          인근 실거래 데이터가 없어 시세를 비교할 수 없습니다.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8">
          <div>
            <Row label="광고 보증금" value={formatKrw(p.advertised_deposit_krw)} highlight />
            <Row label="인근 중위 보증금" value={hasDeposit ? formatKrw(p.nearby_median_deposit_krw) : "확인 불가"} />
            {depDiff != null && (
              <Row label="보증금 차이" value={`${depDiff >= 0 ? "+" : ""}${formatKrw(depDiff)}`} />
            )}
          </div>
          <div>
            <Row label="광고 월세" value={formatKrw(p.advertised_monthly_rent_krw)} highlight />
            <Row label="인근 중위 월세" value={hasRent ? formatKrw(p.nearby_median_monthly_rent_krw) : "확인 불가"} />
            {rentDiff != null && (
              <Row label="월세 차이" value={`${rentDiff >= 0 ? "+" : ""}${formatKrw(rentDiff)}`} />
            )}
          </div>
        </div>
      )}

      {hasAnyData && (
        <p className="mt-3 text-xs text-gray-500">
          인근 거래 {p.nearby_transactions_count?.toLocaleString()}건 · 출처: {p.source}
        </p>
      )}
    </Section>
  );
}

export default PriceComparison;