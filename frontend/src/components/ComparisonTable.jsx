import Section from "./Section";
import StatusBadge from "./StatusBadge";
import { displayValue } from "../utils";

function ComparisonTable({ comparisons }) {
  return (
    <Section number="1" title="건축물대장 대조" subtitle="광고 표시값과 건축물대장 기재값을 항목별로 대조한 결과입니다.">
        {(!comparisons || comparisons.length === 0) ? (
            <p className="text-sm text-gray-500">
            건축물대장 대조를 할 수 없습니다. (주소 변환 실패 또는 대장 미등재)
            </p>
        ) : (
            <div className="overflow-x-auto">
                <table className="w-full text-sm">
                    <thead>
                    <tr className="text-left text-gray-500 border-b border-gray-200">
                        <th className="py-2 pr-3 font-medium">항목</th>
                        <th className="py-2 pr-3 font-medium">광고값</th>
                        <th className="py-2 pr-3 font-medium">대장값</th>
                        <th className="py-2 pr-3 font-medium">상태</th>
                        <th className="py-2 font-medium">비고</th>
                    </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                    {comparisons.map((c) => (
                        <tr key={c.field}>
                        <td className="py-2 pr-3 font-medium text-gray-900">{c.label}</td>
                        <td className="py-2 pr-3 text-gray-700">{displayValue(c.advertised_value, c.unit)}</td>
                        <td className="py-2 pr-3 text-gray-700">{displayValue(c.ledger_value, c.unit)}</td>
                        <td className="py-2 pr-3"><StatusBadge status={c.match_status} /></td>
                        <td className="py-2 text-gray-500 text-xs">{c.note || "-"}</td>
                        </tr>
                    ))}
                    </tbody>
                </table>
            </div>
        )}
    </Section>
  );
}
export default ComparisonTable;