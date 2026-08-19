// frontend/src/components/Map.jsx

import { useEffect, useRef } from "react";
import { formatKrw } from "../utils";
import coords from "../data/coords.json";

const CENTER = { lat: 37.2794, lng: 127.0159 };

function Map({ listings, onSelect }) {
  const mapRef = useRef(null);
  const mapObj = useRef(null);

  useEffect(() => {
    if (!window.google || !window.google.maps) return;

    // 지도 생성
    if (!mapObj.current) {
      mapObj.current = new window.google.maps.Map(mapRef.current, {
        center: CENTER,
        zoom: 13,
        disableDefaultUI: true,
        zoomControl: true,
        clickableIcons: false,
      });
    }
    const map = mapObj.current;

    // 물방울 SVG 마커 아이콘
    const markerIcon = {
      url:
        "data:image/svg+xml;charset=UTF-8," +
        encodeURIComponent(`
          <svg width="28" height="36" viewBox="0 0 28 36" xmlns="http://www.w3.org/2000/svg">
            <path d="M14 0C6.27 0 0 6.27 0 14C0 24.5 14 36 14 36C14 36 28 24.5 28 14C28 6.27 21.73 0 14 0Z" fill="#111827"/>
            <circle cx="14" cy="14" r="5" fill="white"/>
          </svg>
        `),
      scaledSize: new window.google.maps.Size(20, 26),
      anchor: new window.google.maps.Point(10, 26),
    };

    // hover 정보창 (공용 1개 재사용)
    const infoWindow = new window.google.maps.InfoWindow({
      disableAutoPan: true,
    });
    let closeTimer = null;
    const markers = [];

    listings.forEach((listing) => {
      const c = coords[listing.listing_id];
      if (!c) return; // 좌표 없는 매물 건너뜀

      const marker = new window.google.maps.Marker({
        position: { lat: c.lat, lng: c.lng },
        map,
        icon: markerIcon,
      });

      const infoHtml = `
        <div style="font-family: sans-serif; padding: 2px 4px; white-space: nowrap;">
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

      marker.addListener("mouseover", () => {
        if (closeTimer) {
          clearTimeout(closeTimer);
          closeTimer = null;
        }
        infoWindow.setContent(infoHtml);
        infoWindow.open(map, marker);
      });
      marker.addListener("mouseout", () => {
        closeTimer = setTimeout(() => {
          infoWindow.close();
          closeTimer = null;
        }, 120);
      });
      marker.addListener("click", () => {
        onSelect(listing.listing_id);
      });

      markers.push(marker);
    });

    // 클린업: 마커 제거 (listings 바뀔 때 중복 방지)
    return () => {
      if (closeTimer) clearTimeout(closeTimer);
      markers.forEach((m) => m.setMap(null));
      infoWindow.close();
    };
  }, [listings, onSelect]);

  return <div ref={mapRef} style={{ width: "100%", height: "100%" }} />;
}

export default Map;