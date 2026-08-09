import Section from "./Section";
import { formatKrw } from "../utils";

function Row({ label, value, highlight }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
      <span className="text-sm text-gray-600">{label}</span>
      <span className={highlight ? "text-sm font-semibold text-gray-900" : "text-sm text-gray-800"}>{value}</span>
    </div>
  );
}

function PriceComparison({ price_comparison }) {
  if (!price_comparison || !price_comparison.nearby_median_monthly_rent_krw) return null;
  const p = price_comparison;
  const depDiff = p.advertised_deposit_krw - p.nearby_median_deposit_krw;
  const rentDiff = p.advertised_monthly_rent_krw - p.nearby_median_monthly_rent_krw;
  return (
    <Section number="2" title="실거래가 비교" subtitle="국토교통부 실거래가 공개시스템의 인근 거래 데이터와 광고 가격을 비교합니다.">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8">
        <div>
          <Row label="광고 보증금" value={formatKrw(p.advertised_deposit_krw)} highlight />
          <Row label="인근 중위 보증금" value={formatKrw(p.nearby_median_deposit_krw)} />
          <Row label="보증금 차이" value={`${depDiff >= 0 ? "+" : ""}${formatKrw(depDiff)}`} />
        </div>
        <div>
          <Row label="광고 월세" value={formatKrw(p.advertised_monthly_rent_krw)} highlight />
          <Row label="인근 중위 월세" value={formatKrw(p.nearby_median_monthly_rent_krw)} />
          <Row label="월세 차이" value={`${rentDiff >= 0 ? "+" : ""}${formatKrw(rentDiff)}`} />
        </div>
      </div>
      <div className="mt-3 text-xs text-gray-500 space-y-0.5">
        <p>비교 기준: {p.note}</p>
        <p>인근 거래 수: {p.nearby_transactions_count?.toLocaleString()}건 · 출처: {p.source}</p>
      </div>
    </Section>
  );
}
export default PriceComparison;