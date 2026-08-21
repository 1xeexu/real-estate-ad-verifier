// frontend/scripts/geocode.mjs
// listings.csv의 지번주소를 구글 Geocoding으로 좌표 변환 → coords.json 생성
// 실행: cd frontend && node scripts/geocode.mjs

import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CSV_PATH = path.resolve(__dirname, "../../dataset/raw/listings.csv");
const OUT_PATH = path.resolve(__dirname, "../src/data/coords.json");

// 구글 Maps API 키
const API_KEY = "여기에_키";

// CSV 파싱
function parseCsv(text) {
  const lines = text.trim().split(/\r?\n/);
  const headers = lines[0].split(",");
  const idIdx = headers.indexOf("listing_id");
  const addrIdx = headers.indexOf("jibun_address");
  return lines.slice(1).map((line) => {
    const cols = line.split(",");
    return { id: cols[idIdx], address: cols[addrIdx] };
  });
}

async function geocode(address) {
  const url = `https://maps.googleapis.com/maps/api/geocode/json?address=${encodeURIComponent(address)}&key=${API_KEY}&language=ko`;
  const res = await fetch(url);
  const data = await res.json();
  if (data.status === "OK" && data.results[0]) {
    const loc = data.results[0].geometry.location;
    return { lat: loc.lat, lng: loc.lng };
  }
  return null;
}

async function main() {
  const csv = fs.readFileSync(CSV_PATH, "utf-8");
  const rows = parseCsv(csv);
  console.log(`총 ${rows.length}건 지오코딩 시작…\n`);

  // 기존 coords.json 있으면 불러와서 이어쓰기 (이미 있는 건 스킵)
  let coords = {};
  if (fs.existsSync(OUT_PATH)) {
    coords = JSON.parse(fs.readFileSync(OUT_PATH, "utf-8"));
  }

  let ok = 0, fail = 0, skip = 0;
  const failed = [];

  for (const { id, address } of rows) {
    if (coords[id]) { skip++; continue; } // 이미 있으면 스킵
    if (!address) { fail++; failed.push(id); continue; }

    try {
      const c = await geocode(address);
      if (c) {
        coords[id] = c;
        ok++;
      } else {
        fail++;
        failed.push(`${id} (${address})`);
      }
    } catch (e) {
      fail++;
      failed.push(`${id} (${e.message})`);
    }
    await new Promise((r) => setTimeout(r, 60)); 
  }

  // R001, R002... 순으로 정렬해서 저장
  const sorted = {};
  Object.keys(coords).sort((a, b) => {
    const na = parseInt(a.replace(/\D/g, "")) || 0;
    const nb = parseInt(b.replace(/\D/g, "")) || 0;
    return na - nb;
  }).forEach((k) => (sorted[k] = coords[k]));

  fs.writeFileSync(OUT_PATH, JSON.stringify(sorted, null, 2), "utf-8");

  console.log(`\n완료: 성공 ${ok} / 스킵(기존) ${skip} / 실패 ${fail}`);
  console.log(`총 좌표: ${Object.keys(sorted).length}건 → ${OUT_PATH}`);
  if (failed.length) {
    console.log(`\n실패 목록:`);
    failed.forEach((f) => console.log(`  ${f}`));
  }
}

main();