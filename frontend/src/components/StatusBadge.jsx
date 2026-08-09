// frontend/src/components/StatusBadge.jsx

import { STATUS_META } from "../utils";

function StatusBadge({ status }) {
  const m = STATUS_META[status] || STATUS_META.unverifiable;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded border text-xs font-medium ${m.badge}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${m.dot}`} />
      {m.label}
    </span>
  );
}
export default StatusBadge;