// frontend/src/pages/Compare.jsx

import { useState, useEffect } from "react";
import api from "../api";

function Compare({ verificationId, onBack }) {
  const [status, setStatus] = useState("processing");
  const [result, setResult] = useState(null);

  // 결과 폴링 (2초마다 상태 확인)
  useEffect(() => {
    const timer = setInterval(async () => {
      try {
        const res = await api.get(`/verifications/${verificationId}`);
        const data = res.data.data;
        if (data.status === "completed") {
          clearInterval(timer);
          setResult(data);
          setStatus("completed");
        } else if (data.status === "failed") {
          clearInterval(timer);
          setStatus("failed");
        }
      } catch (err) {
        clearInterval(timer);
        setStatus("failed");
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [verificationId]);

  // 로딩
  if (status === "processing") {
    return (
      <div style={{ maxWidth: 700, margin: "0 auto", padding: 24, textAlign: "center" }}>
        <p>대조 중입니다…</p>
        <p style={{ color: "#888", fontSize: 14 }}>건축물대장·실거래가를 조회하고 있어요</p>
      </div>
    );
  }

  // 실패
  if (status === "failed") {
    return (
      <div style={{ maxWidth: 700, margin: "0 auto", padding: 24 }}>
        <button onClick={onBack} style={backBtn}>← 목록으로</button>
        <p style={{ color: "crimson" }}>대조에 실패했습니다. 다시 시도해주세요.</p>
      </div>
    );
  }

  const disclosure = result.disclosure_check || {};
  const price = result.price_comparison || {};

  return (
    <div style={{ maxWidth: 700, margin: "0 auto", padding: 24, fontFamily: "sans-serif" }}>
      <button onClick={onBack} style={backBtn}>← 목록으로</button>

      <h1 style={{ marginBottom: 4 }}>대조 결과</h1>
      <p style={{ color: "#666", marginTop: 0 }}>
        일치 {result.matched_count} · 불일치 {result.mismatch_count} · 확인불가 {result.unverifiable_count}
      </p>

      {/* 1. 건축물대장 대조 */}
      <section style={sectionStyle}>
        <h2 style={h2Style}>건축물대장 대조</h2>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f4f4f4" }}>
              <th style={cell}>항목</th>
              <th style={cell}>광고 표시값</th>
              <th style={cell}>대장값</th>
              <th style={cell}>결과</th>
            </tr>
          </thead>
          <tbody>
            {result.comparisons.map((c) => (
              <tr key={c.field} style={{ background: bgByStatus(c.match_status) }}>
                <td style={cell}>{c.label}</td>
                <td style={cell}>{c.advertised_value ?? "-"}</td>
                <td style={cell}>{c.ledger_value ?? "-"}</td>
                <td style={cell}>{statusLabel(c.match_status)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* 2. 실거래가 비교 */}
      {price.nearby_median_monthly_rent_krw && (
        <section style={sectionStyle}>
          <h2 style={h2Style}>실거래가 비교</h2>
          <p style={{ margin: "4px 0" }}>
            광고 월세 <b>{(price.advertised_monthly_rent_krw / 10000).toLocaleString()}만원</b>
            {" · "}
            인근 중앙값 <b>{(price.nearby_median_monthly_rent_krw / 10000).toLocaleString()}만원</b>
          </p>
          <p style={{ color: "#888", fontSize: 13, margin: "4px 0" }}>
            {price.note} (실거래 {price.nearby_transactions_count}건 기준)
          </p>
        </section>
      )}

      {/* 3. 과장 표현 */}
      <section style={sectionStyle}>
        <h2 style={h2Style}>과장 표현 확인</h2>
        {disclosure.exaggeration_phrases?.length > 0 ? (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {disclosure.exaggeration_phrases.map((e, i) => (
              <span key={i} style={tagStyle}>
                {e.phrase} <span style={{ color: "#999", fontSize: 12 }}>({e.category})</span>
              </span>
            ))}
          </div>
        ) : (
          <p style={{ color: "#666" }}>특이사항 없음</p>
        )}
      </section>

      {/* 4. 명시의무 */}
      <section style={sectionStyle}>
        <h2 style={h2Style}>명시의무 항목</h2>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          {disclosure.required_items?.map((item, i) => (
            <span key={i} style={item.present ? okTag : missingTag}>
              {item.item} {item.present ? "✓" : "누락"}
            </span>
          ))}
        </div>
      </section>

      {/* 안내 문구 (판정 금지) */}
      <p style={{ color: "#999", fontSize: 12, marginTop: 24, lineHeight: 1.6 }}>
        본 결과는 광고 표시값과 공적 장부의 대조 및 표현 확인 결과이며,
        허위매물 여부에 대한 판정이 아닙니다. 실제 계약 전 직접 확인이 필요합니다.
      </p>
    </div>
  );
}

// 스타일
const backBtn = { marginBottom: 16, padding: "6px 12px", cursor: "pointer" };
const sectionStyle = { marginTop: 24 };
const h2Style = { fontSize: 16, borderBottom: "2px solid #333", paddingBottom: 6 };
const cell = { border: "1px solid #ddd", padding: 10, textAlign: "left", fontSize: 14 };
const tagStyle = { background: "#fff3e0", padding: "6px 12px", borderRadius: 16, fontSize: 14 };
const okTag = { background: "#e8f5e9", padding: "4px 10px", borderRadius: 12, fontSize: 13, color: "#2e7d32" };
const missingTag = { background: "#ffebee", padding: "4px 10px", borderRadius: 12, fontSize: 13, color: "#c62828" };

function bgByStatus(s) {
  if (s === "mismatch") return "#fff0f0";
  if (s === "match") return "#f0fff0";
  return "white";
}
function statusLabel(s) {
  if (s === "match") return "일치";
  if (s === "mismatch") return "불일치";
  return "확인불가";
}

export default Compare;