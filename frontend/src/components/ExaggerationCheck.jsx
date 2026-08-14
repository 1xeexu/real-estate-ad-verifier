import Section from "./Section";
import { METHOD_LABEL } from "../utils";

function ExaggerationCheck({ phrases }) {
  const list = phrases || [];
  return (
    <Section number="3" title="과장 표현 확인" subtitle="광고 문구 중 과장 가능성 표현을 규칙 및 AI로 탐지한 결과입니다.">
      {list.length === 0 ? (
        <p className="text-sm text-gray-500">탐지된 과장 표현이 없습니다.</p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {list.map((p, i) => (
            <div key={i} className="flex items-center gap-2 rounded-md border border-orange-200 bg-orange-50 px-2.5 py-1.5">
              <span className="text-sm font-medium text-orange-800">&ldquo;{p.phrase}&rdquo;</span>
              <span className="text-xs text-orange-600">{p.category}</span>
              <span className="text-[10px] text-orange-500 border border-orange-200 rounded px-1 py-px">
                {METHOD_LABEL[p.method] || p.method}
              </span>
            </div>
          ))}
        </div>
      )}
    </Section>
  );
}
export default ExaggerationCheck;