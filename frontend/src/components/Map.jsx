// frontend/src/components/Map.jsx

import { useEffect, useRef } from "react";
import { formatKrw } from "../utils";

function Map({ listings, onSelect }) {
  const mapRef = useRef(null);

  useEffect(() => {
    const loadMap = () => {
      window.kakao.maps.load(() => {
        const map = new window.kakao.maps.Map(mapRef.current, {
          center: new window.kakao.maps.LatLng(37.2820, 126.9943),
          level: 7,
        });

        const geocoder = new window.kakao.maps.services.Geocoder();

        listings.forEach((listing) => {
          geocoder.addressSearch(listing.address, (result, status) => {
            if (status === window.kakao.maps.services.Status.OK) {
              const coords = new window.kakao.maps.LatLng(result[0].y, result[0].x);

              // 커스텀 마커
              const markerContent = document.createElement("div");
              markerContent.style.cssText = "cursor: pointer; transform: translate(-50%, -100%);";
              markerContent.innerHTML = `
                <svg width="20" height="26" viewBox="0 0 28 36" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M14 0C6.27 0 0 6.27 0 14C0 24.5 14 36 14 36C14 36 28 24.5 28 14C28 6.27 21.73 0 14 0Z" fill="#111827"/>
                  <circle cx="14" cy="14" r="5" fill="white"/>
                </svg>
              `;

              // 커스텀 오버레이로 마커 표시
              const customMarker = new window.kakao.maps.CustomOverlay({
                position: coords,
                content: markerContent,
                yAnchor: 1,
              });
              customMarker.setMap(map);

              // hover 정보 카드
              const infoContent = document.createElement("div");
              infoContent.style.display = "none";
              infoContent.innerHTML = `
                <div style="
                  position: relative;
                  transform: translate(-50%, calc(-100% - 42px));
                  background: white;
                  border: 1px solid #e5e7eb;
                  border-radius: 8px;
                  padding: 10px 12px;
                  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                  white-space: nowrap;
                  font-family: sans-serif;
                  pointer-events: none;
                ">
                  <div style="font-size: 11px; color: #9ca3af; margin-bottom: 2px;">
                    ${listing.listing_id} · ${listing.building_type}
                  </div>
                  <div style="font-size: 13px; font-weight: 600; color: #111827;">
                    ${listing.address}
                  </div>
                  <div style="font-size: 12px; color: #4b5563; margin-top: 4px;">
                    전용 ${listing.advertised_area_m2}m² · 보증 ${formatKrw(listing.deposit_krw)} · 월세 ${formatKrw(listing.monthly_rent_krw)}
                  </div>
                </div>
              `;

              const infoOverlay = new window.kakao.maps.CustomOverlay({
                position: coords,
                content: infoContent,
                yAnchor: 1,
                zIndex: 10,
              });
              infoOverlay.setMap(map);

              // hover 이벤트
              markerContent.addEventListener("mouseenter", () => {
                infoContent.style.display = "block";
              });
              markerContent.addEventListener("mouseleave", () => {
                infoContent.style.display = "none";
              });

              // 클릭 → 대조
              markerContent.addEventListener("click", () => {
                onSelect(listing.listing_id);
              });
            }
          });
        });
      });
    };

    if (window.kakao && window.kakao.maps) {
      loadMap();
    } else {
      const script = document.querySelector('script[src*="dapi.kakao.com"]');
      if (script) {
        script.addEventListener("load", loadMap);
        return () => script.removeEventListener("load", loadMap);
      }
    }
  }, [listings, onSelect]);

  return <div ref={mapRef} style={{ width: "100%", height: "100%" }} />;
}

export default Map;