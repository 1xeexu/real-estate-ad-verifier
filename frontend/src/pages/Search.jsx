// frontend/src/pages/Search.jsx

import { useState, useEffect } from "react";
import api from "../api";

function Search({ onVerified }) {
  const [listings, setListings] = useState([]);   // 매물 34건
  const [loading, setLoading] = useState(true);    // 로딩 중
  const [error, setError] = useState(null);        // 에러

  // 화면 처음 뜰 때 매물 목록 불러오기
  useEffect(() => {
    api.get("/listings")
      .then((res) => {
        setListings(res.data.data.listings);   // 백엔드 응답: {data: {listings: [...]}}
        setLoading(false);
      })
      .catch((err) => {
        setError("매물을 불러오지 못했습니다.");
        setLoading(false);
      });
  }, []);

  // 카드 클릭 → 대조 요청
  const handleVerify = (listingId) => {
    api.post(`/listings/${listingId}/verification`)
      .then((res) => {
        onVerified(res.data.data.verification_id);
      })
      .catch((err) => {
        alert("대조 요청에 실패했습니다.");
      });
  };

  if (loading) return <div style={{ padding: 24 }}>매물을 불러오는 중…</div>;
  if (error) return <div style={{ padding: 24, color: "crimson" }}>{error}</div>;

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: 24 }}>
      <h1 style={{ marginBottom: 4 }}>허위매물 대조</h1>
      <p style={{ color: "#666", marginTop: 0 }}>
        수원 지역 원룸 {listings.length}건 · 매물을 눌러 대장·시세와 대조해보세요
      </p>

      <div style={{ display: "grid", gap: 12, marginTop: 20 }}>
        {listings.map((listing) => (
          <div
            key={listing.listing_id}
            onClick={() => handleVerify(listing.listing_id)}
            style={{
              border: "1px solid #e0e0e0",
              borderRadius: 8,
              padding: 16,
              cursor: "pointer",
              transition: "box-shadow 0.15s",
            }}
            onMouseEnter={(e) => (e.currentTarget.style.boxShadow = "0 2px 8px rgba(0,0,0,0.1)")}
            onMouseLeave={(e) => (e.currentTarget.style.boxShadow = "none")}
          >
            <div style={{ fontWeight: 600, marginBottom: 4 }}>
              {listing.address}
            </div>
            <div style={{ color: "#666", fontSize: 14 }}>
              {listing.building_type} · 전용 {listing.advertised_area_m2}㎡
            </div>
            <div style={{ fontSize: 14, marginTop: 6 }}>
              보증금 {(listing.deposit_krw / 10000).toLocaleString()}만 /
              월세 {(listing.monthly_rent_krw / 10000).toLocaleString()}만
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default Search;