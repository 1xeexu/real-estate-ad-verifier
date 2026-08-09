// frontend/src/components/Section.jsx

function Section({ number, title, subtitle, children }) {
  return (
    <section className="border border-gray-200 rounded-lg bg-white overflow-hidden">
      <div className="px-4 py-3 border-b border-gray-100">
        <h3 className="text-sm font-semibold text-gray-900">
          {number && <span className="text-gray-400 mr-1.5">{number}</span>}
          {title}
        </h3>
        {subtitle && <p className="text-xs text-gray-500 mt-0.5">{subtitle}</p>}
      </div>
      <div className="p-4">{children}</div>
    </section>
  );
}
export default Section;