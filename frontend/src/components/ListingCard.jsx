// frontend/src/components/ListingCard.jsx

import { ChevronRight } from "lucide-react";
import { formatKrw } from "../utils";

function ListingCard({ listing, onClick }) {
  return (
    <button
      onClick={onClick}
      className="w-full text-left border border-gray-200 rounded-lg bg-white p-4 transition-colors hover:border-gray-400"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono text-gray-400">{listing.listing_id}</span>
            <span className="text-xs px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">
              {listing.building_type}
            </span>
          </div>
          <p className="text-sm font-medium text-gray-900 truncate">{listing.address}</p>
          <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{listing.ad_text}</p>
        </div>
        <ChevronRight className="w-4 h-4 text-gray-400 shrink-0 mt-1" />
      </div>
      <div className="flex items-center gap-4 mt-3 text-xs text-gray-700">
        <span>전용 <strong className="font-medium">{listing.advertised_area_m2}m²</strong></span>
        <span>보증 <strong className="font-medium">{formatKrw(listing.deposit_krw)}</strong></span>
        <span>월세 <strong className="font-medium">{formatKrw(listing.monthly_rent_krw)}</strong></span>
      </div>
    </button>
  );
}

export default ListingCard;