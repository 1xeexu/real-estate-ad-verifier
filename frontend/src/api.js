// frontend/src/api.js

import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api/v1",
});

// 매물 목록 (34건)
export async function fetchListings() {
  const res = await api.get("/listings");
  return res.data.data.listings;
}

// 대조 요청 → verification_id 반환
export async function requestVerification(listingId) {
  const res = await api.post(`/listings/${listingId}/verification`);
  return res.data.data.verification_id;
}

// 대조 결과 조회
export async function getVerification(verificationId) {
  const res = await api.get(`/verifications/${verificationId}`);
  return res.data.data;
}

export default api;