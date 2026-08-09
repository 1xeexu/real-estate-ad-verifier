// frontend/src/pages/Search.jsx

import { useState, useEffect } from "react";
import { House, HousePlus } from "lucide-react";
import { fetchListings, requestVerification } from "../api";
import ListingCard from "../components/ListingCard";
import Map from "../components/Map";

function Search({ onVerified }) {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchListings()
      .then((l) => {
        setListings(l);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const handleOpen = async (listingId) => {
    try {
      const vId = await requestVerification(listingId);
      onVerified(vId);   // App으로 전달 → Compare 화면
    } catch {
      alert("대조 요청에 실패했습니다.");
    }
  };

  return (
    <div className="min-h-screen bg-white">
      {/* 헤더 */}
      <header className="border-b border-gray-200 bg-white sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <HousePlus className="w-6 h-6 text-gray-900" />
            <div>
              <h1 className="text-lg font-semibold text-gray-900">Fake Estate AI</h1>
              <p className="text-xs text-gray-500">허위매물 대조 분석 · 수원 원룸/오피스텔</p>
            </div>
          </div>
          <div className="text-sm text-gray-600">
            총 <strong className="text-gray-900">{listings.length}</strong>건
          </div>
        </div>
      </header>

      {/* 좌: 리스트, 우: 지도 */}
      <div className="max-w-[1400px] mx-auto lg:grid lg:grid-cols-2">
        <div className="p-4 space-y-3 lg:h-[calc(100vh-73px)] lg:overflow-y-auto">
          {loading
            ? [...Array(6)].map((_, i) => (
                <div key={i} className="h-24 rounded-lg bg-gray-100 animate-pulse" />
              ))
            : listings.map((l) => (
                <ListingCard
                  key={l.listing_id}
                  listing={l}
                  onClick={() => handleOpen(l.listing_id)}
                />
              ))}
        </div>
        <div className="h-[55vh] lg:h-[calc(100vh-73px)] border-t lg:border-t-0 lg:border-l border-gray-200">
          {!loading && <Map listings={listings} onSelect={handleOpen} />}
        </div>
      </div>
    </div>
  );
}

export default Search;